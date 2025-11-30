"""
Opportunities List - All recommendations with filters.
Clean, professional styling.
"""
import streamlit as st
import pandas as pd
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.database.queries import get_recommendations, get_all_accounts
from app.components.filters import render_customer_filter
from app.components.tables import render_recommendations_table

st.set_page_config(
    page_title="Opportunities - OneLead",
    page_icon="",
    layout="wide"
)

# Clean CSS
st.markdown("""
<style>
    .main .block-container { padding-top: 2rem; }
    [data-testid="stMetricValue"] { font-size: 2rem; font-weight: 600; color: #333; }
    [data-testid="stMetricLabel"] { font-size: 0.9rem; color: #666; text-transform: uppercase; }
</style>
""", unsafe_allow_html=True)

# Sidebar
st.sidebar.markdown("### ONELEAD")
st.sidebar.caption("HPE Services")
selected_customer = render_customer_filter()

# Main content
st.title("Opportunities List")
st.caption("All cross-sell and upsell recommendations")

st.markdown("---")

# Filters row
col1, col2, col3, col4 = st.columns(4)

with col1:
    priority_filter = st.selectbox(
        "Priority",
        ["All", "High", "Medium", "Low"],
        key="opp_priority"
    )

with col2:
    type_filter = st.selectbox(
        "Type",
        ["All", "Expired Support", "End of Life", "Credit Expiry", "Upsell"],
        key="opp_type"
    )

with col3:
    category_filter = st.selectbox(
        "Category",
        ["All", "Hardware", "Services", "Software"],
        key="opp_category"
    )

with col4:
    # Account filter (if not already selected in sidebar)
    if not selected_customer:
        accounts = get_all_accounts()
        account_options = ["All Accounts"] + accounts['account_name'].tolist()
        account_filter = st.selectbox(
            "Account",
            account_options,
            key="opp_account"
        )

        if account_filter != "All Accounts":
            selected_account_row = accounts[accounts['account_name'] == account_filter]
            if not selected_account_row.empty:
                filter_st_id = selected_account_row.iloc[0]['st_id']
            else:
                filter_st_id = None
        else:
            filter_st_id = None
    else:
        filter_st_id = selected_customer
        st.info(f"Filtered: {st.session_state.get('selected_customer_name', 'Selected Customer')}")

# Map type filter to database value
type_mapping = {
    "All": None,
    "Expired Support": "expired_support",
    "End of Life": "eol",
    "Credit Expiry": "credit_expiry",
    "Upsell": "upsell"
}

# Get filtered recommendations
priority = priority_filter.lower() if priority_filter != "All" else None
rec_type = type_mapping.get(type_filter)
category = category_filter.lower() if category_filter != "All" else None

recommendations = get_recommendations(
    st_id=filter_st_id,
    recommendation_type=rec_type,
    priority=priority,
    category=category
)

st.markdown("---")

# Summary metrics
col1, col2, col3, col4, col5, col6, col7 = st.columns(7)

with col1:
    st.metric("Total", len(recommendations))

with col2:
    high_count = len(recommendations[recommendations['priority'] == 'high']) if not recommendations.empty else 0
    st.metric("High", high_count)

with col3:
    medium_count = len(recommendations[recommendations['priority'] == 'medium']) if not recommendations.empty else 0
    st.metric("Medium", medium_count)

with col4:
    low_count = len(recommendations[recommendations['priority'] == 'low']) if not recommendations.empty else 0
    st.metric("Low", low_count)

# Category counts
with col5:
    hw_count = len(recommendations[recommendations['opportunity_category'] == 'hardware']) if not recommendations.empty and 'opportunity_category' in recommendations.columns else 0
    st.metric("HW", hw_count)

with col6:
    svc_count = len(recommendations[recommendations['opportunity_category'] == 'services']) if not recommendations.empty and 'opportunity_category' in recommendations.columns else 0
    st.metric("SVC", svc_count)

with col7:
    sw_count = len(recommendations[recommendations['opportunity_category'] == 'software']) if not recommendations.empty and 'opportunity_category' in recommendations.columns else 0
    st.metric("SW", sw_count)

st.markdown("---")

# Results table
if recommendations.empty:
    st.info("No recommendations match your filters.")
else:
    # Sorting options
    col1, col2 = st.columns([1, 3])
    with col1:
        sort_by = st.selectbox(
            "Sort by",
            ["Priority", "Category", "Type", "Account"],
            key="sort_by"
        )

    # Sort dataframe
    if sort_by == "Priority":
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        recommendations['priority_order'] = recommendations['priority'].map(priority_order)
        recommendations = recommendations.sort_values('priority_order')
    elif sort_by == "Category":
        if 'opportunity_category' in recommendations.columns:
            recommendations = recommendations.sort_values('opportunity_category')
    elif sort_by == "Type":
        recommendations = recommendations.sort_values('recommendation_type')
    else:
        recommendations = recommendations.sort_values('account_name')

    render_recommendations_table(recommendations, show_account=True)

    # Export section
    st.markdown("---")
    st.subheader("Export")

    col1, col2 = st.columns([1, 3])

    with col1:
        export_format = st.radio(
            "Format",
            ["Excel", "CSV"],
            horizontal=True
        )

    with col2:
        # Prepare export data
        export_cols = ['account_name', 'priority', 'recommendation_type', 'title', 'description', 'product_name', 'recommended_services']
        if 'opportunity_category' in recommendations.columns:
            export_cols.insert(3, 'opportunity_category')

        export_df = recommendations[export_cols].copy()

        col_names = ['Account', 'Priority', 'Type', 'Recommendation', 'Details', 'Product', 'Suggested Services']
        if 'opportunity_category' in recommendations.columns:
            col_names.insert(3, 'Category')

        export_df.columns = col_names

        if export_format == "Excel":
            buffer = io.BytesIO()
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                export_df.to_excel(writer, sheet_name='Recommendations', index=False)

            st.download_button(
                label="Download Excel",
                data=buffer.getvalue(),
                file_name="onelead_opportunities.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        else:
            # CSV export
            csv = export_df.to_csv(index=False)
            st.download_button(
                label="Download CSV",
                data=csv,
                file_name="onelead_opportunities.csv",
                mime="text/csv"
            )
