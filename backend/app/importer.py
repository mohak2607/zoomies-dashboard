from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session
from .models import DeliveryPartner, ImportRun, Order, Restaurant

IST = ZoneInfo("Asia/Kolkata")
FIELDS = ["order_id", "restaurant_name", "order_created_timestamp_ist", "original_eta_ist", "latest_approved_eta_ist", "current_order_status", "restaurant_acceptance_timestamp_ist", "food_preparation_start_timestamp_ist", "ready_for_pickup_timestamp_ist", "delivery_partner_pickup_timestamp_ist", "actual_delivery_timestamp_ist", "cancellation_timestamp_ist", "assigned_delivery_partner"]


def timestamp(value: str | None):
    return datetime.strptime(value, "%m/%d/%Y %H:%M").replace(tzinfo=IST) if value else None


def import_csv(db: Session, path: str | Path):
    path = Path(path)
    imported = skipped = rejected = 0
    reasons = []
    seen = set()
    restaurants = {x.restaurant_name: x for x in db.scalars(select(Restaurant)).all()}
    partners = {x.partner_code: x for x in db.scalars(select(DeliveryPartner)).all()}
    existing = set(db.scalars(select(Order.order_id)).all())
    frame = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    if list(frame.columns) != FIELDS:
        raise ValueError("CSV headers do not match the expected 13-column schema")
    rows = frame.to_dict(orient="records")
    for line, row in enumerate(rows, start=2):
        savepoint = db.begin_nested()
        try:
            oid = (row.get("order_id") or "").strip()
            if not oid or oid in seen:
                raise ValueError("missing or duplicate order_id within file")
            seen.add(oid)
            if oid in existing:
                skipped += 1
                savepoint.commit()
                continue
            created = timestamp(row["order_created_timestamp_ist"])
            original = timestamp(row["original_eta_ist"])
            latest = timestamp(row["latest_approved_eta_ist"])
            if not row["restaurant_name"] or not row["current_order_status"] or not created or not original or not latest:
                raise ValueError("required field missing")
            if original < created or latest < created:
                raise ValueError("ETA timestamps cannot precede order creation")
            marks = [timestamp(row.get(k)) for k in ("restaurant_acceptance_timestamp_ist", "food_preparation_start_timestamp_ist", "ready_for_pickup_timestamp_ist", "delivery_partner_pickup_timestamp_ist", "actual_delivery_timestamp_ist", "cancellation_timestamp_ist")]
            sequence = [created, *[x for x in marks if x is not None]]
            if any(a > b for a, b in zip(sequence, sequence[1:])):
                raise ValueError("lifecycle timestamps are not chronological")
            restaurant_name = row["restaurant_name"].strip()
            restaurant = restaurants.get(restaurant_name)
            if not restaurant:
                restaurant = Restaurant(restaurant_name=restaurant_name)
                db.add(restaurant)
                db.flush()
                restaurants[restaurant_name] = restaurant
            code = (row.get("assigned_delivery_partner") or "").strip()
            partner = partners.get(code) if code else None
            if code and not partner:
                partner = DeliveryPartner(partner_code=code)
                db.add(partner)
                db.flush()
                partners[code] = partner
            db.add(Order(order_id=oid, restaurant_id=restaurant.id, partner_id=partner.id if partner else None, created_at=created, original_eta=original, latest_approved_eta=latest, current_status=row["current_order_status"].strip(), accepted_at=marks[0], preparation_started_at=marks[1], ready_at=marks[2], picked_up_at=marks[3], delivered_at=marks[4], cancelled_at=marks[5]))
            db.flush()
            savepoint.commit()
            imported += 1
            existing.add(oid)
        except Exception as exc:
            savepoint.rollback()
            rejected += 1
            reasons.append(f"row {line}: {exc}")
    run = ImportRun(imported_at=datetime.now(IST), source_file=path.name, total_rows=len(rows), imported_rows=imported, skipped_rows=skipped, rejected_rows=rejected, report="\n".join(reasons[:100]))
    db.add(run)
    db.commit()
    return {"total": len(rows), "imported": imported, "skipped": skipped, "rejected": rejected, "errors": reasons[:100]}
