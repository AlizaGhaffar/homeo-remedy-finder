@echo off
rem Remedy Finder: one-click start. Runs only on this computer (127.0.0.1).
rem Two small windows open (backend and frontend). Close them to stop the app.
setlocal
cd /d "%~dp0"

if not exist "backend\.venv\Scripts\python.exe" (
  echo Setup is not done yet. Please follow "Setup (first time)" in README.md.
  pause
  exit /b 1
)
if not exist "frontend\node_modules" (
  echo Setup is not done yet. Please follow "Setup (first time)" in README.md.
  pause
  exit /b 1
)

echo Preparing the database...
pushd backend
".venv\Scripts\python.exe" -m alembic upgrade head
if errorlevel 1 (
  popd
  echo Could not prepare the database.
  pause
  exit /b 1
)
popd

if not exist "frontend\.next\BUILD_ID" (
  echo First start: preparing the screens. This takes a minute, only once...
  pushd frontend
  call npm run build
  if errorlevel 1 (
    popd
    echo Could not prepare the screens.
    pause
    exit /b 1
  )
  popd
)

echo Starting Remedy Finder...
start "Remedy Finder - backend (keep open)" /min /d "%~dp0backend" ".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
start "Remedy Finder - frontend (keep open)" /min /d "%~dp0frontend" cmd /c npm start -- --port 3000

rem Wait until the page answers (up to 60 seconds), then open the browser.
powershell -NoProfile -Command "$ok=$false; for($i=0;$i -lt 60 -and -not $ok;$i++){ try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 http://127.0.0.1:3000/ | Out-Null; $ok=$true } catch { Start-Sleep 1 } }; if(-not $ok){ exit 1 }"
if errorlevel 1 (
  echo The app did not start. Look at the two "Remedy Finder" windows for the error.
  pause
  exit /b 1
)
start "" http://127.0.0.1:3000/
endlocal
