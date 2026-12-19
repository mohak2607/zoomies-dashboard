# CSV data dictionary

Input: `backend/data/zoomies_order_master_30days.csv`, 4,249 rows, 13 columns. Date strings are `MM/DD/YYYY HH:MM`, interpreted in `Asia/Kolkata`.

| Source column | Meaning | Imported field |
| --- | --- | --- |
| `order_id` | Stable source order identifier | `orders.order_id` (unique) |
| `restaurant_name` | Restaurant display name | `restaurants.restaurant_name` |
| `order_created_timestamp_ist` | Order creation time IST | `orders.created_at` |
| `original_eta_ist` | Initial ETA | `orders.original_eta` |
| `latest_approved_eta_ist` | Latest approved ETA value supplied | `orders.latest_approved_eta` |
| `current_order_status` | Current status in source file | `orders.current_status` |
| `restaurant_acceptance_timestamp_ist` | Acceptance milestone, nullable | `orders.accepted_at` |
| `food_preparation_start_timestamp_ist` | Prep start milestone, nullable | `orders.preparation_started_at` |
| `ready_for_pickup_timestamp_ist` | Ready milestone, nullable | `orders.ready_at` |
| `delivery_partner_pickup_timestamp_ist` | Pickup milestone, nullable | `orders.picked_up_at` |
| `actual_delivery_timestamp_ist` | Actual delivery time, nullable | `orders.delivered_at` |
| `cancellation_timestamp_ist` | Cancellation time, nullable | `orders.cancelled_at` |
| `assigned_delivery_partner` | Partner code, nullable | `delivery_partners.partner_code` |

The file does not provide source status-event history, ETA changes, approval timestamps or source-update availability. Do not infer these from the current row.

Validation of this supplied file found 53 rows where lifecycle timestamps are out of order; the examples are cancelled orders with pickup timestamps later than cancellation. They are reported as rejected on import rather than rewritten. The remaining rows are eligible for import.
