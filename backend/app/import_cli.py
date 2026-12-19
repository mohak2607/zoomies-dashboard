from pathlib import Path
from .db import SessionLocal
from .importer import import_csv
from .config import settings
if __name__ == "__main__":
    db=SessionLocal()
    try:
        report=import_csv(db,Path(settings.csv_path))
        print("Zoomies CSV import summary")
        for key,value in report.items(): print(f"{key}: {value}")
    finally: db.close()
