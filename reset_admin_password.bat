@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found in PATH.
  echo Please run start_recruitiq.bat first so the environment is installed.
  pause
  exit /b 1
)
echo.
echo ==========================================
echo      RecruitIQ - Reset Administrator
echo ==========================================
echo.
python reset_admin.py
if errorlevel 1 (
  echo.
  echo Reset failed. See the error above.
  pause
  exit /b 1
)
pause
