# Personal Finance Tracker

A full-stack web app for logging, categorizing, and analyzing personal expenses.
Users get secure JWT authentication, per-user data isolation, interactive
dashboards, monthly budgets, and CSV import/export.

**Stack:** React (Vite) · Flask · PostgreSQL · Chart.js · Docker · GitHub Actions

---

## Features

- 🔐 **JWT auth** — register/login with hashed passwords (bcrypt), access + refresh
  tokens, and strict per-user data isolation on every query.
- 💸 **Transactions** — full CRUD, filtering by type/category/date range, pagination.
- 🏷️ **Categories** — per-user income/expense categories with colors.
- 🎯 **Monthly budgets** — set per-category limits and track spend against them.
- 📊 **Dashboards** — spending-by-category doughnut, month-over-month income/expense
  trend line, and budget progress bars (Chart.js).
- 📁 **CSV import/export** — bulk-import transactions (auto-creating categories) and
  export everything to CSV.
- ✅ **Tested** — 56 pytest tests, ~90% coverage, run against PostgreSQL in CI.
- 🐳 **Containerized** — one `docker compose up` brings up db + API + web.

---

## Quick start (Docker)

```bash
cp .env.example .env          # set your own secrets
docker compose up --build
```

- Web app: http://localhost:8080
- API:     http://localhost:5000/health

Create an account in the UI, or seed a demo user (see below).

---

## Local development

### Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

# Point at a local Postgres, or omit to use the default dev URL.
export DATABASE_URL=postgresql://finance:finance@localhost:5432/finance

flask --app wsgi:app init-db      # create tables
flask --app wsgi:app seed-demo    # optional: demo user + ~6 months of data
flask --app wsgi:app run          # http://localhost:5000
```

Demo credentials after `seed-demo`: **demo@example.com** / **demo1234**

### Frontend

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173 (proxies /api -> :5000)
```

---

## Running tests

```bash
cd backend
source .venv/bin/activate
pytest                      # runs with coverage; fails under 80%
```

Tests default to in-memory SQLite (hermetic, fast). CI runs the same suite against
a real PostgreSQL service — set `TEST_DATABASE_URL` to do so locally.

---

## Database schema

Normalized, with every row owned by a user and cascading deletes.

```
users
  id · email (unique) · password_hash · created_at

categories                       (unique: user_id + name)
  id · user_id → users · name · kind (income|expense) · color · created_at

transactions
  id · user_id → users · category_id → categories (nullable, SET NULL)
     · amount · type (income|expense) · description · occurred_on · created_at

budgets                          (unique: user_id + category_id + year + month)
  id · user_id → users · category_id → categories · year · month · amount · created_at
```

---

## API reference

All `/api/*` routes except register/login require
`Authorization: Bearer <access_token>`.

### Auth
| Method | Path                 | Description                     |
|--------|----------------------|---------------------------------|
| POST   | `/api/auth/register` | Create account, returns tokens  |
| POST   | `/api/auth/login`    | Log in, returns tokens          |
| POST   | `/api/auth/refresh`  | New access token (refresh token)|
| GET    | `/api/auth/me`       | Current user profile            |

### Categories
| Method | Path                   | Description        |
|--------|------------------------|--------------------|
| GET    | `/api/categories`      | List categories    |
| POST   | `/api/categories`      | Create category    |
| PUT    | `/api/categories/<id>` | Update category    |
| DELETE | `/api/categories/<id>` | Delete category    |

### Transactions
| Method | Path                           | Description                               |
|--------|--------------------------------|-------------------------------------------|
| GET    | `/api/transactions`            | List (filters: type, category_id, start, end, page, per_page) |
| POST   | `/api/transactions`            | Create transaction                        |
| GET    | `/api/transactions/<id>`       | Get one                                   |
| PUT    | `/api/transactions/<id>`       | Update                                    |
| DELETE | `/api/transactions/<id>`       | Delete                                    |
| GET    | `/api/transactions/export`     | Download all as CSV                       |
| POST   | `/api/transactions/import`     | Bulk import from CSV (`file` multipart)   |

### Budgets
| Method | Path                | Description                         |
|--------|---------------------|-------------------------------------|
| GET    | `/api/budgets`      | List (filters: year, month)         |
| POST   | `/api/budgets`      | Create budget                       |
| PUT    | `/api/budgets/<id>` | Update amount                       |
| DELETE | `/api/budgets/<id>` | Delete                              |

### Reports (dashboard)
| Method | Path                         | Description                                |
|--------|------------------------------|--------------------------------------------|
| GET    | `/api/reports/summary`       | Income/expense/net (optional year, month)  |
| GET    | `/api/reports/by-category`   | Totals grouped by category (type param)    |
| GET    | `/api/reports/monthly-trend` | Per-month income/expense for a year        |
| GET    | `/api/reports/budget-status` | Budget vs. actual for a month              |

### CSV format

```
date,type,amount,category,description
2026-01-02,income,4200.00,Salary,January salary
2026-01-03,expense,1500.00,Rent,Apartment rent
```

See [`sample-transactions.csv`](sample-transactions.csv). Unknown categories are
created automatically on import; malformed rows are skipped and reported.

---

## Project layout

```
finance-tracker/
├── backend/            # Flask API
│   ├── app/
│   │   ├── __init__.py       # application factory
│   │   ├── config.py         # dev / testing / production config
│   │   ├── extensions.py     # db, jwt, bcrypt, cors, migrate
│   │   ├── models/           # User, Category, Transaction, Budget
│   │   ├── schemas/          # marshmallow request validation
│   │   ├── api/              # auth, categories, transactions, budgets, reports
│   │   ├── commands.py       # flask init-db / seed-demo
│   │   └── utils/
│   ├── tests/                # pytest suite (~90% coverage)
│   ├── Dockerfile
│   └── requirements*.txt
├── frontend/           # React + Vite SPA
│   ├── src/
│   │   ├── api/client.js     # axios + token refresh
│   │   ├── context/          # auth context
│   │   ├── charts/           # Chart.js components
│   │   ├── components/       # layout, protected route
│   │   └── pages/            # Login, Register, Dashboard, Transactions, Budgets
│   ├── Dockerfile            # multi-stage build → nginx
│   └── nginx.conf
├── .github/workflows/ci.yml  # backend tests + frontend build + docker build
└── docker-compose.yml
```

---

## Deployment notes

The backend serves on gunicorn (`wsgi:app`) and reads `DATABASE_URL`,
`SECRET_KEY`, and `JWT_SECRET_KEY` from the environment. The frontend builds to
static files served by nginx, which proxies `/api` to the backend. On a platform
like Render, deploy the backend as a web service with a managed Postgres instance
and the frontend as a static site (set `VITE_API_URL` to the backend URL at build
time), or ship both containers from `docker-compose.yml`.
