# STOCKSENSE AI

STOCKSENSE AI is a production-oriented full-stack platform for stock-market
analytics and next-trading-day price-return forecasting. It combines real
historical market data, leakage-aware feature engineering, an XGBoost model,
FastAPI services, PostgreSQL persistence, JWT authentication, and a React
dashboard.

## Features

- Historical OHLCV data for supported Indian and US tickers through yfinance.
- Stock Explorer with closing-price, volume, and available technical-indicator
  views.
- Leakage-safe technical and historical price feature pipeline.
- XGBoost next-trading-day return forecasting with saved model configuration.
- Chronological evaluation, walk-forward validation, and zero-return baseline.
- JWT authentication with Argon2 password hashing.
- PostgreSQL-backed users, watchlists, forecasts, and prediction history.
- User-scoped watchlist and prediction-history APIs.
- Responsive React dashboard with Vite, Tailwind CSS, Recharts, and Axios.

## Technology stack

- **Frontend:** React 19, JavaScript, Vite, Tailwind CSS, React Router,
  Axios, Recharts, Lucide React
- **Backend:** Python 3.13, FastAPI, Uvicorn, Pydantic Settings
- **Database:** PostgreSQL, SQLAlchemy 2.0, Alembic
- **Authentication:** JWT access tokens, Argon2 password hashing
- **Machine learning:** Pandas, NumPy, scikit-learn, XGBoost, yfinance
- **Deployment:** Vercel frontend, Render Docker backend, hosted PostgreSQL

## Architecture

```text
frontend/  React UI, routing, auth context, API services, charts
backend/   FastAPI routes, schemas, auth, database sessions, services
ml/        Market collection, cleaning, EDA, features, training, artifacts
database/  Project-level database workspace
tests/     ML and cross-layer tests
docs/      Testing and deployment documentation
```

The backend reuses the ML data-collection and feature-engineering modules for
historical data and forecasts. API routes do not train models during requests.
Authenticated watchlist and prediction-history queries are scoped to the
current user.

## Repository layout

- `backend/app/` — FastAPI application, routes, schemas, services, models,
  security, and database connection.
- `backend/alembic/` — PostgreSQL migration configuration and revisions.
- `frontend/src/` — React pages, reusable components, context, and services.
- `ml/data_collection/` — yfinance retrieval and market configuration.
- `ml/preprocessing/` — cleaning and validation.
- `ml/eda/` — exploratory analysis and chart generation.
- `ml/feature_engineering/` — causal indicators, price features, and targets.
- `ml/models/` and `ml/training/` — XGBoost training and evaluation.
- `ml/artifacts/xgboost/` — tracked model/configuration files required by the
  backend forecast service.
- `docs/` — [testing report](docs/TESTING_REPORT.md) and
  [deployment guide](docs/DEPLOYMENT_GUIDE.md).

## Prerequisites

- Python 3.13
- Node.js and npm
- PostgreSQL for persistent local/backend operation
- Git

No secrets, database credentials, or provider accounts are included.

## Environment configuration

Copy the relevant examples and replace placeholders locally:

```powershell
Copy-Item .env.example .env
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
```

Set at minimum:

- Backend `DATABASE_URL`
- Backend `JWT_SECRET_KEY`
- Backend `FRONTEND_URL`
- Backend `SMTP_HOST`, `SMTP_FROM_EMAIL`, and SMTP transport/auth values for password-reset email
- Frontend `VITE_API_BASE_URL`

Never put `DATABASE_URL`, `JWT_SECRET_KEY`, or database passwords in frontend
variables. `.env` files are ignored by Git; only placeholder examples are
intended for upload.

Password reset uses the configured SMTP server; set `SMTP_USERNAME` and
`SMTP_PASSWORD` when the server requires authentication. `SMTP_STARTTLS` is
enabled by default; use `SMTP_USE_SSL=true` for an implicit-TLS SMTP endpoint.
Reset tokens expire after `PASSWORD_RESET_TOKEN_EXPIRE_MINUTES` (30 by default).
Phone numbers are optional at registration, stored in normalized form, and
must be unique when supplied.

## Backend installation and startup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd ..
$env:PYTHONPATH = (Resolve-Path '.').Path
cd backend
alembic upgrade head
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`. Swagger is at
`http://127.0.0.1:8000/docs`; health is at `/api/health`.

## Frontend installation and startup

```powershell
cd frontend
npm install
npm run dev
```

The Vite application is available at `http://127.0.0.1:5173`.

## ML installation and training

```powershell
cd ml
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd ..
python -m ml.training.train
python -m ml.evaluate_markets
python -m ml.backtest_markets
```

Training and evaluation require real historical data and do not create fake
prices. Model evaluation reports price and daily-return metrics against the
previous-close baseline. The market backtest compares expanding-window pooled
and ticker-specific XGBoost fits on chronological folds. Reports are written
under `ml/artifacts/evaluation/`; training writes a candidate model to the
evaluation directory and never replaces the production model automatically.
All market prices use unadjusted Yahoo Finance `Close`.

## Testing

## Background worker

Run the API and prediction worker as two separate processes.

From the repository root:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
$env:PYTHONPATH = (Resolve-Path '..').Path
python run_prediction_worker.py
```

The worker checks pending prediction records every 30 minutes and does not
require the frontend or a browser session. It uses the same `DATABASE_URL`
and PostgreSQL database as the backend. A separate Render worker service can
use `backend/worker.Dockerfile` with the repository root as the build context.

Backend tests use an isolated SQLite database:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

ML tests:

```powershell
cd ..
.\ml\.venv\Scripts\python.exe -m pytest -q tests
```

Frontend checks:

```powershell
cd frontend
npm test
npm run build
npm run lint
```

The frontend suite includes five Node contract/utility tests and four
Vite-transformed component/API tests. Lint currently completes with existing
non-blocking React advisory warnings.

The verified QA results and known limitations are in
[docs/TESTING_REPORT.md](docs/TESTING_REPORT.md).

## Deployment

Deployment uses Vercel for `frontend/`, Render's Docker runtime for
`backend/Dockerfile`, and a separately provisioned hosted PostgreSQL database.
Configure production environment variables in provider secret settings and
run `alembic upgrade head` against the hosted database before using
persistence-dependent endpoints.

See [docs/DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md) for provider setup,
Docker build context, migrations, CORS, security, and verification steps.

## Current validation status

The latest QA run recorded 18 backend tests (including four period subtests),
3 ML tests, and 9 frontend tests passing. The frontend production build
passed; lint completed with existing non-blocking warnings. Responsive browser
verification remains environment-dependent and is documented in the testing
report. The saved model evaluation is retained as an engineering artifact; it
does not claim that XGBoost outperforms the zero-return baseline.
