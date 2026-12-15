# STOCKSENSE AI Deployment Guide

This guide prepares STOCKSENSE AI for:

- **Frontend:** Vercel
- **Backend:** Render using `backend/Dockerfile`
- **Database:** Hosted PostgreSQL

No deployment or external database is created automatically. Production URLs,
credentials, and secrets must be entered in provider dashboards.

## 1. Prepare GitHub

1. Push the repository to GitHub.
2. Confirm `.env` files, virtual environments, `node_modules`, and local
   generated files are not tracked.
3. Keep `ml/artifacts/xgboost/` in the repository when forecasts must run from
   the backend image. The current model bundle is approximately 0.69 MB.
4. Never commit PostgreSQL credentials, JWT secrets, or provider API keys.

The backend Dockerfile expects the **repository root as its build context**
because it copies both `backend/` and `ml/`.

## 2. Create hosted PostgreSQL

Create a PostgreSQL database with the hosted provider of your choice. Use its
private or SSL-enabled connection string and keep it out of source control.

Set this Render environment variable:

```text
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE
```

URL-encode special characters in the username or password when required by
the provider connection string. The application uses SQLAlchemy with
`pool_pre_ping=True`; it does not create the external database.

## 3. Deploy the backend to Render

Create a Render Web Service connected to GitHub:

- **Runtime:** Docker
- **Dockerfile path:** `backend/Dockerfile`
- **Docker build context:** repository root
- **Health check path:** `/api/health`

The image starts with:

```text
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Configure these Render environment variables:

```text
APP_NAME=STOCKSENSE AI Backend
APP_VERSION=0.1.0
BACKEND_URL=https://YOUR-RENDER-SERVICE.onrender.com
FRONTEND_URL=https://YOUR-VERCEL-APP.vercel.app
CORS_ORIGINS=https://YOUR-VERCEL-APP.vercel.app
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE
JWT_SECRET_KEY=<generate-a-long-random-secret-in-render>
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Replace the URL placeholders with provider-assigned values; do not invent or
commit them. Set `CORS_ORIGINS` to a comma-separated list of exact production
frontend origins. Do not use `*` with credentials.

## 4. Run Alembic migrations

Run migrations after PostgreSQL is provisioned and before persistence
endpoints are used. This is manual and is not run automatically by Docker.

From a configured checkout:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
$env:PYTHONPATH = (Resolve-Path '..').Path
alembic upgrade head
alembic current
```

For a one-off Render shell, run `alembic upgrade head` from the backend
working directory with `DATABASE_URL` available. Do not replace migrations
with `Base.metadata.create_all()` on the hosted database.

## 5. Deploy the frontend to Vercel

Create a Vercel project connected to GitHub:

- **Root directory:** `frontend`
- **Framework preset:** Vite
- **Build command:** `npm run build`
- **Output directory:** `dist`

Set this Vercel environment variable for Preview and Production:

```text
VITE_API_BASE_URL=https://YOUR-RENDER-SERVICE.onrender.com/api
```

The frontend contains no database credentials or JWT signing secrets.
`frontend/vercel.json` rewrites client-side routes to `index.html`, allowing
refreshes of `/dashboard`, `/stocks`, `/watchlist`, and `/predictions`.

## 6. Production verification

1. Open `https://YOUR-RENDER-SERVICE.onrender.com/api/health`.
2. Open the Vercel application.
3. Register a test account and log in.
4. Verify `/api/auth/me` succeeds.
5. Search a supported ticker in Stock Explorer.
6. Confirm historical data is backend-provided and unavailable values remain
   empty when the provider fails.
7. Request a forecast and verify its response fields.
8. Add and remove a watchlist entry.
9. Verify prediction history and ownership behavior.
10. Refresh deep routes to verify Vercel rewrites.
11. Inspect Render logs for startup, migration, database, or provider errors.

## 7. Security checklist

- Generate `JWT_SECRET_KEY` only in the provider secret manager.
- Never expose `DATABASE_URL` or JWT secrets as `VITE_*` variables.
- Keep `FRONTEND_URL` exact and restrictive; never enable wildcard CORS.
- Use HTTPS provider URLs in production.
- Keep JWT expiration appropriate for the product risk profile.
- Confirm password hashes are never returned by API responses.
- Confirm watchlist and prediction history remain user-scoped.
- Rotate database and JWT secrets through provider settings if exposed.
- Do not enable debug mode or commit `.env` files.

## 8. Validation commands

```powershell
cd frontend
npm run build
npm run lint
```

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

The last QA results and limitations are recorded in
[TESTING_REPORT.md](./TESTING_REPORT.md).

## Manual configuration still required

- GitHub repository and provider project creation
- Hosted PostgreSQL provisioning
- Render environment variables and service URL
- Vercel environment variable and project URL
- Running `alembic upgrade head` against hosted PostgreSQL
- Final HTTPS/CORS verification after provider URLs are assigned

## 9. Deploy the prediction worker separately

The API and prediction outcome worker are separate processes. Render's Docker
worker configuration should use the repository root as the build context and:

```text
Dockerfile path: backend/worker.Dockerfile
Docker build context: repository root
```

Configure the worker with the same hosted PostgreSQL `DATABASE_URL` used by
the web service. Do not configure a public port or health check for the worker.

The worker starts with:

```text
python run_prediction_worker.py
```

It checks pending predictions every 30 minutes. The web service and worker
must run migrations against the same database before processing records.
