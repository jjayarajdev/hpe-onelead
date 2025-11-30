"""
Common database queries for OneLead application.
"""
import sqlite3
import pandas as pd
from .schema import get_connection


def get_all_accounts():
    """Get all accounts with summary stats."""
    conn = get_connection()
    query = """
        SELECT
            a.st_id,
            a.account_name,
            COUNT(DISTINCT ib.id) as product_count,
            SUM(CASE WHEN ib.support_status LIKE '%Expired%' OR ib.support_status LIKE '%Uncovered%' THEN 1 ELSE 0 END) as uncovered_count,
            COALESCE(SUM(sc.active_credits), 0) as total_credits
        FROM accounts a
        LEFT JOIN install_base ib ON a.st_id = ib.st_id
        LEFT JOIN (
            SELECT st_id, SUM(active_credits) as active_credits
            FROM service_credits
            GROUP BY st_id
        ) sc ON a.st_id = sc.st_id
        GROUP BY a.st_id, a.account_name
        ORDER BY a.account_name
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def get_account_by_id(st_id):
    """Get account details by ST ID."""
    conn = get_connection()
    query = "SELECT * FROM accounts WHERE st_id = ?"
    df = pd.read_sql_query(query, conn, params=(st_id,))
    conn.close()
    return df.iloc[0] if not df.empty else None


def get_install_base(st_id=None):
    """Get install base, optionally filtered by account."""
    conn = get_connection()
    if st_id:
        query = """
            SELECT ib.*, a.account_name
            FROM install_base ib
            JOIN accounts a ON ib.st_id = a.st_id
            WHERE ib.st_id = ?
            ORDER BY ib.support_status, ib.product_name
        """
        df = pd.read_sql_query(query, conn, params=(st_id,))
    else:
        query = """
            SELECT ib.*, a.account_name
            FROM install_base ib
            JOIN accounts a ON ib.st_id = a.st_id
            ORDER BY a.account_name, ib.support_status
        """
        df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def get_service_credits(st_id=None):
    """Get service credits, optionally filtered by account."""
    conn = get_connection()
    if st_id:
        query = """
            SELECT sc.*, a.account_name
            FROM service_credits sc
            JOIN accounts a ON sc.st_id = a.st_id
            WHERE sc.st_id = ?
            ORDER BY sc.contract_end_date
        """
        df = pd.read_sql_query(query, conn, params=(st_id,))
    else:
        query = """
            SELECT sc.*, a.account_name
            FROM service_credits sc
            JOIN accounts a ON sc.st_id = a.st_id
            ORDER BY sc.contract_end_date
        """
        df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def get_opportunities(st_id=None):
    """Get opportunities, optionally filtered by account."""
    conn = get_connection()
    if st_id:
        query = "SELECT * FROM opportunities WHERE st_id = ? ORDER BY opportunity_name"
        df = pd.read_sql_query(query, conn, params=(st_id,))
    else:
        query = "SELECT * FROM opportunities ORDER BY account_name, opportunity_name"
        df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def get_aps_projects(st_id=None):
    """Get A&PS projects, optionally filtered by account."""
    conn = get_connection()
    if st_id:
        query = "SELECT * FROM aps_projects WHERE st_id = ? ORDER BY start_date DESC"
        df = pd.read_sql_query(query, conn, params=(st_id,))
    else:
        query = "SELECT * FROM aps_projects ORDER BY start_date DESC"
        df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def get_product_service_mapping():
    """Get all product-service mappings."""
    conn = get_connection()
    query = "SELECT * FROM product_service_mapping ORDER BY product_category, product_name"
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def get_recommendations(st_id=None, recommendation_type=None, priority=None, category=None):
    """Get recommendations with optional filters."""
    conn = get_connection()
    query = """
        SELECT r.*, a.account_name
        FROM recommendations r
        JOIN accounts a ON r.st_id = a.st_id
        WHERE 1=1
    """
    params = []

    if st_id:
        query += " AND r.st_id = ?"
        params.append(st_id)

    if recommendation_type:
        query += " AND r.recommendation_type = ?"
        params.append(recommendation_type)

    if priority:
        query += " AND r.priority = ?"
        params.append(priority)

    if category:
        query += " AND r.opportunity_category = ?"
        params.append(category)

    query += " ORDER BY CASE r.priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END, r.created_at DESC"

    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df


def get_accounts_with_expired_support():
    """Get accounts that have products with expired/uncovered support."""
    conn = get_connection()
    query = """
        SELECT DISTINCT a.st_id, a.account_name
        FROM accounts a
        JOIN install_base ib ON a.st_id = ib.st_id
        WHERE ib.support_status LIKE '%Expired%' OR ib.support_status LIKE '%Uncovered%'
        ORDER BY a.account_name
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def get_accounts_with_expiring_credits():
    """Get accounts that have service credits expiring soon."""
    conn = get_connection()
    query = """
        SELECT DISTINCT a.st_id, a.account_name
        FROM accounts a
        JOIN service_credits sc ON a.st_id = sc.st_id
        WHERE sc.active_credits > 0
        AND (sc.expiry_category IN ('<90', '<180') OR sc.contract_end_date <= date('now', '+180 days'))
        ORDER BY a.account_name
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def get_accounts_with_eol_products():
    """Get accounts that have products at or past end-of-life."""
    conn = get_connection()
    query = """
        SELECT DISTINCT a.st_id, a.account_name
        FROM accounts a
        JOIN install_base ib ON a.st_id = ib.st_id
        WHERE ib.end_of_life_date IS NOT NULL
        AND ib.end_of_life_date <= date('now', '+180 days')
        ORDER BY a.account_name
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def get_dashboard_metrics():
    """Get summary metrics for the dashboard."""
    conn = get_connection()

    metrics = {}

    # Total accounts
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM accounts")
    metrics['total_accounts'] = cursor.fetchone()[0]

    # Total products
    cursor.execute("SELECT COUNT(*) FROM install_base")
    metrics['total_products'] = cursor.fetchone()[0]

    # Uncovered products
    cursor.execute("SELECT COUNT(*) FROM install_base WHERE support_status LIKE '%Expired%' OR support_status LIKE '%Uncovered%'")
    metrics['uncovered_products'] = cursor.fetchone()[0]

    # Total recommendations
    cursor.execute("SELECT COUNT(*) FROM recommendations")
    metrics['total_recommendations'] = cursor.fetchone()[0]

    # High priority recommendations
    cursor.execute("SELECT COUNT(*) FROM recommendations WHERE priority = 'high'")
    metrics['high_priority'] = cursor.fetchone()[0]

    # Expiring credits (total active)
    cursor.execute("SELECT COALESCE(SUM(active_credits), 0) FROM service_credits WHERE expiry_category IN ('<90', '<180')")
    metrics['expiring_credits'] = cursor.fetchone()[0]

    # EOL products count
    cursor.execute("SELECT COUNT(*) FROM install_base WHERE end_of_life_date IS NOT NULL AND end_of_life_date <= date('now', '+180 days')")
    metrics['eol_products'] = cursor.fetchone()[0]

    conn.close()
    return metrics


def clear_recommendations():
    """Clear all recommendations (before regeneration)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM recommendations")
    conn.commit()
    conn.close()


def insert_recommendation(st_id, rec_type, category, priority, title, description, product_serial, product_name, services):
    """Insert a new recommendation."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO recommendations
        (st_id, recommendation_type, opportunity_category, priority, title, description, product_serial, product_name, recommended_services)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (st_id, rec_type, category, priority, title, description, product_serial, product_name, services))
    conn.commit()
    conn.close()


def get_category_counts():
    """Get recommendation counts by category."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT opportunity_category, COUNT(*) as count
        FROM recommendations
        GROUP BY opportunity_category
    """)
    results = cursor.fetchall()
    conn.close()
    return {row[0]: row[1] for row in results if row[0]}
