@echo off
setlocal
cd /d "%~dp0backend"
if not exist .venv\Scripts\python.exe (
  echo Creating backend virtual environment...
  py -3 -m venv .venv || goto error
)
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt || goto error
echo Creating ZoomiesDB if needed. SQL Server must be running and permit Windows Authentication.
sqlcmd -S localhost -E -C -i ..\scripts\create_database.sql || goto error
python -m alembic upgrade head || goto error
python -m app.import_cli || goto error
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
goto :eof
:error
echo Startup failed. See ..\docs\LOCAL_SETUP.md for SQL Server and dependency setup.
pause
