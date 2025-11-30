"""
Table components for OneLead application.
Clean, professional styling without emojis.
"""
import streamlit as st
import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.utils.helpers import format_date


def get_priority_label(priority):
    """Get clean priority label."""
    return priority.upper() if priority else ''


def get_category_label(category):
    """Get clean category label."""
    labels = {
        'hardware': 'HW',
        'services': 'SVC',
        'software': 'SW'
    }
    return labels.get(category, category.upper() if category else '')


def get_status_label(support_status):
    """Get clean status label."""
    if not support_status:
        return 'UNKNOWN'

    status_lower = support_status.lower()

    if 'expired' in status_lower:
        return 'EXPIRED'
    elif 'uncovered' in status_lower:
        return 'UNCOVERED'
    elif 'active' in status_lower or 'covered' in status_lower:
        return 'COVERED'
    else:
        return 'OTHER'


def render_recommendations_table(recommendations_df, show_account=True):
    """Render a clean recommendations table."""
    if recommendations_df.empty:
        st.info("No recommendations found.")
        return

    display_df = recommendations_df.copy()

    # Format columns
    display_df['Priority'] = display_df['priority'].apply(get_priority_label)

    # Format category
    if 'opportunity_category' in display_df.columns:
        display_df['Category'] = display_df['opportunity_category'].apply(get_category_label)
    else:
        display_df['Category'] = ''

    # Format type
    type_labels = {
        'expired_support': 'Support Expired',
        'eol': 'End of Life',
        'credit_expiry': 'Credit Expiry',
        'upsell': 'Upsell'
    }
    display_df['Type'] = display_df['recommendation_type'].map(type_labels)

    # Select columns
    columns = ['Priority', 'Category', 'Type', 'title', 'description', 'recommended_services']
    if show_account:
        columns.insert(0, 'account_name')

    column_config = {
        'account_name': st.column_config.TextColumn('Account', width='medium'),
        'Priority': st.column_config.TextColumn('Priority', width='small'),
        'Category': st.column_config.TextColumn('Cat', width='small'),
        'Type': st.column_config.TextColumn('Type', width='medium'),
        'title': st.column_config.TextColumn('Issue', width='large'),
        'description': st.column_config.TextColumn('Details', width='large'),
        'recommended_services': st.column_config.TextColumn('Suggested Action', width='large'),
    }

    st.dataframe(
        display_df[columns],
        column_config=column_config,
        hide_index=True,
        use_container_width=True
    )


def render_install_base_table(install_base_df, show_account=True):
    """Render install base table with status labels."""
    if install_base_df.empty:
        st.info("No products found in install base.")
        return

    display_df = install_base_df.copy()

    # Add status label
    display_df['Status'] = display_df['support_status'].apply(get_status_label)

    # Format dates
    display_df['EOL Date'] = display_df['end_of_life_date'].apply(format_date)

    # Select columns
    columns = ['product_name', 'serial_number', 'product_platform', 'Status', 'EOL Date']
    if show_account:
        columns.insert(0, 'account_name')

    column_config = {
        'account_name': st.column_config.TextColumn('Account', width='medium'),
        'product_name': st.column_config.TextColumn('Product', width='large'),
        'serial_number': st.column_config.TextColumn('Serial Number', width='medium'),
        'product_platform': st.column_config.TextColumn('Platform', width='medium'),
        'Status': st.column_config.TextColumn('Status', width='small'),
        'EOL Date': st.column_config.TextColumn('EOL', width='small'),
    }

    st.dataframe(
        display_df[columns],
        column_config=column_config,
        hide_index=True,
        use_container_width=True
    )


def render_service_credits_table(credits_df, show_account=True):
    """Render service credits table."""
    if credits_df.empty:
        st.info("No service credits found.")
        return

    display_df = credits_df.copy()

    # Format expiry
    def format_expiry(row):
        if row['expiry_category'] == '<90':
            return '< 90 days'
        elif row['expiry_category'] == '<180':
            return '90-180 days'
        else:
            return '> 180 days'

    display_df['Expiry'] = display_df.apply(format_expiry, axis=1)
    display_df['Contract End'] = display_df['contract_end_date'].apply(format_date)

    # Select columns
    columns = ['practice_name', 'purchased_credits', 'active_credits', 'Expiry', 'Contract End']
    if show_account:
        columns.insert(0, 'account_name')

    column_config = {
        'account_name': st.column_config.TextColumn('Account', width='medium'),
        'practice_name': st.column_config.TextColumn('Practice', width='medium'),
        'purchased_credits': st.column_config.NumberColumn('Purchased', width='small'),
        'active_credits': st.column_config.NumberColumn('Active', width='small'),
        'Expiry': st.column_config.TextColumn('Expiry', width='small'),
        'Contract End': st.column_config.TextColumn('Contract End', width='small'),
    }

    st.dataframe(
        display_df[columns],
        column_config=column_config,
        hide_index=True,
        use_container_width=True
    )


def render_opportunities_table(opportunities_df):
    """Render opportunities table."""
    if opportunities_df.empty:
        st.info("No opportunities found.")
        return

    display_df = opportunities_df.copy()

    columns = ['opportunity_id', 'opportunity_name', 'account_name', 'product_line']

    column_config = {
        'opportunity_id': st.column_config.TextColumn('ID', width='medium'),
        'opportunity_name': st.column_config.TextColumn('Name', width='large'),
        'account_name': st.column_config.TextColumn('Account', width='medium'),
        'product_line': st.column_config.TextColumn('Product Line', width='medium'),
    }

    st.dataframe(
        display_df[columns],
        column_config=column_config,
        hide_index=True,
        use_container_width=True
    )


def render_aps_projects_table(projects_df, show_account=True):
    """Render A&PS projects table."""
    if projects_df.empty:
        st.info("No projects found.")
        return

    display_df = projects_df.copy()

    # Format dates
    display_df['Start'] = display_df['start_date'].apply(format_date)
    display_df['End'] = display_df['end_date'].apply(format_date)

    # Select columns
    columns = ['project_id', 'project_description', 'practice', 'project_status', 'Start', 'End']
    if show_account:
        columns.insert(0, 'customer_name')

    column_config = {
        'customer_name': st.column_config.TextColumn('Customer', width='medium'),
        'project_id': st.column_config.TextColumn('Project ID', width='medium'),
        'project_description': st.column_config.TextColumn('Description', width='large'),
        'practice': st.column_config.TextColumn('Practice', width='medium'),
        'project_status': st.column_config.TextColumn('Status', width='small'),
        'Start': st.column_config.TextColumn('Start', width='small'),
        'End': st.column_config.TextColumn('End', width='small'),
    }

    st.dataframe(
        display_df[columns],
        column_config=column_config,
        hide_index=True,
        use_container_width=True
    )
