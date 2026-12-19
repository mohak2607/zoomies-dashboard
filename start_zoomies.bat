@echo off
setlocal
start "Zoomies Backend - API and Swagger" cmd /k ""%~dp0start_backend.bat""
timeout /t 2 /nobreak >nul
start "Zoomies Frontend - Vite" cmd /k ""%~dp0start_frontend.bat""
echo Frontend: http://localhost:5173
echo Backend:  http://localhost:8000/docs
