import logging
import time
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from .config import database_url

log = logging.getLogger("zoomies.db")
engine = create_engine(database_url(), pool_pre_ping=True, pool_recycle=1800)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


@event.listens_for(engine, "before_cursor_execute")
def _start_query(conn, cursor, statement, parameters, context, executemany):
    context._query_start = time.perf_counter()


@event.listens_for(engine, "after_cursor_execute")
def _finish_query(conn, cursor, statement, parameters, context, executemany):
    log.info("db_query_ms=%.2f", (time.perf_counter() - context._query_start) * 1000)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
