# ForecastIQ
A multi-tenant web app where a small shop uploads its past sales as a CSV file, and the system forecasts demand for the next 4 weeks and warns when stock is likely to run out.

> A two-person learning project. We are building every layer together: React frontend, FastAPI backend, PostgreSQL, data pipeline, machine learning and deployment. Work in progress; see the status below.

## Why

Small shops often order stock by gut feeling: order too little and customers leave, order too much and money sits on shelves. ForecastIQ turns sales history into a forecast and a clear reorder warning.

## Status

| Area | State |
|---|---|
| Repo, branch protection, pull request reviews | Done |
| Backend skeleton (FastAPI, settings from environment, `/health`) | Done |
| Tests and CI (pytest, GitHub Actions) | Done |
| Database models and Alembic migrations (users, shops, memberships) | <In progress / Done> |
| Auth, shops and roles | Planned |
| CSV upload, validation and cleaning | Planned |
| Forecast models and evaluation | Planned |
| Dashboard (charts, alerts, admin) | Planned |
| Docker and free-tier deployment | Planned |

## Planned features (MVP)

- Register and log in (argon2 password hashing, short-lived JWT), shops (tenants) and roles: owner, analyst, viewer
- CSV upload with a validation report that names the bad rows
- Forecasts per product for the next 28 days with a naive baseline, moving average, linear regression and random forest
- Model comparison by MAPE and MAE, so we always see whether a model beats the baseline
- Dashboard with history, forecast and error band, plus low-stock alerts
- Audit log, login lockout, strict CORS, server-side role checks on every endpoint

## Architecture

```
Browser (React + Vite)
   |  HTTPS + JWT
   v
FastAPI API  ---- starts ---->  Training job (pandas, scikit-learn)
   |                                   |
   v                                   v
PostgreSQL  <----- models, forecasts, alerts
```

Every table that holds shop data has a `shop_id`, and every query filters by the shop of the logged-in user, so one shop can never read another shop's data.

## Tech stack

| Layer | Technology |
|---|---|
| Backend | FastAPI, SQLAlchemy 2, Alembic, Pydantic settings |
| Database | PostgreSQL (Docker locally) |
| ML and data | pandas, scikit-learn |
| Frontend | React + Vite |
| Tests and CI | pytest, GitHub Actions |
| Hosting (planned) | Free tiers |

## Project structure

```
backend/
  app/
    core/        settings, database
    models/      SQLAlchemy models
    main.py      FastAPI app
  tests/
  alembic/       migrations
  requirements.txt
  requirements-dev.txt
frontend/        React app
docs/            project brief and design notes
docker-compose.yml
```

## Getting started (Windows PowerShell)

Requirements: Python 3.14 (same as CI), Node 20+, Docker.

### 1. Database

Create a `.env` in the repo root (see `.env.example`):

```
POSTGRES_PASSWORD=<generate a strong password>
```

```powershell
docker compose up -d
```

### 2. Backend

Copy `backend/.env.example` to `backend/.env` and fill in the values (never commit `.env`). Generate a secret key with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload
```

Check http://127.0.0.1:8000/health, which returns `{"status": "ok"}`.

### 3. Tests

```powershell
cd backend
python -m pytest -v
```

Tests use dummy settings and an in-memory database, so they do not need a `.env` file.

## Data model (planned)

users, shops, memberships (user, shop and role), products, sales (unique per shop, product and date), model_versions, forecasts, alerts, audit_logs. Details are in [docs](docs/).

## Forecasting approach

We forecast daily units sold per product for the next 28 days and always compare against a simple baseline. Models, in the order we learn them: naive baseline, moving average, linear regression with lag features, random forest (gradient boosting as a stretch goal).

Evaluation uses a time-based split (train on the past, test on the most recent weeks) to avoid data leakage, and these metrics:

```
MAPE = (100 / n) * sum( |y_t - yhat_t| / |y_t| )
MAE  = (1 / n) * sum( |y_t - yhat_t| )
```

## How we work

- Work is split into vertical slices (database to screen); each slice has an owner and a reviewer, and roles swap on the next slice.
- Nothing is merged to `main` without a pull request, one approval from the other person and a green CI run.
- Secrets live only in environment variables; `.env` files are never committed.

## Team

| Name | Role |
|---|---|
| Kalaippiriyan | Backend, DevOps and deployment; reviews data and ML |
| Koshika | Data pipeline and ML; reviews backend and DevOps |

Both of us work on every layer through slice swaps and pair sessions.

## Roadmap

- [x] Repo, CI and tests
- [ ] Database models and migrations
- [ ] Auth, shops and roles
- [ ] CSV upload and validation
- [ ] Forecast models and evaluation
- [ ] Dashboard, alerts and admin
- [ ] Deployment, security pass and threat model
- [ ] Screenshots and live demo
