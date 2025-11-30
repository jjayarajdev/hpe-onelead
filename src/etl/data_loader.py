"""
ETL pipeline to load Excel data into SQLite database.
"""
import pandas as pd
import sqlite3
import re
from pathlib import Path
from ..database.schema import get_connection, create_tables, drop_all_tables

DATA_DIR = Path(__file__).parent.parent.parent / "data"


def load_install_base(conn):
    """Load Install Base data from DataExportSample.xlsx."""
    file_path = DATA_DIR / "DataExportSample.xlsx"
    df = pd.read_excel(file_path, sheet_name="Install Base")

    # Clean column names
    df.columns = [
        'serial_number', 'product_id', 'line_description', 'product_platform',
        'business_area', 'product_name', 'st_id', 'legacy_business_unit',
        'end_of_life_date', 'end_of_service_date', 'service_start_date',
        'service_end_date', 'service_source', 'support_status', 'service_agreement_id'
    ]

    # Handle (null) strings
    df = df.replace('(null)', None)

    # Convert dates
    for col in ['end_of_life_date']:
        df[col] = pd.to_datetime(df[col], errors='coerce')

    # Insert into database
    for _, row in df.iterrows():
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO install_base
            (serial_number, product_id, product_name, product_platform, business_area,
             st_id, legacy_business_unit, end_of_life_date, end_of_service_date,
             service_start_date, service_end_date, service_source, support_status, service_agreement_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            row['serial_number'], row['product_id'], row['product_name'],
            row['product_platform'], row['business_area'], row['st_id'],
            row['legacy_business_unit'],
            row['end_of_life_date'].strftime('%Y-%m-%d') if pd.notna(row['end_of_life_date']) else None,
            row['end_of_service_date'], row['service_start_date'],
            row['service_end_date'], row['service_source'],
            row['support_status'], row['service_agreement_id']
        ))

    conn.commit()
    print(f"Loaded {len(df)} install base records")
    return df


