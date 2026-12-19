# Zoomies Operations Dashboard — local SQL Server POC

A local Windows proof of concept for exploring order operations. The supplied CSV and local database are private local assets and are intentionally excluded from this public source repository. No Zoomies production API or live data is connected.

## Public preview

GitHub Pages runs the React frontend with clearly labelled **synthetic sample data** from the `gh-pages` branch. GitHub Pages cannot run the FastAPI backend or connect to your private SQL Server. The full SQL Server application remains a local Windows app; see [local setup](docs/LOCAL_SETUP.md).

Public preview: [https://mohak2607.github.io/zoomies-dashboard/](https://mohak2607.github.io/zoomies-dashboard/).

## Quick start

1. Confirm the default local SQL Server service is running, and install Microsoft ODBC Driver 18 for SQL Server.
2. Copy `backend/.env.example` to `backend/.env`, provide your own CSV at `backend/data/zoomies_order_master_30days.csv`, and adjust `SQL_SERVER` or authentication settings if needed.
3. Run `start_zoomies.bat`. The first run installs Python and npm dependencies, creates `ZoomiesDB`, runs migrations and imports the local CSV. Subsequent demo operation uses the local app and SQL Server.
4. Open [http://localhost:5173](http://localhost:5173). API and Swagger are at [http://localhost:8000/docs](http://localhost:8000/docs).

For the one-URL built version, run `build_local.bat`, then open [http://localhost:8000](http://localhost:8000). See [local setup](docs/LOCAL_SETUP.md).

## Included

- FastAPI API, SQLAlchemy 2, pyodbc, Alembic and Microsoft SQL Server.
- React, TypeScript, Vite, Tailwind, TanStack Query and Recharts.
- CSV validation/import, duplicate skipping and per-run summary.
- Dashboard, orders, late deliveries, restaurant/partner and peak-period views.
- SQL database bootstrap, Windows launch scripts, architecture and performance notes.

## Known limits

The source file has current status and milestone timestamps, but no complete event log or ETA revision approvals. Historical active-order late counts therefore require an explicit reference time. Historical delivered lateness uses actual delivery time versus latest approved ETA. The POC does not connect to a live Zoomies source.
