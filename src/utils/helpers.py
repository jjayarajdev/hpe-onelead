"""
Utility functions for OneLead application.
"""
from datetime import datetime, timedelta


def format_date(date_str):
    """Format a date string for display."""
    if not date_str:
        return "N/A"
    try:
        if isinstance(date_str, str):
            date_obj = datetime.strptime(date_str, '%Y-%m-%d')
        else:
            date_obj = date_str
        return date_obj.strftime('%b %d, %Y')
    except:
        return str(date_str)


def days_until(date_str):
    """Calculate days until a given date."""
    if not date_str:
        return None
    try:
        if isinstance(date_str, str):
            date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
        else:
            date_obj = date_str.date() if hasattr(date_str, 'date') else date_str
        today = datetime.now().date()
        return (date_obj - today).days
    except:
        return None


def get_priority_color(priority):
    """Get color for priority level."""
    colors = {
        'high': '#FF4B4B',
        'medium': '#FFA500',
        'low': '#00CC66'
    }
    return colors.get(priority, '#808080')


def get_priority_label(priority):
    """Get text label for priority level."""
    return priority.upper() if priority else ''


def get_status_label(support_status):
    """Get label for support status."""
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


def calculate_opportunity_score(account_data):
    """Calculate an opportunity score for an account."""
    score = 0

    # Points for uncovered products
    uncovered = account_data.get('uncovered_count', 0)
    score += uncovered * 10

    # Points for expiring credits
    credits = account_data.get('total_credits', 0)
    if credits > 0:
        score += min(credits / 10, 50)  # Cap at 50 points

    # Points for product count (larger accounts = more opportunity)
    products = account_data.get('product_count', 0)
    score += min(products * 2, 20)  # Cap at 20 points

    return int(score)


def truncate_text(text, max_length=50):
    """Truncate text to a maximum length."""
    if not text:
        return ""
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + "..."
