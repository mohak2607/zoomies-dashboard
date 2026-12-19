import logging, time, math
from collections import defaultdict, deque
from datetime import datetime, timedelta, date
from pathlib import Path
from zoneinfo import ZoneInfo
from fastapi import FastAPI, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, func, and_, or_, text
from sqlalchemy.orm import Session, joinedload
from .config import settings
from .db import Base, engine, get_db
from .models import Order, Restaurant, DeliveryPartner, ImportRun, EtaRevision, AuditLog, StatusEvent
from .importer import import_csv

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("zoomies.api")
IST = ZoneInfo("Asia/Kolkata")
app = FastAPI(title="Zoomies Operations API", version="1.0.0", description="Local SQL Server backed operations dashboard. Historical rows are CSV demo data, not live production data.")
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in settings.cors_origins.split(",")], allow_methods=["*"], allow_headers=["*"])
metrics = defaultdict(lambda: deque(maxlen=1000))

@app.middleware("http")
async def timings(request, call_next):
    started = time.perf_counter()
    response = await call_next(request)
    elapsed=(time.perf_counter()-started)*1000
    response.headers["X-Response-Time-Ms"] = f"{elapsed:.2f}"
    metrics["api_response_ms"].append(elapsed)
    if request.url.path.endswith("/orders/late"):
        response.headers["X-Late-Detection-Evaluation-Ms"] = f"{elapsed:.2f}"
        metrics["late_detection_evaluation_ms"].append(elapsed)
    log.info("api path=%s method=%s status=%s elapsed_ms=%.2f", request.url.path, request.method, response.status_code, (time.perf_counter()-started)*1000)
    return response

def current_reference(reference_time: str | None):
    val = reference_time or settings.demo_reference_time
    if val:
        return datetime.fromisoformat(val.replace("Z", "+00:00"))
    return None

def resolve_reference(db: Session, requested: str | None):
    ref=current_reference(requested)
    if ref is not None: return ref, "configured reference time"
    latest=db.scalar(select(func.max(Order.created_at)))
    return (latest+timedelta(hours=1), "approximate reference derived from latest dataset timestamp") if latest else (None, "no order data")

def date_conditions(date_from: date | None, date_to: date | None):
    conditions=[]
    if date_from: conditions.append(Order.created_at>=datetime.combine(date_from,datetime.min.time(),tzinfo=IST))
    if date_to: conditions.append(Order.created_at<datetime.combine(date_to+timedelta(days=1),datetime.min.time(),tzinfo=IST))
    return conditions

