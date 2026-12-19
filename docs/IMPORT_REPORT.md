# CSV import report

Input: `backend/data/zoomies_order_master_30days.csv`. The import ran through the SQLAlchemy/pyodbc connection using ODBC Driver 18 and Windows Integrated Authentication against the local `ZoomiesDB` database.

| Run | Total rows | Imported | Skipped as duplicate | Rejected |
| --- | ---: | ---: | ---: | ---: |
| First import | 4,249 | 4,196 | 0 | 53 |
| Repeat import | 4,249 | 0 | 4,196 | 53 |

The 53 rejected records fail the lifecycle chronology check. In these source rows the pickup timestamp occurs after the cancellation timestamp. The importer preserves each source timestamp and reports row numbers; it does not rewrite them to force chronology. All 4,196 eligible unique records are in SQL Server, and the repeated import did not add duplicates.
