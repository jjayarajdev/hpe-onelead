"""
Chart components for OneLead application.
Clean, professional styling without emojis.
"""
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

# Color palette
COLORS = {
    'high': '#c62828',
    'medium': '#ef6c00',
    'low': '#2e7d32',
    'hardware': '#1565c0',
    'services': '#2e7d32',
    'software': '#7b1fa2',
    'neutral': '#666666'
}


def create_priority_chart(recommendations_df):
    """Create a bar chart showing recommendations by priority."""
    if recommendations_df.empty:
        return None

    priority_counts = recommendations_df['priority'].value_counts()

    for p in ['high', 'medium', 'low']:
        if p not in priority_counts:
            priority_counts[p] = 0

    priority_counts = priority_counts.reindex(['high', 'medium', 'low'])

    fig = go.Figure(data=[
        go.Bar(
            x=['High', 'Medium', 'Low'],
            y=[priority_counts.get('high', 0), priority_counts.get('medium', 0), priority_counts.get('low', 0)],
            marker_color=[COLORS['high'], COLORS['medium'], COLORS['low']]
        )
    ])

    fig.update_layout(
        xaxis_title="",
        yaxis_title="Count",
        height=250,
        margin=dict(l=20, r=20, t=20, b=20),
        plot_bgcolor='white',
        paper_bgcolor='white',
        font=dict(size=12, color='#333')
    )

    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridcolor='#f0f0f0')

    return fig


def create_category_chart(recommendations_df):
    """Create a bar chart showing recommendations by category."""
    if recommendations_df.empty:
        return None

    if 'opportunity_category' not in recommendations_df.columns:
        return None

    cat_counts = recommendations_df['opportunity_category'].value_counts()

    categories = ['hardware', 'services', 'software']
    values = [cat_counts.get(c, 0) for c in categories]
    labels = ['Hardware', 'Services', 'Software']
    colors = [COLORS['hardware'], COLORS['services'], COLORS['software']]

    fig = go.Figure(data=[
        go.Bar(
            x=labels,
            y=values,
            marker_color=colors
        )
    ])

    fig.update_layout(
        xaxis_title="",
        yaxis_title="Count",
        height=250,
        margin=dict(l=20, r=20, t=20, b=20),
        plot_bgcolor='white',
        paper_bgcolor='white',
        font=dict(size=12, color='#333')
    )

    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridcolor='#f0f0f0')

    return fig


def create_account_leaderboard(accounts_df, limit=10):
    """Create a horizontal bar chart showing top accounts."""
    if accounts_df.empty:
        return None

    accounts_df = accounts_df.copy()

    # Simple score based on real data
    accounts_df['score'] = (
        accounts_df['uncovered_count'] * 5 +
        accounts_df['product_count']
    )

    top_accounts = accounts_df.nlargest(limit, 'score')

    fig = go.Figure(data=[
        go.Bar(
            y=top_accounts['account_name'],
            x=top_accounts['uncovered_count'],
            orientation='h',
            marker_color=COLORS['high'],
            name='Uncovered'
        )
    ])

    fig.update_layout(
        xaxis_title="Uncovered Products",
        yaxis_title="",
        height=300,
        margin=dict(l=20, r=20, t=20, b=20),
        yaxis={'categoryorder': 'total ascending'},
        plot_bgcolor='white',
        paper_bgcolor='white',
        font=dict(size=12, color='#333'),
        showlegend=False
    )

    fig.update_xaxes(showgrid=True, gridcolor='#f0f0f0')
    fig.update_yaxes(showgrid=False)

    return fig


def create_credit_expiry_timeline(credits_df):
    """Create a bar chart showing credit expiry timeline."""
    if credits_df.empty:
        return None

    expiry_counts = credits_df.groupby('expiry_category')['active_credits'].sum()

    categories = ['<90', '<180', '>180']
    values = [expiry_counts.get(c, 0) for c in categories]
    labels = ['< 90 days', '90-180 days', '> 180 days']
    colors = [COLORS['high'], COLORS['medium'], COLORS['low']]

    fig = go.Figure(data=[
        go.Bar(
            x=labels,
            y=values,
            marker_color=colors
        )
    ])

    fig.update_layout(
        xaxis_title="Time to Expiry",
        yaxis_title="Credits",
        height=250,
        margin=dict(l=20, r=20, t=20, b=20),
        plot_bgcolor='white',
        paper_bgcolor='white',
        font=dict(size=12, color='#333')
    )

    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridcolor='#f0f0f0')

    return fig


def create_support_status_chart(install_base_df):
    """Create a pie chart showing support status breakdown."""
    if install_base_df.empty:
        return None

    def categorize_status(status):
        if not status:
            return 'Unknown'
        status_lower = status.lower()
        if 'expired' in status_lower:
            return 'Expired'
        elif 'uncovered' in status_lower:
            return 'Uncovered'
        elif 'active' in status_lower or 'covered' in status_lower:
            return 'Covered'
        else:
            return 'Other'

    status_counts = install_base_df['support_status'].apply(categorize_status).value_counts()

    colors_map = {
        'Covered': COLORS['low'],
        'Expired': COLORS['high'],
        'Uncovered': COLORS['medium'],
        'Unknown': COLORS['neutral'],
        'Other': COLORS['neutral']
    }

    fig = go.Figure(data=[go.Pie(
        labels=status_counts.index.tolist(),
        values=status_counts.values,
        marker_colors=[colors_map.get(s, COLORS['neutral']) for s in status_counts.index],
        hole=0.4,
        textinfo='label+value'
    )])

    fig.update_layout(
        height=250,
        margin=dict(l=20, r=20, t=20, b=20),
        plot_bgcolor='white',
        paper_bgcolor='white',
        font=dict(size=12, color='#333'),
        showlegend=False
    )

    return fig
