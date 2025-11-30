"""
OneLead - Cross-Sell/Upsell Recommendation App
Main Streamlit application entry point.
"""
import streamlit as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database.schema import DB_PATH, create_tables
from src.database.queries import get_dashboard_metrics, get_all_accounts, get_recommendations, get_category_counts
from app.components.filters import render_customer_filter, render_customer_summary
from app.components.charts import create_priority_chart, create_category_chart, create_account_leaderboard
from app.components.tables import render_recommendations_table

# Page configuration
st.set_page_config(
    page_title="OneLead - HPE Services",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Clean CSS styling
st.markdown("""
<style>
    /* Clean professional theme */
    .main .block-container {
        padding-top: 2rem;
    }

    /* Metric styling */
    [data-testid="stMetricValue"] {
        font-size: 2rem;
        font-weight: 600;
        color: #333;
    }

    [data-testid="stMetricLabel"] {
        font-size: 0.9rem;
        color: #666;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }

    /* Status badges */
    .status-high {
        background: #ffebee;
        color: #c62828;
        padding: 2px 8px;
        border-radius: 3px;
        font-size: 0.85rem;
        font-weight: 500;
    }

    .status-medium {
        background: #fff3e0;
        color: #ef6c00;
        padding: 2px 8px;
        border-radius: 3px;
        font-size: 0.85rem;
        font-weight: 500;
    }

    .status-low {
        background: #e8f5e9;
        color: #2e7d32;
        padding: 2px 8px;
        border-radius: 3px;
        font-size: 0.85rem;
        font-weight: 500;
    }

    /* Category badges */
    .cat-hardware {
        background: #e3f2fd;
        color: #1565c0;
        padding: 2px 6px;
        border-radius: 3px;
        font-size: 0.8rem;
    }

    .cat-services {
        background: #e8f5e9;
        color: #2e7d32;
        padding: 2px 6px;
        border-radius: 3px;
        font-size: 0.8rem;
    }

    .cat-software {
        background: #f3e5f5;
        color: #7b1fa2;
        padding: 2px 6px;
        border-radius: 3px;
        font-size: 0.8rem;
    }

    /* Clean dividers */
    hr {
        margin: 1.5rem 0;
        border: none;
        border-top: 1px solid #e0e0e0;
    }

    /* Sidebar styling */
    .css-1d391kg {
        padding-top: 1rem;
    }

    /* Table styling */
    .stDataFrame {
        font-size: 0.9rem;
    }
</style>
""", unsafe_allow_html=True)


def check_database():
    """Check if database exists and has data."""
    if not DB_PATH.exists():
        return False
    try:
        metrics = get_dashboard_metrics()
        return metrics['total_accounts'] > 0
    except:
        return False


def render_dashboard():
    """Render the main dashboard."""
    st.title("OneLead Dashboard")
    st.caption("Cross-Sell & Upsell Recommendations")

    selected_customer = st.session_state.get('selected_customer')
    customer_name = st.session_state.get('selected_customer_name')

    if selected_customer:
        st.info(f"Viewing: **{customer_name}** (ST ID: {selected_customer})")

    st.markdown("---")

    # Get metrics
    metrics = get_dashboard_metrics()
    category_counts = get_category_counts()

    # Primary metrics row
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Accounts", metrics['total_accounts'])

    with col2:
        st.metric("Recommendations", metrics['total_recommendations'])

    with col3:
        st.metric("Uncovered Products", metrics['uncovered_products'])

    with col4:
        st.metric("EOL Products", metrics['eol_products'])

    st.markdown("---")

    # Category breakdown
    st.subheader("By Category")
    col1, col2, col3 = st.columns(3)

    with col1:
        hw_count = category_counts.get('hardware', 0)
        st.metric("Hardware", hw_count)

    with col2:
        svc_count = category_counts.get('services', 0)
        st.metric("Services", svc_count)

    with col3:
        sw_count = category_counts.get('software', 0)
        st.metric("Software", sw_count)

    st.markdown("---")

    # Charts row
    col1, col2 = st.columns(2)

    recommendations = get_recommendations(st_id=selected_customer)

    with col1:
        st.subheader("By Priority")
        chart = create_priority_chart(recommendations)
        if chart:
            st.plotly_chart(chart, use_container_width=True)

    with col2:
        st.subheader("By Category")
        chart = create_category_chart(recommendations)
        if chart:
            st.plotly_chart(chart, use_container_width=True)

    # Top accounts (only when viewing all)
    if not selected_customer:
        st.markdown("---")
        st.subheader("Top Accounts")

        accounts = get_all_accounts()
        chart = create_account_leaderboard(accounts)
        if chart:
            st.plotly_chart(chart, use_container_width=True)

    # Priority recommendations
    st.markdown("---")
    st.subheader("Priority Recommendations")

    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        priority_filter = st.selectbox(
            "Priority",
            ["All", "High", "Medium", "Low"],
            key="dash_priority"
        )
    with col2:
        category_filter = st.selectbox(
            "Category",
            ["All", "Hardware", "Services", "Software"],
            key="dash_category"
        )

    priority = priority_filter.lower() if priority_filter != "All" else None
    category = category_filter.lower() if category_filter != "All" else None

    filtered_recommendations = get_recommendations(
        st_id=selected_customer,
        priority=priority,
        category=category
    )

    render_recommendations_table(
        filtered_recommendations.head(15),
        show_account=not selected_customer
    )


def main():
    """Main application entry point."""
    # Sidebar header
    st.sidebar.markdown("### ONELEAD")
    st.sidebar.caption("HPE Services Recommendations")

    # Check database
    if not check_database():
        st.error("Database not initialized. Please run the data loader first.")
        st.code("python -m src.database.init_db", language="bash")

        if st.button("Initialize Database"):
            with st.spinner("Initializing..."):
                try:
                    from src.database.init_db import initialize_database
                    initialize_database()
                    st.success("Database initialized. Please refresh.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error: {e}")
        return

    # Customer filter
    selected_customer = render_customer_filter()

    if selected_customer:
        render_customer_summary(selected_customer)

    # Main content
    render_dashboard()


if __name__ == "__main__":
    main()
