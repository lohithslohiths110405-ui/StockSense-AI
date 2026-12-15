# STOCKSENSE AI Backend

## Start the API

From the repository root:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
$env:PYTHONPATH = (Resolve-Path '..').Path
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`.

## Authentication

Register with `POST /api/auth/register`:

```json
{
  "full_name": "Example User",
  "email": "user@example.com",
  "password": "SecurePass1"
}
```

Log in with `POST /api/auth/login` to receive a bearer token. Click
**Authorize** in Swagger and enter `Bearer <access_token>` before calling
`GET /api/auth/me`. Passwords are stored only as Argon2 hashes, and the JWT
secret must be supplied through `JWT_SECRET_KEY`.

## Swagger forecast test

1. Open `http://127.0.0.1:8000/docs`.
2. Expand `POST /api/predictions/forecast`.
3. Select **Try it out**.
4. Submit a request such as:

```json
{
  "ticker": "AAPL",
  "market": "US",
  "historical_period": "2y"
}
```

Indian examples use `.NS` or `.BO`, for example `RELIANCE.NS` with
`"market": "INDIA"`. The endpoint downloads real historical data, builds the
existing feature pipeline, and loads the saved XGBoost model. It does not train
inside a request and returns an explicit error when model artifacts or usable
market data are unavailable.

## Local PostgreSQL setup

Install PostgreSQL locally, then create the application database with `psql`:

```sql
CREATE USER stocksense_user WITH PASSWORD 'replace_with_a_local_password';
CREATE DATABASE stocksense OWNER stocksense_user;
```

Copy `backend/.env.example` to `backend/.env` and set `DATABASE_URL` to the
local connection string. For example:

```text
DATABASE_URL=postgresql+psycopg://stocksense_user:replace_with_a_local_password@localhost:5432/stocksense
```

Apply the initial schema from the `backend` directory:

```powershell
alembic upgrade head
```

The latest migration adds an optional unique mobile number and the password
reset token table. Configure SMTP in `backend/.env` to send reset links; if
delivery fails, the backend logs the error while returning the same generic
request response used for unknown email addresses.

To only verify connectivity:

```powershell
python -m app.database.init_db
```

Use `python -m app.database.init_db --create-tables` only for local
development when creating tables directly is preferred. Never commit
`backend/.env` or database credentials.

## Watchlists and prediction history

These authenticated endpoints use the bearer token from login:

- `POST /api/watchlists/`
- `GET /api/watchlists/`
- `DELETE /api/watchlists/{watchlist_id}`
- `GET /api/predictions/history?limit=20&offset=0`
- `GET /api/predictions/history/{prediction_id}`

Successful authenticated forecast requests are saved as prediction history.
The forecast record stores the forecast creation date in `prediction_date`;
`target_date` and `actual_closing_price` remain empty until the next trading
session is actually observed and verified.
