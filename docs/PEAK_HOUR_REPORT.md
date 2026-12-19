# Peak-hour analysis

Source: packaged 30-day historical CSV. Counts use `order_created_timestamp_ist` in IST; initial windows are a hypothesis for review, not a confirmed operational peak definition.

The packaged raw CSV contains 1,205 orders in the afternoon window (12:00–14:30), 1,492 in the evening window (19:00–22:30) and 1,552 outside both. The five busiest 15-minute buckets are 13:30 (161), 20:45 (148), 13:45 (146), 20:00 (145) and 12:45 (136). These counts include all source rows, including the 53 timestamp-invalid rows excluded from the SQL import. API aggregations use imported rows only. No 15-minute arrivals or weekdays are synthesized.

The API also returns daily order counts and weekday/weekend totals for the imported dataset. Re-run after import to review daily variation.

The CSV contains 4,249 orders across the 30-day period from Nov 17 through Dec 16, 2026. Re-run the API report after import to inspect afternoon 12:00–14:30 and evening 19:00–22:30 windows and daily variation. Operations must confirm which windows should anchor future performance tests.
