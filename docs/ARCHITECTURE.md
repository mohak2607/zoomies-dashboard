# Architecture

```mermaid
flowchart LR
  Browser[React + TypeScript + Vite\nlocalhost:5173] -->|REST JSON| API[FastAPI\nlocalhost:8000]
  API --> Svc[Order, analytics, late-order, import services]
  Svc --> ORM[SQLAlchemy 2 + pyodbc]
  ORM --> DB[(Local Microsoft SQL Server\nZoomiesDB)]
  CSV[Packaged 30-day CSV] --> Importer[Validated CSV importer]
  Importer --> ORM
  Build[React production build] --> API
```

The initial source adapter is a historical CSV import. A live adapter is intentionally absent until Zoomies provides an approved contract and credentials. Historical active records are evaluated against a configurable demo reference timestamp; delivered records use their actual delivery time. Cancelled and delivered orders are not active late orders.

## Entity relationships

```mermaid
erDiagram
  RESTAURANTS ||--o{ ORDERS : serves
  DELIVERY_PARTNERS ||--o{ ORDERS : assigned
  ORDERS ||--o{ ORDER_STATUS_EVENTS : has_actual_or_synthetic_events
  ORDERS ||--o{ ETA_REVISIONS : records
  RESTAURANTS { int id PK string restaurant_name UK }
  DELIVERY_PARTNERS { int id PK string partner_code UK }
  ORDERS { int id PK string order_id UK int restaurant_id FK int partner_id FK datetime created_at datetime original_eta datetime latest_approved_eta string current_status }
  ORDER_STATUS_EVENTS { int id PK int order_pk FK string previous_status string new_status datetime changed_at string source }
  ETA_REVISIONS { int id PK int order_pk FK datetime previous_eta datetime revised_eta datetime changed_at datetime approved_at string approval_status }
  AUDIT_LOGS { int id PK string action string entity_type string entity_id datetime timestamp }
  IMPORT_RUNS { int id PK datetime imported_at string source_file int total_rows int imported_rows int skipped_rows int rejected_rows }
```

`order_status_events` and `eta_revisions` are ready for future real or explicitly synthetic data; the order master import does not populate them because the CSV has no event/revision audit history.
