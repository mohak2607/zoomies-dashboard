@echo off
setlocal
cd /d "%~dp0frontend"
if not exist node_modules (
  echo Installing frontend packages (first run requires package access)...
  npm install || goto error
)
npm run dev
goto :eof
:error
echo Frontend startup failed. Confirm Node.js and npm are installed.
pause
