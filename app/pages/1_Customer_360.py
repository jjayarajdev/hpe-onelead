"""
Customer 360 View - Deep dive into a single customer.
Clean, professional styling.
"""
import streamlit as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.database.queries import (
    get_all_accounts, get_install_base, get_service_credits,
    get_opportunities, get_aps_projects, get_recommendations
)
from app.components.filters import render_customer_filter, render_customer_summary
from app.components.charts import create_support_status_chart, create_credit_expiry_timeline
from app.components.tables import (
    render_recommendations_table, render_install_base_table,
    render_service_credits_table, render_opportunities_table,
    render_aps_projects_table
)

st.set_page_config(
    page_title="Customer 360 - OneLead",
    page_icon="",
    layout="wide"
)

# Clean CSS
st.markdown("""
<style>
    .main .block-container { padding-top: 2rem; }
    [data-testid="stMetricValue"] { font-size: 2rem; font-weight: 600; color: #333; }
    [data-testid="stMetricLabel"] { font-size: 0.9rem; color: #666; text-transform: uppercase; }
    .priority-high { color: #c62828; font-weight: 600; }
    .priority-medium { color: #ef6c00; font-weight: 600; }
    .priority-low { color: #2e7d32; font-weight: 600; }
</style>
""", unsafe_allow_html=True)

# Sidebar
st.sidebar.markdown("### ONELEAD")
st.sidebar.caption("HPE Services")
selected_customer = render_customer_filter()

if selected_customer:
    render_customer_summary(selected_customer)

# Main content
st.title("Customer 360 View")

if not selected_customer:
    st.info("Select a customer from the sidebar to view their details.")

    # Show account list for quick selection
    st.subheader("All Accounts")
    accounts = get_all_accounts()

    if not accounts.empty:
        for _, row in accounts.iterrows():
            col1, col2, col3, col4 = st.columns([3, 1, 1, 1])
            with col1:
                st.write(f"**{row['account_name']}** (ST ID: {row['st_id']})")
            with col2:
                st.write(f"{int(row['product_count'])} products")
            with col3:
                if row['uncovered_count'] > 0:
                    st.write(f"{int(row['uncovered_count'])} uncovered")
            with col4:
                if row['total_credits'] > 0:
                    st.write(f"{int(row['total_credits'])} credits")
else:
    # Get customer data
    accounts = get_all_accounts()
    account = accounts[accounts['st_id'] == selected_customer]

    if account.empty:
        st.error("Customer not found.")
    else:
        account = account.iloc[0]
        customer_name = st.session_state.get('selected_customer_name', account['account_name'])

        # Header
        st.markdown(f"## {customer_name}")
        st.caption(f"Sales Territory ID: {selected_customer}")

        # Metrics row
        col1, col2, col3, col4 = st.columns(4)

        install_base = get_install_base(selected_customer)
        credits = get_service_credits(selected_customer)
        recommendations = get_recommendations(st_id=selected_customer)

        uncovered = len(install_base[
            install_base['support_status'].str.contains('Expired|Uncovered', case=False, na=False)
        ]) if not install_base.empty else 0

        total_credits = credits['active_credits'].sum() if not credits.empty else 0
        high_priority = len(recommendations[recommendations['priority'] == 'high']) if not recommendations.empty else 0

        with col1:
            st.metric("Products", len(install_base))
        with col2:
            st.metric("Uncovered", uncovered)
        with col3:
            st.metric("Active Credits", int(total_credits))
        with col4:
            st.metric("High Priority", high_priority)

        st.markdown("---")

        # Tabs
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "Recommendations",
            "Install Base",
            "Service Credits",
            "Opportunities",
            "Project History"
        ])

        with tab1:
            st.subheader("Recommendations")

            if recommendations.empty:
                st.success("No action items for this customer.")
            else:
                # Priority filter
                priority_options = ["All", "High", "Medium", "Low"]
                selected_priority = st.selectbox("Filter by Priority", priority_options, key="c360_priority")

                filtered_recs = recommendations
                if selected_priority != "All":
                    filtered_recs = recommendations[recommendations['priority'] == selected_priority.lower()]

                # Group by priority
                for priority in ['high', 'medium', 'low']:
                    priority_recs = filtered_recs[filtered_recs['priority'] == priority]
                    if not priority_recs.empty:
                        st.markdown(f"### {priority.upper()} Priority ({len(priority_recs)})")

                        for _, rec in priority_recs.iterrows():
                            with st.expander(f"{rec['title']}", expanded=(priority == 'high')):
                                col1, col2 = st.columns([1, 2])
                                with col1:
                                    st.write(f"**Type:** {rec['recommendation_type'].replace('_', ' ').title()}")
                                    if rec.get('opportunity_category'):
                                        st.write(f"**Category:** {rec['opportunity_category'].upper()}")
                                with col2:
                                    st.write(f"**Details:** {rec['description']}")
                                if rec['product_name']:
                                    st.write(f"**Product:** {rec['product_name']}")
                                if rec['recommended_services']:
                                    st.write(f"**Suggested Services:** {rec['recommended_services']}")

        with tab2:
            st.subheader("Install Base")

            if install_base.empty:
                st.info("No products found in install base.")
            else:
                # Charts
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("**Support Status**")
                    chart = create_support_status_chart(install_base)
                    if chart:
                        st.plotly_chart(chart, use_container_width=True)

                # Filter options
                status_filter = st.selectbox(
                    "Filter by Status",
                    ["All", "Expired", "Uncovered", "Covered"],
                    key="ib_status_filter"
                )

                filtered_ib = install_base
                if status_filter != "All":
                    filtered_ib = install_base[
                        install_base['support_status'].str.contains(status_filter, case=False, na=False)
                    ]

                render_install_base_table(filtered_ib, show_account=False)

        with tab3:
            st.subheader("Service Credits")

            if credits.empty:
                st.info("No service credits found.")
            else:
                # Summary
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Purchased", int(credits['purchased_credits'].sum()))
                with col2:
                    st.metric("Delivered", int(credits['delivered_credits'].sum()))
                with col3:
                    st.metric("Active", int(credits['active_credits'].sum()))

                # Timeline chart
                st.markdown("**Expiry Timeline**")
                chart = create_credit_expiry_timeline(credits)
                if chart:
                    st.plotly_chart(chart, use_container_width=True)

                render_service_credits_table(credits, show_account=False)

        with tab4:
            st.subheader("Active Opportunities")

            opportunities = get_opportunities(selected_customer)
            render_opportunities_table(opportunities)

        with tab5:
            st.subheader("Project History")

            projects = get_aps_projects(selected_customer)
            render_aps_projects_table(projects, show_account=False)

        # Export button
        st.markdown("---")
        col1, col2, col3 = st.columns([1, 1, 2])
        with col1:
            if st.button("Export Customer Report"):
                # Create export data
                import io
                import pandas as pd

                buffer = io.BytesIO()
                with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                    if not recommendations.empty:
                        recommendations.to_excel(writer, sheet_name='Recommendations', index=False)
                    if not install_base.empty:
                        install_base.to_excel(writer, sheet_name='Install Base', index=False)
                    if not credits.empty:
                        credits.to_excel(writer, sheet_name='Service Credits', index=False)

                st.download_button(
                    label="Download Excel",
                    data=buffer.getvalue(),
                    file_name=f"{customer_name.replace(' ', '_')}_report.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
