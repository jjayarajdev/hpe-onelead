# OneLead Technical Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        Streamlit UI                              │
│  ┌──────────┐  ┌──────────────┐  ┌─────────────┐  ┌───────────┐ │
│  │Dashboard │  │Customer 360  │  │Opportunities│  │Data Mgmt  │ │
│  └────┬─────┘  └──────┬───────┘  └──────┬──────┘  └─────┬─────┘ │
└───────┼───────────────┼─────────────────┼───────────────┼───────┘
        │               │                 │               │
        ▼               ▼                 ▼               ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Components Layer                            │
│  ┌──────────┐  ┌──────────────┐  ┌──────────────────────────┐   │
│  │ charts.py│  │  tables.py   │  │      filters.py          │   │
│  └────┬─────┘  └──────┬───────┘  └────────────┬─────────────┘   │
└───────┼───────────────┼────────────────────────┼────────────────┘
        │               │                        │
        ▼               ▼                        ▼
┌─────────────────────────────────────────────────────────────────┐
│                       Query Layer                                │
│                      queries.py                                  │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                      SQLite Database                             │
│  ┌──────────┐  ┌──────────────┐  ┌──────────────┐               │
│  │ accounts │  │ install_base │  │recommendations│               │
│  └──────────┘  └──────────────┘  └──────────────┘               │
│  ┌──────────────────┐  ┌────────────────┐  ┌─────────────┐      │
│  │  service_credits │  │  opportunities │  │aps_projects │      │
│  └──────────────────┘  └────────────────┘  └─────────────┘      │
└─────────────────────────────────────────────────────────────────┘
```

## Data Flow

### 1. ETL Pipeline

```
Excel Files                    ETL Process                    SQLite
    │                              │                             │
    ▼                              ▼                             ▼
┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐
│DataExportSample  │───▶│  data_loader.py  │───▶│   accounts       │
│  - Install Base  │    │                  │    │   install_base   │
│  - Opportunities │    │  • Read sheets   │    │   opportunities  │
│  - Credits       │    │  • Clean data    │    │   service_credits│
│  - Projects      │    │  • Map columns   │    │   aps_projects   │
└──────────────────┘    │  • Insert rows   │    └──────────────────┘
                        └──────────────────┘
┌──────────────────┐              │              ┌──────────────────┐
│LS_SKU_for_Onelead│─────────────▶│─────────────▶│product_service_  │
│  - Product SKUs  │                             │    mapping       │
│  - Service names │                             └──────────────────┘
└──────────────────┘
```

### 2. Recommendation Engine

```python
# Example: How recommendations are generated

class RecommendationEngine:
    def generate_expired_support_recommendations(self):
        # 1. Query install base for expired/uncovered products
        install_base = get_install_base()
        expired = install_base[
            install_base['support_status'].str.contains('Expired|Uncovered')
        ]

        # 2. For each expired product, find matching services
        for product in expired:
            services = self._match_product_to_services(
                product['product_name'],
                product['product_platform']
            )

            # 3. Classify into category (hardware/services/software)
            category = self._classify_category('expired_support', services)

            # 4. Insert recommendation
            insert_recommendation(
                st_id=product['st_id'],
                rec_type='expired_support',
                category=category,  # 'services' for support renewals
                priority='high',
                title=f"Renew support: {product['product_name']}",
                description=f"Support expired. Status: {product['support_status']}",
                services=service_list
            )
```

## Database Schema

### Core Tables

```sql
-- Accounts (aggregated from install base)
CREATE TABLE accounts (
    st_id INTEGER PRIMARY KEY,      -- Sales Territory ID
    account_name TEXT,
    product_count INTEGER,          -- Total products
    uncovered_count INTEGER,        -- Products without support
    total_credits INTEGER           -- Active service credits
);

-- Install Base (customer equipment)
CREATE TABLE install_base (
    id INTEGER PRIMARY KEY,
    st_id INTEGER,                  -- FK to accounts
    account_name TEXT,
    serial_number TEXT,
    product_name TEXT,
    product_platform TEXT,
    support_status TEXT,            -- 'Expired', 'Uncovered', 'Covered'
    end_of_life_date TEXT
);

-- Recommendations (generated)
CREATE TABLE recommendations (
    id INTEGER PRIMARY KEY,
    st_id INTEGER,                  -- FK to accounts
    recommendation_type TEXT,       -- 'expired_support', 'eol', 'credit_expiry', 'upsell'
    opportunity_category TEXT,      -- 'hardware', 'services', 'software'
    priority TEXT,                  -- 'high', 'medium', 'low'
    title TEXT,
    description TEXT,
    product_serial TEXT,
    product_name TEXT,
    recommended_services TEXT,
    created_at TIMESTAMP
);
```

### Entity Relationships

```
accounts (1) ──────< (N) install_base
    │
    └──────────────< (N) recommendations
    │
    └──────────────< (N) service_credits
    │
    └──────────────< (N) opportunities
    │
    └──────────────< (N) aps_projects
