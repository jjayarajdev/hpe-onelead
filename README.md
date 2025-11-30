# OneLead

Cross-sell and upsell recommendation application for HPE Services sales teams.

## Overview

OneLead analyzes customer install base data to identify sales opportunities across three categories:

- **Hardware (HW)**: Equipment replacements, upgrades, expansions
- **Services (SVC)**: Support renewals, health checks, assessments
- **Software (SW)**: OS upgrades, firmware updates, licensing

## Features

- **Dashboard**: Overview of all recommendations with priority and category breakdown
- **Customer 360**: Deep dive into individual customer data, install base, and credits
- **Opportunities List**: Filterable list of all recommendations with export capability
- **Data Management**: Upload new data files and regenerate recommendations

## Quick Start

### Prerequisites

- Python 3.9+
- pip

### Installation

```bash
# Clone the repository
cd onelead

# Install dependencies
pip install -r requirements.txt

# Initialize database with sample data
python -m src.database.init_db

# Run the application
streamlit run app/main.py
```

The app will open at `http://localhost:8501`

## Data Sources

Place these Excel files in the `data/` directory:

| File | Description |
|------|-------------|
| `DataExportSample.xlsx` | Customer data with Install Base, Opportunities, Service Credits, A&PS Projects |
| `LS_SKU_for_Onelead.xlsx` | Product-to-service mapping matrix |

## Recommendation Types

| Type | Priority | Category | Trigger |
|------|----------|----------|---------|
| Expired Support | High | Services | Product support has expired or is uncovered |
| End of Life | High/Medium | Hardware | Product is past or approaching EOL date |
| Credit Expiry | High/Medium | Services | Service credits expiring within 90-180 days |
| Upsell | Low | Varies | Value-add services based on install base |

## Project Structure

```
onelead/
├── app/
│   ├── main.py                 # Main dashboard
│   ├── components/
│   │   ├── charts.py           # Plotly chart components
│   │   ├── filters.py          # Sidebar filter components
│   │   └── tables.py           # Data table components
│   └── pages/
│       ├── 1_Customer_360.py   # Customer detail view
│       ├── 2_Opportunities.py  # Opportunities list
│       └── 3_Data_Management.py # Data upload/refresh
├── src/
│   ├── database/
│   │   ├── schema.py           # SQLite schema definitions
│   │   ├── queries.py          # Database query functions
│   │   └── init_db.py          # Database initialization
│   ├── etl/
│   │   └── data_loader.py      # Excel to SQLite ETL
│   ├── recommendation/
│   │   └── engine.py           # Recommendation generation
│   └── utils/
│       └── helpers.py          # Utility functions
├── data/
│   ├── DataExportSample.xlsx   # Customer data
│   └── LS_SKU_for_Onelead.xlsx # Product-service mapping
└── onelead.db                  # SQLite database
```

## Usage

### Filtering Recommendations

1. Use the sidebar to filter by customer
2. Apply quick filters: "Has expired support", "Has expiring credits", "Has EOL products"
3. Use in-page filters for Priority, Type, and Category

### Exporting Data

- **Customer Report**: Export individual customer data from Customer 360 page
- **Opportunities**: Export filtered recommendations as Excel or CSV

### Refreshing Data

1. Go to Data Management page
2. Upload new Excel files (optional)
3. Click "Refresh All Data" to reload and regenerate recommendations

## Configuration

The application uses SQLite for data storage. The database file (`onelead.db`) is created automatically on first run.

To reset the database:
```bash
python -c "from src.database.init_db import initialize_database; initialize_database(reset=True)"
```

## Tech Stack

- **Frontend**: Streamlit
- **Database**: SQLite
- **Charts**: Plotly
- **Data Processing**: Pandas
- **Excel Handling**: openpyxl

## License

Internal HPE use only.
