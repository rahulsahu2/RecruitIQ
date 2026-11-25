@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo ============================================================
echo                    RecruitIQ v11.3
echo ============================================================
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python was not found in PATH.
    echo Install Python 3.11+ and enable "Add Python to PATH".
    echo.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating Python virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo ERROR: Could not create the virtual environment.
        pause
        exit /b 1
    )
)

if not exist ".env" (
    echo Creating .env from .env.example...
    copy /y ".env.example" ".env" >nul
)

set "PORT=8766"
for /f "tokens=1,* delims==" %%A in ('findstr /b "PORT=" .env 2^>nul') do set "PORT=%%B"
if not defined PORT set "PORT=8766"

if not exist ".venv\Scripts\uvicorn.exe" (
    echo Installing required Python packages. This can take a few minutes...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo.
        echo ERROR: Package installation failed.
        echo Check your internet connection and the Python installation.
        pause
        exit /b 1
    )
)

if not exist "data\recruitiq.db" (
    echo WARNING: data\recruitiq.db was not found. The application will create it on startup.
)

set "PYTHONPATH=%CD%"
echo Starting RecruitIQ on port %PORT% ...
echo.

start "RecruitIQ Server" /D "%~dp0" cmd /k ".venv\Scripts\python.exe run_server.py"

echo Waiting for RecruitIQ server...
set /a tries=0
:waitloop
set /a tries+=1
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $r=Invoke-WebRequest -UseBasicParsing -TimeoutSec 1 http://127.0.0.1:%PORT%/health; if($r.StatusCode -eq 200){exit 0}else{exit 1} } catch { exit 1 }" >nul 2>&1
if not errorlevel 1 goto ready
if %tries% GEQ 20 goto failed
>nul timeout /t 1 /nobreak
goto waitloop

:ready
echo.
echo RecruitIQ is running successfully.
echo Local: http://localhost:%PORT%/
echo LAN:   http://YOUR-SERVER-IP:%PORT%/
echo Login: admin / admin
echo.
start "RecruitIQ" "http://localhost:%PORT%/"
exit /b 0

:failed
echo.
echo ERROR: RecruitIQ did not start within 20 seconds.
echo Keep the "RecruitIQ Server" window open and read the error shown there.
echo.
pause
exit /b 1
