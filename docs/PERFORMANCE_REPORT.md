# Performance test report

## Current implementation measurements

The app was launched against the local SQL Server and smoke-checked. These single-request timings are observations only, not percentile or peak-load acceptance results.

| Instrumentation | Collection | Current status |
| --- | --- | --- |
| Dashboard usable time | Browser marks after summary, trends and recent orders load; POSTed to `/api/v1/instrumentation/client-metric` | Implemented; no browser timing sample captured |
| API response time | FastAPI middleware `X-Response-Time-Ms`, server log, `/performance/metrics` | Implemented; 14 smoke samples below |
| Database query execution | SQLAlchemy cursor hooks log `db_query_ms` | Implemented; query logs captured |
| Dashboard refresh interval | Dashboard data update interval, browser refresh button, client metric | Implemented; no browser refresh sample captured |
| Late detection evaluation | Backend late endpoint time in `X-Late-Detection-Evaluation-Ms` and `/performance/metrics` | Implemented; one smoke sample 288 ms; measures computation only |
| Source-update-to-dashboard freshness | Requires source availability timestamp | Not measurable from this CSV |

Across 14 mixed local API smoke requests on the final revision, the observed API response P50 was 52.64 ms, P95 288.11 ms and max 288.11 ms (nearest-rank sample percentiles). The late-order response was 288.11 ms. Earlier endpoint spot checks measured summary at 113 ms, filtered/paginated orders at 43 ms, active orders at 32 ms, daily trends at 39 ms and peak-hour analytics at 50 ms. Database query log samples during those calls were under about 31 ms. These are a small, single-user sample on this local machine; they do not establish the dashboard's P95 or acceptance under concurrent traffic. The late response contained 2,311 rows.

Verification: backend unit tests `3 passed`; Alembic initial migration succeeded; ODBC Driver 18 Windows-auth import succeeded; first CSV import loaded 4,196 and rejected 53 chronology-invalid records; repeat imports skipped all 4,196 existing records; frontend production build succeeded. Swagger and the FastAPI production root returned HTTP 200. The local database contains 4,196 orders, 10 restaurants, 45 partners and four import-run summaries after the final launcher verification.

Metrics are held in memory for the most recent 1,000 values per metric and clear on backend restart. `/api/v1/performance/metrics` summarizes sample count, P50, P95 and max. The browser should visit the dashboard long enough for automatic 15-second refreshes before reviewing intervals.

## Acceptance criteria to validate

- P95 dashboard usable time <= 3 seconds.
- Source update to dashboard visibility <= 30 seconds (requires an actual live source integration).
- Eligible orders marked late within 120 seconds of latest ETA (requires an agreed test clock/source update scenario).

Do not treat historical overdue duration as detection latency. A late evaluation response measures local calculation time, not the real-world delay between source update and visibility.

## Run

Install k6 separately, launch the API, then from the repository root run `k6 run load-tests/dashboard.js`. Configure `VUS`, `DURATION`, and `BASE_URL` environment variables. The script's 10 VUs/2-minute defaults are a local smoke scenario, not a production concurrency assumption. Record the k6 summary and `/api/v1/performance/metrics` output here after a real run.