def row_order(o, ref=None):
    late = o.delivered_at > o.latest_approved_eta if o.delivered_at else bool(ref and o.current_status not in ("Delivered", "Cancelled") and ref > o.latest_approved_eta)
    overdue = max(0, int(((o.delivered_at if o.delivered_at and late else ref) - o.latest_approved_eta).total_seconds() // 60)) if late else 0
    return {"order_id": o.order_id, "restaurant": o.restaurant.restaurant_name, "partner": o.partner.partner_code if o.partner else None, "created_at": o.created_at.isoformat(), "original_eta": o.original_eta.isoformat(), "latest_eta": o.latest_approved_eta.isoformat(), "status": o.current_status, "accepted_at": o.accepted_at.isoformat() if o.accepted_at else None, "preparation_started_at": o.preparation_started_at.isoformat() if o.preparation_started_at else None, "ready_at": o.ready_at.isoformat() if o.ready_at else None, "picked_up_at": o.picked_up_at.isoformat() if o.picked_up_at else None, "delivered_at": o.delivered_at.isoformat() if o.delivered_at else None, "cancelled_at": o.cancelled_at.isoformat() if o.cancelled_at else None, "is_late": late, "minutes_overdue": overdue, "source": "historical CSV demo"}

def orders_query(db):
    return list(db.scalars(select(Order).options(joinedload(Order.restaurant), joinedload(Order.partner))).unique())

@app.get("/api/v1/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(select(func.count()).select_from(Order)).scalar()
        return {"status":"ok", "database":"connected", "mode":"demo"}
    except Exception as exc:
        log.exception("database health check failed")
        raise HTTPException(503, detail="Database unavailable; see backend logs")

class ClientMetric(BaseModel):
    name: str
    value: float = Field(ge=0)

@app.post("/api/v1/instrumentation/client-metric")
def client_metric(metric: ClientMetric):
    if metric.name not in {"dashboard_load_ms", "dashboard_refresh_interval_seconds"}:
        raise HTTPException(400, "Unsupported metric name")
    metrics[metric.name].append(metric.value)
    return {"recorded": True}

@app.get("/api/v1/performance/metrics")
def performance_metrics():
    out={}
    for name, values in metrics.items():
        ordered=sorted(values)
        out[name]={"samples":len(ordered),"p50":round(ordered[max(0,math.ceil(len(ordered)*.5)-1)],2),"p95":round(ordered[max(0,math.ceil(len(ordered)*.95)-1)],2),"max":round(max(ordered),2)} if ordered else {"samples":0}
    return {"metrics":out,"retention":"last 1000 in-memory samples per metric","note":"Restart clears this POC report; source update-to-dashboard freshness cannot be measured without a live source timestamp."}

@app.get("/api/v1/dashboard/summary")
def summary(reference_time: str | None = None, date_from:date|None=None, date_to:date|None=None, db: Session = Depends(get_db)):
    ref, ref_label = resolve_reference(db, reference_time)
    conditions=date_conditions(date_from,date_to)
    status_rows=db.execute(select(Order.current_status,func.count(Order.id)).where(*conditions).group_by(Order.current_status)).all()
    statuses={name:count for name,count in status_rows}; total=sum(statuses.values())
    delivered_late=db.scalar(select(func.count(Order.id)).where(*conditions,Order.delivered_at.is_not(None),Order.delivered_at>Order.latest_approved_eta)) or 0
    active_late=db.scalar(select(func.count(Order.id)).where(*conditions,Order.current_status.notin_(("Delivered","Cancelled")),Order.latest_approved_eta<ref)) if ref else 0
    durations=db.execute(select(Order.created_at,Order.delivered_at).where(*conditions,Order.delivered_at.is_not(None))).all()
    avg=sum((end-start).total_seconds()/60 for start,end in durations)/len(durations) if durations else 0
    return {"total_orders":total, "active_orders":sum(n for s,n in statuses.items() if s not in ("Delivered","Cancelled")), "delivered_orders":statuses.get("Delivered",0), "cancelled_orders":statuses.get("Cancelled",0), "late_orders":delivered_late+(active_late or 0), "average_delivery_minutes":round(avg,1), "statuses":statuses, "reference_time":ref.isoformat() if ref else None, "reference_time_label":ref_label, "mode":"Historical CSV demo"}

@app.get("/api/v1/dashboard/order-trends")
def trends(db: Session = Depends(get_db), interval: str = Query("day", pattern="^(hour|day)$"), date_from:date|None=None,date_to:date|None=None):
    dates=db.scalars(select(Order.created_at).where(*date_conditions(date_from,date_to))).all(); buckets={}
    for dt in dates:
        key=dt.replace(minute=0,second=0,microsecond=0) if interval=="hour" else dt.date()
        buckets[key]=buckets.get(key,0)+1
    return [{"label":k.strftime("%Y-%m-%d %H:00") if interval=="hour" else k.strftime("%b %d"),"orders":v} for k,v in sorted(buckets.items())]

@app.get("/api/v1/dashboard/delivery-performance")
def performance(db: Session=Depends(get_db),date_from:date|None=None,date_to:date|None=None):
    rows=db.scalars(select(Order).where(*date_conditions(date_from,date_to))).all(); stats={"On time":0,"Late":0,"Cancelled":0,"Active":0}
    for o in rows:
        if o.current_status=="Cancelled": stats["Cancelled"]+=1
        elif o.delivered_at: stats["Late" if o.delivered_at>o.latest_approved_eta else "On time"]+=1
        else: stats["Active"]+=1
    return [{"status":k,"count":v} for k,v in stats.items()]

@app.get("/api/v1/orders")
def list_orders(search: str|None=None, status: str|None=None, restaurant: str|None=None, partner: str|None=None, created_from:date|None=None, created_to:date|None=None, sort_by:str=Query("created_at",pattern="^(created_at|latest_eta|status|restaurant)$"), sort_dir:str=Query("desc",pattern="^(asc|desc)$"), reference_time: str|None=None, page:int=1, page_size:int=50, db:Session=Depends(get_db)):
    ref,_=resolve_reference(db,reference_time); conditions=[]
    if search: conditions.append(Order.order_id.ilike(f"%{search}%"))
    if status: conditions.append(Order.current_status==status)
    if restaurant: conditions.append(Restaurant.restaurant_name==restaurant)
    if partner: conditions.append(DeliveryPartner.partner_code==partner)
    if created_from: conditions.append(Order.created_at>=datetime.combine(created_from,datetime.min.time(),tzinfo=IST))
    if created_to: conditions.append(Order.created_at<datetime.combine(created_to+timedelta(days=1),datetime.min.time(),tzinfo=IST))
    base=select(Order.id).join(Order.restaurant).outerjoin(Order.partner).where(*conditions)
    total=db.scalar(select(func.count()).select_from(base.subquery())) or 0
    size=min(max(page_size,1),200)
    sort_col={"created_at":Order.created_at,"latest_eta":Order.latest_approved_eta,"status":Order.current_status,"restaurant":Restaurant.restaurant_name}[sort_by]
    stmt=select(Order).options(joinedload(Order.restaurant),joinedload(Order.partner)).join(Order.restaurant).outerjoin(Order.partner).where(*conditions).order_by(sort_col.desc() if sort_dir=="desc" else sort_col.asc()).offset((page-1)*size).limit(size)
    rows=db.scalars(stmt).unique().all()
    return {"items":[row_order(o,ref) for o in rows],"total":total,"page":page,"page_size":size}

@app.get("/api/v1/orders/active")
def active(reference_time:str|None=None, db:Session=Depends(get_db)):
    ref,_=resolve_reference(db,reference_time)
    rows=db.scalars(select(Order).options(joinedload(Order.restaurant),joinedload(Order.partner)).where(Order.current_status.notin_(("Delivered","Cancelled"))).order_by(Order.created_at.desc())).unique().all()
    return [row_order(o,ref) for o in rows]

@app.get("/api/v1/orders/late")
def late(reference_time:str|None=None, db:Session=Depends(get_db)):
    ref,_=resolve_reference(db,reference_time)
    delivered=and_(Order.delivered_at.is_not(None),Order.delivered_at>Order.latest_approved_eta)
    active=and_(Order.delivered_at.is_(None),Order.current_status.notin_(("Delivered","Cancelled")),Order.latest_approved_eta<ref) if ref else False
    rows=db.scalars(select(Order).options(joinedload(Order.restaurant),joinedload(Order.partner)).where(or_(delivered,active)).order_by(Order.latest_approved_eta)).unique().all()
    return [row_order(o,ref) for o in rows]

@app.get("/api/v1/orders/{order_id}")
def order_detail(order_id:str, reference_time:str|None=None, db:Session=Depends(get_db)):
    o=db.scalar(select(Order).options(joinedload(Order.restaurant),joinedload(Order.partner)).where(Order.order_id==order_id))
    if not o: raise HTTPException(404,"Order not found")
    ref,_=resolve_reference(db,reference_time)
    return row_order(o,ref)

@app.get("/api/v1/orders/{order_id}/timeline")
def timeline(order_id:str, db:Session=Depends(get_db)):
    o=db.scalar(select(Order).where(Order.order_id==order_id))
    if not o: raise HTTPException(404,"Order not found")
    names=[("Order placed",o.created_at),("Restaurant accepted",o.accepted_at),("Preparation started",o.preparation_started_at),("Ready for pickup",o.ready_at),("Picked up",o.picked_up_at),("Delivered",o.delivered_at),("Cancelled",o.cancelled_at)]
    result=[{"event":n,"timestamp":v.isoformat() if v else None,"available":v is not None,"source":"CSV milestone" if v else None} for n,v in names]
    result += [{"event":e.new_status,"timestamp":e.changed_at.isoformat(),"available":True,"source":e.source} for e in db.scalars(select(StatusEvent).where(StatusEvent.order_pk==o.id).order_by(StatusEvent.changed_at)).all()]
    return result

class SyntheticEventIn(BaseModel):
    new_status: str = Field(min_length=1, max_length=40)
    changed_at: str | None = None

@app.post("/api/v1/demo/orders/{order_id}/synthetic-events")
def synthetic_event(order_id: str, body: SyntheticEventIn, db: Session=Depends(get_db)):
    o=db.scalar(select(Order).where(Order.order_id==order_id))
    if not o: raise HTTPException(404,"Order not found")
    changed=datetime.fromisoformat(body.changed_at.replace("Z","+00:00")) if body.changed_at else datetime.now(IST)
    event=StatusEvent(order_pk=o.id,previous_status=o.current_status,new_status=body.new_status,changed_at=changed,updated_by="demo operator",source="synthetic_demo_test")
    db.add(event)
    db.add(AuditLog(action="synthetic_status_event",entity_type="order",entity_id=order_id,timestamp=datetime.now(IST),details=f"Synthetic test event: {body.new_status} at {changed.isoformat()}"))
    db.commit()
    return {"order_id":order_id,"status":body.new_status,"changed_at":changed.isoformat(),"source":"synthetic_demo_test","label":"Synthetic demo test event; original CSV order row is unchanged"}

@app.get("/api/v1/restaurants")
def restaurants(db:Session=Depends(get_db),date_from:date|None=None,date_to:date|None=None):
    conds=date_conditions(date_from,date_to)
    return [{"name":r.restaurant_name,"orders":db.scalar(select(func.count(Order.id)).where(Order.restaurant_id==r.id,*conds))} for r in db.scalars(select(Restaurant).order_by(Restaurant.restaurant_name)).all()]

@app.get("/api/v1/delivery-partners")
def partners(db:Session=Depends(get_db),date_from:date|None=None,date_to:date|None=None):
    conds=date_conditions(date_from,date_to)
    return [{"code":p.partner_code,"orders":db.scalar(select(func.count(Order.id)).where(Order.partner_id==p.id,*conds))} for p in db.scalars(select(DeliveryPartner).order_by(DeliveryPartner.partner_code)).all()]

@app.get("/api/v1/analytics/peak-hours")
def peak_hours(interval:int=Query(15,ge=15,le=60),db:Session=Depends(get_db),date_from:date|None=None,date_to:date|None=None):
    rows=db.scalars(select(Order.created_at).where(*date_conditions(date_from,date_to))).all(); counts={}; days={}; windows={"afternoon":0,"evening":0}
    for dt in rows:
        minute=(dt.minute//interval)*interval; key=f"{dt.hour:02d}:{minute:02d}"; counts[key]=counts.get(key,0)+1
        day=dt.strftime("%Y-%m-%d"); days[day]=days.get(day,0)+1
        if dt.hour>=12 and (dt.hour<14 or dt.hour==14 and dt.minute<30): windows["afternoon"]+=1
        elif dt.hour>=19 and (dt.hour<22 or dt.hour==22 and dt.minute<30): windows["evening"]+=1
    return {"interval_minutes":interval,"buckets":[{"time":k,"orders":v} for k,v in sorted(counts.items())],"daily_orders":[{"date":k,"orders":v} for k,v in sorted(days.items())],"weekday_vs_weekend":{"weekday":sum(1 for x in rows if x.weekday()<5),"weekend":sum(1 for x in rows if x.weekday()>=5)},"afternoon_orders":windows["afternoon"],"evening_orders":windows["evening"],"outside_initial_windows":len(rows)-sum(windows.values()),"source":"Historical CSV demo"}

@app.get("/api/v1/analytics/restaurant-performance")
def restaurant_performance(db:Session=Depends(get_db),date_from:date|None=None,date_to:date|None=None):
    conds=date_conditions(date_from,date_to)
    return [{"restaurant":r.restaurant_name,"orders":db.scalar(select(func.count(Order.id)).where(Order.restaurant_id==r.id,*conds))} for r in db.scalars(select(Restaurant).order_by(Restaurant.restaurant_name)).all()]

@app.post("/api/v1/import/orders")
def import_orders(db:Session=Depends(get_db)):
    path=Path(settings.csv_path)
    if not path.exists(): raise HTTPException(404,f"CSV not found: {path}")
    try: return import_csv(db,path)
    except Exception as e: db.rollback(); raise HTTPException(400,str(e))

@app.get("/api/v1/import/history")
def import_history(db:Session=Depends(get_db)):
    return [{"imported_at":x.imported_at.isoformat(),"file":x.source_file,"total":x.total_rows,"imported":x.imported_rows,"skipped":x.skipped_rows,"rejected":x.rejected_rows,"report":x.report} for x in db.scalars(select(ImportRun).order_by(ImportRun.imported_at.desc())).all()]

@app.post("/api/v1/orders/{order_id}/eta")
def revise_eta(order_id:str, revised_eta:str, approved:bool=False, approver:str="demo operator", reason:str="", db:Session=Depends(get_db)):
    o=db.scalar(select(Order).where(Order.order_id==order_id))
    if not o: raise HTTPException(404,"Order not found")
    new_eta=datetime.fromisoformat(revised_eta.replace("Z","+00:00"))
    now=datetime.now(IST)
    rev=EtaRevision(order_pk=o.id,previous_eta=o.latest_approved_eta,revised_eta=new_eta,changed_at=now,approved_at=now if approved else None,approved_by=approver if approved else None,approval_status="approved" if approved else "pending",reason=reason)
    db.add(rev)
    if approved: o.latest_approved_eta=new_eta
    db.add(AuditLog(action="eta_revision",entity_type="order",entity_id=order_id,timestamp=now,details=f"approval_status={'approved' if approved else 'pending'}; revised_eta={new_eta.isoformat()}"))
    db.commit()
    return {"order_id":order_id,"approval_status":rev.approval_status,"latest_approved_eta":o.latest_approved_eta.isoformat()}

@app.get("/api/v1/settings")
def settings_view():
    return {"mode":"Historical CSV demo","refresh_seconds":settings.dashboard_refresh_seconds,"late_evaluation_seconds":settings.late_evaluation_seconds,"configured_reference_time":settings.demo_reference_time}

FRONTEND=Path(__file__).resolve().parents[2]/"frontend"/"dist"
if FRONTEND.exists():
    app.mount("/assets",StaticFiles(directory=FRONTEND/"assets"),name="assets")
    @app.get("/{path:path}")
    def spa(path:str):
        if path.startswith("api/"): raise HTTPException(404,"API route not found")
        return FileResponse(FRONTEND/"index.html")
