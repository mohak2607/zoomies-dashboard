# Local Windows setup

## Inspected local SQL Server configuration

The original local proof-of-concept environment used the SQL Server default instance. The application defaults to ODBC Driver 18 and database `ZoomiesDB`; use the settings below and adjust them to match your own machine.

Expected connection settings in `backend/.env`:

```dotenv
SQL_SERVER=localhost
SQL_DATABASE=ZoomiesDB
SQL_DRIVER=ODBC Driver 18 for SQL Server
SQL_TRUSTED_CONNECTION=true
SQL_USERNAME=
SQL_PASSWORD=
```

This uses Windows Integrated Authentication. `TrustServerCertificate=yes` and `Encrypt=yes` are set for local SQL Server TLS in the application connection URL. If using SQL authentication, set `SQL_TRUSTED_CONNECTION=false`, `SQL_USERNAME`, and `SQL_PASSWORD`; credentials remain in `.env`, which is gitignored. An optional `DATABASE_URL` overrides the constructed connection URL.

The local Windows login authenticated to the SQL Server default instance. `ZoomiesDB` was created and verified online. A SQLAlchemy/pyodbc connection using the configured ODBC Driver 18, encryption and Windows Integrated Authentication then applied the migration and imported the CSV.

## Requirements

- Windows 10/11, PowerShell/cmd, SQL Server local default instance.
- Microsoft ODBC Driver 18 for SQL Server (already detected in this environment).
- Python 3.11+ and Python launcher `py`; Node.js 16+ and npm (Vite 4). The current local Node 16 build succeeds; Node 18+ avoids dependency engine warnings.
- Internet/package cache only for first dependency installation. Normal app use is local and has no cloud or domain dependency.

## Run the dev app

1. Copy `backend/.env.example` to `backend/.env`; set the local SQL configuration if the default instance differs.
2. Place your authorized CSV at `backend/data/zoomies_order_master_30days.csv` (the dataset is intentionally not published in the public repo).
3. Run `start_zoomies.bat`; it opens separate backend and frontend terminals. The backend creates the DB if missing, applies Alembic migrations, imports the local CSV (repeat runs skip existing order IDs), then serves FastAPI. Vite serves the UI.
4. Open `http://localhost:5173`, API `http://localhost:8000`, Swagger `http://localhost:8000/docs`.

To manually import/report: from `backend`, activate `.venv` and run `python -m app.import_cli`. The CLI prints total/imported/skipped/rejected counts. API `POST /api/v1/import/orders` and `GET /api/v1/import/history` provide the same capability.

## Single URL build

Run `build_local.bat`. This installs frontend dependencies if absent, runs `npm run build`, applies migrations, and launches FastAPI. FastAPI serves the Vite `frontend/dist` build on `http://localhost:8000`; `/api/v1/*` and `/docs` remain API routes, other paths use the SPA entry point.

## Environment variables

| Variable | Purpose |
| --- | --- |
| `SQL_SERVER`, `SQL_DATABASE`, `SQL_DRIVER` | Local SQL Server connection target |
| `SQL_TRUSTED_CONNECTION` | Windows integrated auth (`true`) or SQL auth (`false`) |
| `SQL_USERNAME`, `SQL_PASSWORD` | Optional SQL auth credentials; never commit these |
| `DATABASE_URL` | Optional full SQLAlchemy URL override |
| `CORS_ORIGINS` | Frontend origin(s), comma separated |
| `DASHBOARD_REFRESH_SECONDS` | Demo dashboard refresh interval (default 15) |
| `LATE_EVALUATION_SECONDS` | Late evaluation cadence setting (default 15) |
| `DEMO_REFERENCE_TIME` | Optional ISO-8601 IST reference time for active historical orders |
| `CSV_PATH` | CSV path, default packaged dataset |

## Data import and validation

The importer checks exact source headers, required IDs/names/status/ETAs, timestamp format, timestamp ordering and ETA not preceding order creation. It handles timestamps as `Asia/Kolkata` and stores timezone-aware values. Unique IDs are enforced in SQL Server and pre-existing orders are skipped. Per-record failures are reported, not silently treated as successful. Historical lifecycle events and ETA approvals are not fabricated. In this supplied file, 53 rows have a pickup time after cancellation, so they are rejected by the chronology rule.
