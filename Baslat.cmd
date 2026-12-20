@echo off
cd /d "%~dp0"
if not exist dist\index.html (
  call npm ci || exit /b 1
  call npm run build || exit /b 1
)
echo AncalimonAgentPanel - http://127.0.0.1:8741
if exist "%LocalAppData%\Programs\Python\Python312\python.exe" (
  "%LocalAppData%\Programs\Python\Python312\python.exe" server.py
) else (
  python server.py
)
pause