def load_opportunities(conn):
    """Load Opportunities data from DataExportSample.xlsx."""
    file_path = DATA_DIR / "DataExportSample.xlsx"
    df = pd.read_excel(file_path, sheet_name="Opportunity")

    # Clean column names
    df.columns = ['opportunity_id', 'opportunity_name', 'st_id', 'account_name', 'product_line']

    # Insert into database
    for _, row in df.iterrows():
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO opportunities
            (opportunity_id, opportunity_name, st_id, account_name, product_line)
            VALUES (?, ?, ?, ?, ?)
        """, (
            row['opportunity_id'], row['opportunity_name'], row['st_id'],
            row['account_name'], row['product_line']
        ))

    conn.commit()
    print(f"Loaded {len(df)} opportunity records")
    return df


def load_service_credits(conn):
    """Load Service Credits data from DataExportSample.xlsx."""
    file_path = DATA_DIR / "DataExportSample.xlsx"
    df = pd.read_excel(file_path, sheet_name="Service Credits")

    # Clean column names
    df.columns = [
        'project_id', 'project_name', 'practice_name', 'purchased_credits',
        'converted_credits', 'delivered_credits', 'converted_not_delivered',
        'active_credits', 'expiry_category', 'contract_end_date', 'st_id'
    ]

    # Convert dates
    df['contract_end_date'] = pd.to_datetime(df['contract_end_date'], errors='coerce')

    # Insert into database
    for _, row in df.iterrows():
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO service_credits
            (project_id, project_name, practice_name, purchased_credits, converted_credits,
             delivered_credits, converted_not_delivered, active_credits, expiry_category, contract_end_date, st_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            row['project_id'], row['project_name'], row['practice_name'],
            row['purchased_credits'], row['converted_credits'], row['delivered_credits'],
            row['converted_not_delivered'], row['active_credits'], row['expiry_category'],
            row['contract_end_date'].strftime('%Y-%m-%d') if pd.notna(row['contract_end_date']) else None,
            row['st_id']
        ))

    conn.commit()
    print(f"Loaded {len(df)} service credit records")
    return df


def load_aps_projects(conn):
    """Load A&PS Projects data from DataExportSample.xlsx."""
    file_path = DATA_DIR / "DataExportSample.xlsx"
    df = pd.read_excel(file_path, sheet_name="A&amp;PS Project sample")

    # Insert into database (selecting relevant columns)
    for _, row in df.iterrows():
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO aps_projects
            (project_id, project_description, customer_name, customer_id, practice,
             country, region, project_status, start_date, end_date, project_size, st_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            row.get('Project'), row.get('PRJ Description'), row.get('PRJ Customer'),
            row.get('PRJ Customer ID'), row.get('PRJ Practice'), row.get('Country'),
            row.get('PRJ Region'), row.get('PRJ Status Description'),
            row.get('PRJ Start Date').strftime('%Y-%m-%d') if pd.notna(row.get('PRJ Start Date')) else None,
            row.get('PRJ End Date').strftime('%Y-%m-%d') if pd.notna(row.get('PRJ End Date')) else None,
            row.get('PRJ Size'), row.get('ST ID')
        ))

    conn.commit()
    print(f"Loaded {len(df)} A&PS project records")
    return df


def load_product_service_mapping(conn):
    """Load Product-Service mapping from LS_SKU_for_Onelead.xlsx."""
    file_path = DATA_DIR / "LS_SKU_for_Onelead.xlsx"
    df = pd.read_excel(file_path, sheet_name="Sheet2", header=None)

    # Parse the semi-structured data
    current_category = None
    mappings = []

    for idx, row in df.iterrows():
        # Check for category headers
        col3 = str(row[3]) if pd.notna(row[3]) else ""
        col4 = str(row[4]) if pd.notna(row[4]) else ""

        # Category identifiers
        if col3 in ['Storage SW', 'Storage HW', 'Compute', 'Switches', 'Converged Systems', 'HCI']:
            current_category = col3
            continue

        # Skip headers and empty rows
        if col3 == 'Product' or col3 == 'NaN' or col3 == '' or col3 == 'nan':
            continue

        # Skip the "Fixed SKU" section at the bottom
        if col3 == 'Fixed SKU':
            break

        # Product row - extract product name and services
        product_name = col3.strip() if col3 and col3 != 'nan' else None

        if product_name and current_category:
            # Extract services from columns 4 onwards
            for col_idx in range(4, 12):
                service = str(row[col_idx]) if pd.notna(row[col_idx]) else ""
                service = service.strip()
                if service and service != 'nan' and service != 'NaN':
                    # Extract SKU if present (in parentheses)
                    sku_match = re.search(r'\(([^)]+)\)', service)
                    sku = sku_match.group(1) if sku_match else None

                    # Clean service name
                    service_name = re.sub(r'\s*\([^)]+\)', '', service).strip()

                    if service_name:
                        mappings.append({
                            'product_category': current_category,
                            'product_name': product_name,
                            'service_name': service_name,
                            'service_sku': sku
                        })

    # Insert into database
    cursor = conn.cursor()
    for m in mappings:
        cursor.execute("""
            INSERT INTO product_service_mapping
            (product_category, product_name, service_name, service_sku)
            VALUES (?, ?, ?, ?)
        """, (m['product_category'], m['product_name'], m['service_name'], m['service_sku']))

    conn.commit()
    print(f"Loaded {len(mappings)} product-service mappings")
    return pd.DataFrame(mappings)


def extract_accounts(conn):
    """Extract unique accounts from loaded data."""
    cursor = conn.cursor()

    # Get unique accounts from install_base
    cursor.execute("""
        INSERT OR IGNORE INTO accounts (st_id, account_name)
        SELECT DISTINCT st_id, 'Account ' || st_id
        FROM install_base
        WHERE st_id IS NOT NULL
    """)

    # Update account names from opportunities (which has account names)
    cursor.execute("""
        UPDATE accounts
        SET account_name = (
            SELECT DISTINCT account_name FROM opportunities WHERE opportunities.st_id = accounts.st_id LIMIT 1
        )
        WHERE EXISTS (SELECT 1 FROM opportunities WHERE opportunities.st_id = accounts.st_id)
    """)

    # Add any remaining accounts from service_credits
    cursor.execute("""
        INSERT OR IGNORE INTO accounts (st_id, account_name)
        SELECT DISTINCT st_id, 'Account ' || st_id
        FROM service_credits
        WHERE st_id IS NOT NULL
    """)

    # Add accounts from aps_projects
    cursor.execute("""
        INSERT OR IGNORE INTO accounts (st_id, account_name)
        SELECT DISTINCT st_id, customer_name
        FROM aps_projects
        WHERE st_id IS NOT NULL
    """)

    conn.commit()

    cursor.execute("SELECT COUNT(*) FROM accounts")
    count = cursor.fetchone()[0]
    print(f"Extracted {count} unique accounts")


def load_all_data(reset=True):
    """Load all data from Excel files into the database."""
    if reset:
        drop_all_tables()

    create_tables()
    conn = get_connection()

    try:
        print("Loading data from Excel files...")
        print("-" * 40)

        load_install_base(conn)
        load_opportunities(conn)
        load_service_credits(conn)
        load_aps_projects(conn)
        load_product_service_mapping(conn)
        extract_accounts(conn)

        print("-" * 40)
        print("Data loading complete!")

    except Exception as e:
        print(f"Error loading data: {e}")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    load_all_data()
