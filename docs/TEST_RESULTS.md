# Test results

Run locally against the supplied dataset and SQL Server instance on Dec 18, 2026.

| Check | Result |
| --- | --- |
| Dataset shape | 4,249 rows, 13 columns, 4,249 unique IDs, 10 restaurants, 45 partners |
| Lifecycle chronology validation | 53 rows rejected for chronology conflicts (pickup after cancellation) |
| SQL Server | `ZoomiesDB` created and online; local Windows auth connected through ODBC Driver 18; SQL `datetimeoffset` values retain IST's +05:30 offset |
| Migration | Alembic initial schema applied successfully |
| First import | 4,196 imported, 0 skipped, 53 rejected |
| Repeat import | 0 imported, 4,196 skipped, 53 rejected; no duplicate order inserts |
| Backend unit tests | `3 passed` |
| Frontend build | `npm run build` succeeded; Vite production chunks generated |
| API smoke | Health, summary, filters/date sorting, active/late, trends, peak analytics, metrics, Swagger returned successfully; 14-request mixed API sample P95 288.11 ms |
| Date range analytics | For Nov 17, 2026, summary, peaks, restaurant and partner counts reconciled at 126 orders |
| Development proxy | Vite `/api/v1/health` reached FastAPI and returned connected SQL status |
| Production route | FastAPI `/` returned built UI; `/docs` returned HTTP 200 |
| k6 load test | Not run; k6 not installed and agreed production concurrency is pending |

API timings are a single-machine smoke observation, not P95 acceptance evidence. See [performance report](PERFORMANCE_REPORT.md). The 3-second, 30-second, and 120-second targets have not been declared passed.
