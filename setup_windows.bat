@echo off
setlocal
cd /d "%~dp0"
echo.
echo ======================================================
echo  DEGREEFORGE AI - FIRST-TIME SETUP (WINDOWS)
echo ======================================================
echo.
where py >nul 2>nul
if %errorlevel%==0 (
  set "PY_CMD=py -3"
) else (
  where python >nul 2>nul
  if errorlevel 1 (
    echo ERROR: Python was not found. Install Python 3.11 or 3.12 and re-run.
    pause
    exit /b 1
  )
  set "PY_CMD=python"
)
where npm >nul 2>nul
if errorlevel 1 (
  echo ERROR: npm was not found. Install Node.js 22.12+ or 24 LTS first.
  pause
  exit /b 1
)
if not exist ".env" (
  copy ".env.example" ".env" >nul
  echo [OK] Created private .env from .env.example
) else (
  echo [OK] Existing .env kept unchanged
)
if not exist "backend\.venv\Scripts\python.exe" (
  echo [1/3] Creating Python virtual environment...
  %PY_CMD% -m venv "backend\.venv"
  if errorlevel 1 goto :failure
) else (
  echo [1/3] Existing Python virtual environment found.
)
echo [2/3] Installing backend requirements...
"backend\.venv\Scripts\python.exe" -m pip install -r "backend\requirements.txt"
if errorlevel 1 goto :failure
echo [3/3] Installing frontend dependencies...
pushd frontend
call npm install
set "NPM_EXIT=%errorlevel%"
popd
if not "%NPM_EXIT%"=="0" goto :failure
echo.
echo [SUCCESS] All setup steps completed.
echo Next: add GROQ_API_KEY to .env, then double-click run_windows.bat
pause
exit /b 0
:failure
echo.
echo SETUP FAILED. Read the error shown above and README.md.
pause
exit /b 1
