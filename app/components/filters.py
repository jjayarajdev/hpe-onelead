"""
Sidebar filter components for OneLead application.
"""
import streamlit as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.database.queries import (
    get_all_accounts,
    get_accounts_with_expired_support,
    get_accounts_with_expiring_credits,
    get_accounts_with_eol_products
)


def render_customer_filter():
    """Render the customer filter in the sidebar. Returns selected st_id or None for all."""

    st.sidebar.markdown("---")
    st.sidebar.markdown("**Customer**")

    # Get all accounts
    accounts = get_all_accounts()

    if accounts.empty:
        st.sidebar.warning("No accounts found. Please load data first.")
        return None

    # Quick filters
    st.sidebar.markdown("**Quick Filters**")

    filter_expired = st.sidebar.checkbox("Has expired support", key="filter_expired")
    filter_credits = st.sidebar.checkbox("Has expiring credits", key="filter_credits")
    filter_eol = st.sidebar.checkbox("Has EOL products", key="filter_eol")

    # Apply quick filters
    filtered_accounts = accounts.copy()

    if filter_expired:
        expired_accounts = get_accounts_with_expired_support()
        if not expired_accounts.empty:
            filtered_accounts = filtered_accounts[
                filtered_accounts['st_id'].isin(expired_accounts['st_id'])
            ]
        else:
            filtered_accounts = filtered_accounts.head(0)

    if filter_credits:
        credit_accounts = get_accounts_with_expiring_credits()
        if not credit_accounts.empty:
            filtered_accounts = filtered_accounts[
                filtered_accounts['st_id'].isin(credit_accounts['st_id'])
            ]
        else:
            filtered_accounts = filtered_accounts.head(0)

    if filter_eol:
        eol_accounts = get_accounts_with_eol_products()
        if not eol_accounts.empty:
            filtered_accounts = filtered_accounts[
                filtered_accounts['st_id'].isin(eol_accounts['st_id'])
            ]
        else:
            filtered_accounts = filtered_accounts.head(0)

    st.sidebar.markdown("---")

    # Customer selector
    options = ["All Customers"] + [
        f"{row['account_name']} ({row['st_id']})"
        for _, row in filtered_accounts.iterrows()
    ]

    # Get previously selected value
    default_index = 0
    if 'selected_customer' in st.session_state and st.session_state.selected_customer:
        for i, opt in enumerate(options):
            if str(st.session_state.selected_customer) in opt:
                default_index = i
                break

    selected = st.sidebar.selectbox(
        "Select",
        options,
        index=default_index,
        key="customer_selector"
    )

    # Parse selection
    if selected == "All Customers":
        st.session_state.selected_customer = None
        st.session_state.selected_customer_name = None
        return None
    else:
        st_id = int(selected.split("(")[-1].replace(")", ""))
        account_name = selected.rsplit(" (", 1)[0]
        st.session_state.selected_customer = st_id
        st.session_state.selected_customer_name = account_name
        return st_id


def render_customer_summary(st_id):
    """Render a quick summary of the selected customer in the sidebar."""
    if not st_id:
        return

    accounts = get_all_accounts()
    account = accounts[accounts['st_id'] == st_id]

    if account.empty:
        return

    account = account.iloc[0]

    st.sidebar.markdown("---")
    st.sidebar.markdown(f"**{account['account_name']}**")

    col1, col2 = st.sidebar.columns(2)
    with col1:
        st.sidebar.metric("Products", int(account['product_count']))
    with col2:
        st.sidebar.metric("Uncovered", int(account['uncovered_count']))

    if account['total_credits'] > 0:
        st.sidebar.metric("Credits", int(account['total_credits']))


def render_category_filter():
    """Render category filter checkboxes."""
    st.sidebar.markdown("**Category**")

    show_hw = st.sidebar.checkbox("Hardware", value=True, key="cat_hw")
    show_svc = st.sidebar.checkbox("Services", value=True, key="cat_svc")
    show_sw = st.sidebar.checkbox("Software", value=True, key="cat_sw")

    categories = []
    if show_hw:
        categories.append('hardware')
    if show_svc:
        categories.append('services')
    if show_sw:
        categories.append('software')

    return categories