```

## Category Classification Logic

```python
# How recommendations are categorized

CATEGORY_RULES = {
    'expired_support': 'services',   # Support renewal = services opportunity
    'eol': 'hardware',               # End of life = hardware replacement
    'credit_expiry': 'services',     # Use credits on professional services
    'upsell': 'dynamic'              # Based on recommended service type
}

# For upsell, analyze the service name
HARDWARE_KEYWORDS = ['install', 'upgrade', 'expansion', 'replacement']
SOFTWARE_KEYWORDS = ['os upgrade', 'firmware', 'license', 'patch']
SERVICES_KEYWORDS = ['health check', 'migration', 'assessment', 'analysis']
```

## Example: End-to-End Flow

### Scenario: Customer with Expired Support

**1. Input Data (Excel)**
```
Install Base Sheet:
| ST_ID | Account        | Serial    | Product           | Support Status |
|-------|----------------|-----------|-------------------|----------------|
| 12345 | Acme Corp      | ABC123    | DL360p Gen8       | Expired        |
```

**2. ETL Processing**
```python
# data_loader.py extracts and inserts:
cursor.execute("""
    INSERT INTO install_base
    (st_id, account_name, serial_number, product_name, support_status)
    VALUES (12345, 'Acme Corp', 'ABC123', 'DL360p Gen8', 'Expired')
""")
```

**3. Recommendation Generation**
```python
# engine.py generates:
insert_recommendation(
    st_id=12345,
    rec_type='expired_support',
    category='services',
    priority='high',
    title='Renew support: DL360p Gen8',
    description='Support expired. Status: Expired',
    product_serial='ABC123',
    product_name='DL360p Gen8',
    services='Support Renewal, Health Check'
)
```

**4. UI Display**

Dashboard shows:
```
┌────────────────────────────────────────────────────────┐
│  Priority Recommendations                               │
├──────────┬──────┬────────────┬─────────────────────────┤
│ Priority │ Cat  │ Type       │ Issue                   │
├──────────┼──────┼────────────┼─────────────────────────┤
│ HIGH     │ SVC  │ Support    │ Renew support: DL360p   │
│          │      │ Expired    │ Gen8                    │
└──────────┴──────┴────────────┴─────────────────────────┘
```

## Query Examples

### Get High Priority Recommendations for a Customer

```python
from src.database.queries import get_recommendations

# Get all high priority recommendations for ST_ID 12345
recommendations = get_recommendations(
    st_id=12345,
    priority='high',
    category='services'
)

# Result DataFrame:
#   account_name | priority | opportunity_category | title              | ...
#   Acme Corp    | high     | services             | Renew support: ... | ...
```

### Get Dashboard Metrics

```python
from src.database.queries import get_dashboard_metrics, get_category_counts

metrics = get_dashboard_metrics()
# {
#     'total_accounts': 10,
#     'total_recommendations': 59,
#     'uncovered_products': 30,
#     'eol_products': 27,
#     'total_products': 63
# }

categories = get_category_counts()
# {'hardware': 27, 'services': 32}
```

## Adding New Recommendation Types

To add a new recommendation type:

1. **Update engine.py**
```python
def generate_new_type_recommendations(self):
    # Query relevant data
    data = get_some_data()

    for item in data:
        # Determine category
        category = self._classify_category('new_type', services)

        # Insert recommendation
        insert_recommendation(
            st_id=item['st_id'],
            rec_type='new_type',
            category=category,
            priority='medium',
            title=f"New opportunity: {item['name']}",
            description="...",
            services="..."
        )
```

2. **Update queries.py** (if filtering needed)
```python
# Add to type_mapping in get_recommendations if needed
```

3. **Update UI** (tables.py)
```python
type_labels = {
    'expired_support': 'Support Expired',
    'eol': 'End of Life',
    'credit_expiry': 'Credit Expiry',
    'upsell': 'Upsell',
    'new_type': 'New Type'  # Add here
}
```

## Performance Considerations

- **SQLite**: Suitable for single-user or small team usage (< 100k records)
- **Caching**: Streamlit's `@st.cache_data` can be added for expensive queries
- **Indexing**: Consider adding indexes on `st_id` and `priority` for larger datasets

```sql
CREATE INDEX idx_recommendations_st_id ON recommendations(st_id);
CREATE INDEX idx_recommendations_priority ON recommendations(priority);
CREATE INDEX idx_install_base_st_id ON install_base(st_id);
```

## Security Notes

- No authentication implemented (add if deploying externally)
- Excel file uploads should be validated for expected schema
- Database file should be secured with appropriate file permissions
