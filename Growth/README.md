# SmallBiz Finance

A self-hosted small business finance tracker with tax prep, expense tracking, invoicing, and growth analytics. Similar to TurboTax/QuickBooks but runs entirely on your machine — no cloud dependencies.

## Features

- **Transaction Tracking** — Income, expenses, transfers with category auto-assignment
- **Smart CSV Import** — Upload bank statements, auto-detect columns, auto-categorize, duplicate detection
- **Tax Center** — Schedule C mapping, quarterly estimated tax, SE tax calc, deduction finder
- **Invoicing** — Create invoices with line items, tax calculation, mark as paid
- **Financial Reports** — P&L, expense breakdown, income trends, cash flow
- **Google Drive** — Import files from Drive, backup your database
- **Dashboard** — Charts, stats, recent transactions at a glance

## Quick Start

### Option 1: Docker (recommended)
```bash
cp .env.example .env
docker compose up --build
```
Open http://localhost:3000

### Option 2: Manual
```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```
Open http://localhost:3000

## Tax Module

Pre-configured for US self-employment:
- **Schedule C** line-item mapping (Lines 1-30)
- **SE Tax** — 15.3% (12.4% SS + 2.9% Medicare) on 92.35% of net profit
- **Quarterly Estimates** — Auto-calculated with due dates
- **QBI Deduction** — 20% qualified business income
- **Deduction Finder** — Flags missing home office, vehicle, health insurance, retirement deductions
- **Federal Tax Brackets** — 2025 and 2026 rates included

## CSV Import

Supports CSV, TSV, and XLSX. Auto-detects:
- Bank statements (Date, Description, Amount/Debit/Credit)
- POS/sales data (Item, Qty, Price, Total)
- Expense reports (Vendor, Category, Amount)

Auto-categorizes using keyword rules (e.g., "SHELL" → Car & Truck, "STAPLES" → Office Expense).

## Google Drive Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a project → Enable Google Drive API
3. Create OAuth 2.0 credentials (Desktop App type)
4. Download the JSON and save as `data/google_credentials.json`
5. Connect via the Google Drive page in the app

## Project Structure

```
Growth/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI app
│   │   ├── database.py      # SQLite setup
│   │   ├── models.py        # SQLAlchemy models
│   │   ├── seed.py          # Default categories & tax rules
│   │   └── routers/         # API endpoints
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx           # Main app with routing
│   │   ├── api.js            # API client
│   │   └── pages/            # All page components
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── docker-compose.yml
└── .env.example
```

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/health` | Health check |
| `GET/POST /api/accounts` | Chart of accounts |
| `GET/POST /api/categories` | Income/expense categories |
| `GET/POST /api/transactions` | Transactions with filtering |
| `GET /api/transactions/summary` | YTD totals |
| `GET/POST /api/expenses` | Expense tracking |
| `GET/POST /api/invoices` | Invoice management |
| `GET /api/reports/*` | P&L, cash flow, trends |
| `POST /api/import/upload` | Smart CSV import |
| `GET /api/tax/summary` | Full tax summary |
| `GET /api/tax/schedule-c` | Schedule C breakdown |
| `GET /api/tax/quarterly-estimate` | Quarterly payments |
| `GET /api/drive/*` | Google Drive integration |

## License

MIT
