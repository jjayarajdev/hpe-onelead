"""
Database schema definitions for OneLead application.
"""
import sqlite3
import os
from pathlib import Path

DB_PATH = Path(__file__).parent.parent.parent / "onelead.db"


def get_connection():
    """Get a connection to the SQLite database."""
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def create_tables():
    """Create all database tables."""
    conn = get_connection()
    cursor = conn.cursor()

    # Accounts table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
            st_id INTEGER PRIMARY KEY,
            account_name TEXT
        )
    """)

    # Install Base table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS install_base (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            serial_number TEXT,
            product_id TEXT,
            product_name TEXT,
            product_platform TEXT,
            business_area TEXT,
            st_id INTEGER,
            legacy_business_unit TEXT,
            end_of_life_date DATE,
            end_of_service_date TEXT,
            service_start_date TEXT,
            service_end_date TEXT,
            service_source TEXT,
            support_status TEXT,
            service_agreement_id TEXT,
            FOREIGN KEY (st_id) REFERENCES accounts(st_id)
        )
    """)

    # Opportunities table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS opportunities (
            opportunity_id TEXT PRIMARY KEY,
            opportunity_name TEXT,
            st_id INTEGER,
            account_name TEXT,
            product_line TEXT,
            FOREIGN KEY (st_id) REFERENCES accounts(st_id)
        )
    """)

    # Service Credits table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS service_credits (
            project_id TEXT PRIMARY KEY,
            project_name TEXT,
            practice_name TEXT,
            purchased_credits INTEGER,
            converted_credits INTEGER,
            delivered_credits INTEGER,
            converted_not_delivered INTEGER,
            active_credits INTEGER,
            expiry_category TEXT,
            contract_end_date DATE,
            st_id INTEGER,
            FOREIGN KEY (st_id) REFERENCES accounts(st_id)
        )
    """)

    # A&PS Projects table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS aps_projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id TEXT,
            project_description TEXT,
            customer_name TEXT,
            customer_id INTEGER,
            practice TEXT,
            country TEXT,
            region TEXT,
            project_status TEXT,
            start_date DATE,
            end_date DATE,
            project_size TEXT,
            st_id INTEGER,
            FOREIGN KEY (st_id) REFERENCES accounts(st_id)
        )
    """)

    # Product-Service Mapping table (from LS_SKU file)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS product_service_mapping (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_category TEXT,
            product_name TEXT,
            service_name TEXT,
            service_sku TEXT
        )
    """)

    # Recommendations table (computed/cached)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS recommendations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            st_id INTEGER,
            recommendation_type TEXT,
            opportunity_category TEXT,
            priority TEXT,
            title TEXT,
            description TEXT,
            product_serial TEXT,
            product_name TEXT,
            recommended_services TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (st_id) REFERENCES accounts(st_id)
        )
    """)

    # Create indexes for faster queries
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_install_base_st_id ON install_base(st_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_install_base_support_status ON install_base(support_status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_service_credits_st_id ON service_credits(st_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_recommendations_st_id ON recommendations(st_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_recommendations_type ON recommendations(recommendation_type)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_opportunities_st_id ON opportunities(st_id)")

    conn.commit()
    conn.close()

    return True


def drop_all_tables():
    """Drop all tables (for reset/reload)."""
    conn = get_connection()
    cursor = conn.cursor()

    tables = [
        'recommendations', 'aps_projects', 'service_credits',
        'opportunities', 'install_base', 'product_service_mapping', 'accounts'
    ]

    for table in tables:
        cursor.execute(f"DROP TABLE IF EXISTS {table}")

    conn.commit()
    conn.close()


if __name__ == "__main__":
    create_tables()
    print(f"Database created at: {DB_PATH}")
