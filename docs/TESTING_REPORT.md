# STOCKSENSE AI Testing Report

## Test scope

Testing covered the existing FastAPI backend, the trained ML artifacts and
feature pipeline, the React production build, and an isolated end-to-end API
journey. Existing application code was inspected before testing. No production
database records were modified.

## Environment

- OS: Windows
- Backend: FastAPI, SQLAlchemy, SQLite test database
- ML: Python virtual environment with the saved XGBoost artifacts
- Frontend: Vite, React, Tailwind CSS, Recharts
- Live market provider: Yahoo Finance through the existing yfinance module

## Tests executed

### Backend automated suite

Command:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

Result: **18 passed, 4 subtests passed**.

Covered:

- Authentication registration and password hashing
- Duplicate email protection
- Login and JWT-protected current-user endpoint
- Password policy and invalid credentials
- SQLAlchemy model relationships and uniqueness
- Forecast endpoint with mocked model/data
- Market/ticker and period validation
- Watchlist CRUD, duplicate prevention, and ownership
- Prediction history filtering, pagination, and ownership

### ML automated suite

Command:

```powershell
.\ml\.venv\Scripts\python.exe -m pytest -q tests
```

Result: **3 passed**.

Covered:

- Next-session target alignment
- Feature construction
- Future-data leakage prevention

### ML artifact and data checks

- XGBoost model loaded successfully as `XGBRegressor`.
- Saved feature configuration loaded successfully with **35 feature columns**.
- Evaluation metrics JSON loaded successfully.
- All numeric saved metrics were finite.
- Real AAPL historical retrieval succeeded for 250 rows.
- OHLCV columns were present and finite.
- Technical indicators produced 225 complete rows after warm-up.
- Existing evaluation artifacts include MAE, RMSE, price MAPE, directional
  accuracy, zero-return baseline metrics, and walk-forward validation folds.

The saved test results show the zero-return baseline performed better than the
XGBoost model on the saved AAPL test period for MAE, RMSE, and price MAPE.
Therefore, the model is not claimed to outperform the baseline.

### Isolated end-to-end API journey

The journey used a temporary in-memory SQLite database and a unique test user.
Real AAPL market data and the saved model were used for stock history and
forecasting.

| Step | Result |
|---|---:|
| FastAPI startup and health check | 200 |
| Register test account | 201 |
| Login and receive JWT | 200 |
| Current-user endpoint | 200 |
| AAPL historical data | 200, 21 points |
| AAPL forecast | 200 |
| Forecast response fields | Present and non-null |
| Add AAPL to watchlist | 201 |
| Retrieve watchlist | 200 |
| Retrieve prediction history | 200 |
| Delete watchlist entry | 204 |
| Invalid JWT rejection | 401 |
| TestClient shutdown | Completed |

### Error handling

| Scenario | Observed result |
|---|---:|
| Invalid ticker | 503 |
| Unsupported market on stock history | 422 |
| Expired JWT | 401 |
| Invalid JWT | 401 |
| Market-provider/network failure | 503 |
| Empty provider response | 503 |
| Insufficient historical data | 503 |
| Missing model artifact | 503 |
| Unavailable configured database | 503 from the database dependency |

No fabricated price, prediction, metric, or successful fallback response was
returned in these checks.

### Frontend checks

Commands:

```powershell
cd frontend
npm test
npm run build
npm run lint
```

- Frontend tests: **9 passed** (five Node contract/utility tests and four
  Vite-transformed component/API tests).
- Production build: **passed**.
- Lint: **completed with warnings only**.
- Warnings are non-blocking React advisory rules and do not prevent the build.
- Vite route smoke tests previously returned HTTP 200 for `/login`, `/stocks`,
  `/watchlist`, and `/predictions`.

Component rendering and API endpoint contracts are covered by automated tests.
A local Vite browser smoke check rendered the authenticated dashboard with
mocked API responses at 360, 390, 768, 1366, and 1920 pixel viewport settings.
No overflowing element was detected, and the mobile navigation exposed an
open-navigation control. This was not a live PostgreSQL/yfinance workflow;
those integrations remain covered by backend tests and the API journey.

## Bugs discovered and fixes

No blocking application defects were found during the executed backend, ML,
frontend-test, API-journey, or production-build checks.

The following QA observations remain:

- The backend automated tests use isolated SQLite rather than a live
  PostgreSQL instance.
- Frontend lint reports non-blocking React advisory warnings.
- No browser automation tests are configured for mobile or visual interaction
  coverage.

## Remaining issues and limitations

1. A live PostgreSQL connectivity test was not run because no external or local
   PostgreSQL server was provisioned for this test session. Database model and
   persistence behavior was verified with SQLite.
2. Frontend API calls requiring a configured backend, JWT, and database were not
   driven through a browser automation harness in this run. The API contract
   was verified through focused service tests, FastAPI OpenAPI, and direct
   HTTP/TestClient checks.
3. Yahoo Finance availability is external and can vary by network, ticker, or
   provider rate limits.
4. The saved model evaluation indicates that the naive zero-return baseline
   outperformed XGBoost for the recorded AAPL test metrics.

## Running the application

### Backend

Configure `backend/.env` with a PostgreSQL `DATABASE_URL`, a strong
`JWT_SECRET_KEY`, and:

```env
FRONTEND_URL=http://127.0.0.1:5173
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Then run:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
$env:PYTHONPATH = (Resolve-Path '..').Path
uvicorn app.main:app --reload
```

### Frontend

Copy `frontend/.env.example` to `frontend/.env` and set:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000/api
```

Then run:

```powershell
cd frontend
npm run dev
```

Use `/register` to create an account, `/login` to authenticate, and then
exercise the dashboard, Stock Explorer, watchlist, forecast, and prediction
history workflows.
