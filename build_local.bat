@echo off
setlocal
cd /d "%~dp0frontend"
if not exist node_modules call npm install || goto error
call npm run build || goto error
cd /d "%~dp0backend"
if not exist .venv\Scripts\python.exe py -3 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt || goto error
sqlcmd -S localhost -E -C -i ..\scripts\create_database.sql || goto error
python -m alembic upgrade head || goto error
python -m app.import_cli || goto error
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
goto :eof
:error
echo Build or startup failed.
pause
