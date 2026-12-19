# API reference

Interactive schema: `/docs`; OpenAPI JSON: `/openapi.json`.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/v1/health` | API and database health |
| GET | `/api/v1/dashboard/summary` | Counts, statuses, delivery average; optional `reference_time` ISO timestamp |
| GET | `/api/v1/dashboard/order-trends?interval=day` | Daily/hourly order arrival trends |
| GET | `/api/v1/dashboard/delivery-performance` | Delivered on-time/late, active, cancelled counts |
| GET | `/api/v1/orders?page=1&page_size=50&search=&status=&restaurant=&partner=&created_from=&created_to=&sort_by=&sort_dir=` | Search/filter/sort/paginate historical records |
| GET | `/api/v1/orders/active` | Active orders |
| GET | `/api/v1/orders/late?reference_time=` | Late orders under historical/reference-time rules |
| GET | `/api/v1/orders/{order_id}` | Order details |
| GET | `/api/v1/orders/{order_id}/timeline` | Source-available milestone timestamps |
| GET | `/api/v1/restaurants` | Restaurant order counts |
| GET | `/api/v1/delivery-partners` | Partner order counts |
| GET | `/api/v1/analytics/peak-hours?interval=15` | Arrival bins and initial peak-window counts |
| GET | `/api/v1/analytics/restaurant-performance` | Orders by restaurant |
| POST | `/api/v1/import/orders` | Import packaged CSV |
| GET | `/api/v1/import/history` | Import summaries |
| POST | `/api/v1/orders/{order_id}/eta?revised_eta=...&approved=true` | Record ETA revision; only approved revision replaces current ETA |
| GET | `/api/v1/settings` | Demo configuration |
| GET | `/api/v1/performance/metrics` | In-memory timing summaries |
| POST | `/api/v1/instrumentation/client-metric` | Receive browser timing metrics |
| POST | `/api/v1/demo/orders/{order_id}/synthetic-events` | Append a clearly labelled synthetic test event without changing the imported order row |

Successful order list responses contain `items`, `total`, `page`, `page_size`. Order-list search, status, restaurant, partner, creation-date range and sort/pagination are applied at the database query. Late determination is backend-side: delivered orders compare actual delivery time to latest ETA; active orders compare the supplied/configured reference time (or a clearly labelled approximate reference derived from the dataset's latest creation timestamp); cancelled orders are excluded.
