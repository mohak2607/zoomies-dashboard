from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    app_env: str = "demo"
    sql_server: str = "localhost"
    sql_database: str = "ZoomiesDB"
    sql_driver: str = "ODBC Driver 18 for SQL Server"
    sql_trusted_connection: bool = True
    sql_username: str | None = None
    sql_password: str | None = None
    database_url: str | None = None
    cors_origins: str = "http://localhost:5173"
    dashboard_refresh_seconds: int = 15
    late_evaluation_seconds: int = 15
    demo_reference_time: str | None = None
    csv_path: str = "./data/zoomies_order_master_30days.csv"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

def database_url() -> str:
    if settings.database_url:
        return settings.database_url
    query = {"driver": settings.sql_driver, "TrustServerCertificate": "yes", "Encrypt": "yes"}
    if settings.sql_trusted_connection:
        query["trusted_connection"] = "yes"
        return URL.create("mssql+pyodbc", host=settings.sql_server, database=settings.sql_database, query=query).render_as_string(hide_password=False)
    return URL.create("mssql+pyodbc", username=settings.sql_username or "", password=settings.sql_password or "", host=settings.sql_server, database=settings.sql_database, query=query).render_as_string(hide_password=False)
