# Finances Analyzer

API built with FastAPI to synchronize banking transactions from Excel files to Notion database.

## Features

- Upload Excel files (.xls/.xlsx) through Swagger UI
- Automatic duplicate detection and filtering
- Chilean Peso (CLP) currency formatting
- Handles both charges (negative) and deposits (positive)
- Environment variables configuration

## Project Structure

```
.
├── main.py                 # Main FastAPI application
├── pyproject.toml         # Project configuration and dependencies
├── schemas.py             # Pydantic models
├── docker-compose.yaml    # Docker services configuration
├── Dockerfile            # FastAPI service image
├── database/
│   ├── models.py          # SQLAlchemy models and DB config
│   └── sync.py            # Sync operations
├── routers/
│   ├── files.py           # File upload endpoints
│   └── info.py            # Information endpoints
├── utils/
│   ├── currency.py        # Currency utilities
│   ├── database_manager.py # Database management
│   ├── date.py            # Date utilities
│   ├── excel.py           # Excel processing
│   ├── notion_helper.py   # Notion API helpers
│   └── utils.py           # General utilities
└── diagrams/              # Project diagrams
```

## Installation

### 1. Clone and setup environment

Install dependencies using UV:

```bash
# Option 1: Direct sync
uv sync

# Option 2: Create virtual environment first, then sync
uv venv
uv sync
```

### 2. Configure environment variables

Create a `.env` file in the project root with your Notion credentials:

```bash
NOTION_API_KEY=secret_your_token_here
DATABASE_ID=291b0f9e9e4f8094b6f0cf2acbccb0e8
NOTION_VERSION=2022-06-28
```

### 3. Get Notion API token

1. Go to https://www.notion.so/my-integrations
2. Create a new integration
3. Copy the "Internal Integration Token"
4. In your Notion page: "..." → "Add connections" → Select your integration

### 4. Run the API

```bash
uvicorn main:app --reload
```

The API will be available at: http://localhost:8000

Interactive documentation: http://localhost:8000/docs

## Usage

### Excel File Format

Your Excel file should contain the following columns:

| Date | Description | Charge | Deposit | Balance |
|------|-------------|--------|---------|---------|
| 01-09-2025 | Supermarket | 45500 | | 954500 |
| 02-09-2025 | Salary | | 2000000 | 2954500 |

### API Endpoints

#### `POST /upload-finance-data`

Upload your Excel file. Parameters:
- `file`: .xls or .xlsx file
- `skip_duplicates`: true/false (default: true)

**Duplicate detection**: Compares Date + Description + Amount to avoid duplicates.

#### `GET /database-info`

Get information about your Notion database.

#### `POST /test-row`

Test creating a single transaction.

## Excel to Notion Mapping

| Excel | Notion |
|-------|--------|
| Description | Expense name (Title) |
| Charge (negative) / Deposit (positive) | Money (Number) |
| - | Notes (Text) |
| Date | Date of Expense (Date) |

## Duplicate Detection

When uploading the same file with an additional transaction:
- Only new transactions will be added
- Existing transactions will be skipped
- You will receive a summary: successful / skipped / failed

## Notes

- Amounts are automatically cleaned ($ 1.000.000 → 1000000)
- Dates are converted to ISO format (01-09-2025 → 2025-09-01)
- Charge = negative amount (expense)
- Deposit = positive amount (income)
- Notes field is always filled with "-"