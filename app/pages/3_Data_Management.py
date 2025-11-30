"""
Data Management - Upload and refresh data.
Clean, professional styling.
"""
import streamlit as st
import sys
import os
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.database.schema import DB_PATH, get_connection
from src.database.queries import get_dashboard_metrics

st.set_page_config(
    page_title="Data Management - OneLead",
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

st.title("Data Management")
st.caption("Manage data sources and refresh recommendations")

st.markdown("---")

# Database status
st.subheader("Database Status")

col1, col2 = st.columns(2)

with col1:
    if DB_PATH.exists():
        st.success("Database exists")
        st.caption(f"Path: `{DB_PATH}`")

        # Get file stats
        stat = os.stat(DB_PATH)
        modified_time = datetime.fromtimestamp(stat.st_mtime)
        st.caption(f"Last modified: {modified_time.strftime('%Y-%m-%d %H:%M:%S')}")
        st.caption(f"Size: {stat.st_size / 1024:.1f} KB")
    else:
        st.error("Database not found")

with col2:
    if DB_PATH.exists():
        try:
            metrics = get_dashboard_metrics()
            st.metric("Accounts", metrics['total_accounts'])
            st.metric("Products", metrics['total_products'])
            st.metric("Recommendations", metrics['total_recommendations'])
        except Exception as e:
            st.error(f"Error reading database: {e}")

st.markdown("---")

# Data tables
st.subheader("Data Tables")

if DB_PATH.exists():
    try:
        conn = get_connection()
        cursor = conn.cursor()

        # Get table info
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()

        table_data = []
        for table in tables:
            table_name = table[0]
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            count = cursor.fetchone()[0]
            table_data.append({
                'Table': table_name,
                'Records': count
            })

        conn.close()

        # Display as table
        import pandas as pd
        df = pd.DataFrame(table_data)
        st.dataframe(df, hide_index=True, use_container_width=True)

    except Exception as e:
        st.error(f"Error: {e}")

st.markdown("---")

# Actions
st.subheader("Actions")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("**Refresh Data**")
    st.caption("Reload data from Excel files and regenerate recommendations")

    if st.button("Refresh All Data", type="primary"):
        with st.spinner("Refreshing data..."):
            try:
                from src.database.init_db import initialize_database
                initialize_database(reset=True, generate_recommendations=True)
                st.success("Data refreshed successfully!")
                st.rerun()
            except Exception as e:
                st.error(f"Error: {e}")

with col2:
    st.markdown("**Regenerate Recommendations**")
    st.caption("Regenerate recommendations without reloading data")

    if st.button("Regenerate Recommendations"):
        with st.spinner("Generating recommendations..."):
            try:
                from src.recommendation.engine import RecommendationEngine
                engine = RecommendationEngine()
                count = engine.generate_all_recommendations()
                st.success(f"Generated {count} recommendations!")
                st.rerun()
            except Exception as e:
                st.error(f"Error: {e}")

with col3:
    st.markdown("**Reset Database**")
    st.caption("Clear all data and start fresh")

    if st.button("Reset Database", type="secondary"):
        if st.session_state.get('confirm_reset'):
            try:
                from src.database.schema import drop_all_tables, create_tables
                drop_all_tables()
                create_tables()
                st.success("Database reset!")
                st.session_state['confirm_reset'] = False
                st.rerun()
            except Exception as e:
                st.error(f"Error: {e}")
        else:
            st.session_state['confirm_reset'] = True
            st.warning("Click again to confirm reset")

st.markdown("---")

# Upload section
st.subheader("Upload New Data")
st.caption("Upload Excel files to replace existing data")

col1, col2 = st.columns(2)

DATA_DIR = Path(__file__).parent.parent.parent / "data"

with col1:
    st.markdown("**Customer Data (DataExportSample.xlsx)**")
    uploaded_customer = st.file_uploader(
        "Upload customer data",
        type=['xlsx'],
        key="upload_customer"
    )

    if uploaded_customer:
        target_path = DATA_DIR / "DataExportSample.xlsx"
        with open(target_path, 'wb') as f:
            f.write(uploaded_customer.getbuffer())
        st.success("File uploaded! Click 'Refresh All Data' to apply.")

with col2:
    st.markdown("**Product-Service Mapping (LS_SKU_for_Onelead.xlsx)**")
    uploaded_mapping = st.file_uploader(
        "Upload product mapping",
        type=['xlsx'],
        key="upload_mapping"
    )

    if uploaded_mapping:
        target_path = DATA_DIR / "LS_SKU_for_Onelead.xlsx"
        with open(target_path, 'wb') as f:
            f.write(uploaded_mapping.getbuffer())
        st.success("File uploaded! Click 'Refresh All Data' to apply.")

st.markdown("---")

# Help section
with st.expander("Help"):
    st.markdown("""
    ### Data Files

    **DataExportSample.xlsx** should contain:
    - `Install Base` sheet: Customer's installed products
    - `Opportunity` sheet: Active sales opportunities
    - `Service Credits` sheet: Customer service credit balances
    - `A&PS Project sample` sheet: Historical project data

    **LS_SKU_for_Onelead.xlsx** should contain:
    - Product-to-service mapping matrix
    - Categories: Storage SW, Storage HW, Compute, Switches, HCI, etc.

    ### Recommendation Types

    - **Expired Support**: Products with expired or no support coverage
    - **End of Life**: Products at or approaching end-of-life
    - **Credit Expiry**: Service credits expiring soon
    - **Upsell**: Value-add services based on install base

    ### Opportunity Categories

    - **Hardware (HW)**: Equipment replacement, upgrades, expansions
    - **Services (SVC)**: Support renewals, health checks, assessments
    - **Software (SW)**: OS upgrades, firmware updates, licensing
    """)
