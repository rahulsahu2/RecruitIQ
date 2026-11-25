@echo off
setlocal EnableExtensions
cd /d "%~dp0"
echo ============================================================
echo                 RecruitIQ Diagnostics
 echo ============================================================
echo Folder: %CD%
echo.
where python
echo.
if exist .venv\Scripts\python.exe (
  echo Virtual environment: FOUND
  .venv\Scripts\python.exe --version
) else (
  echo Virtual environment: NOT FOUND
)
echo.
if exist .env (
  echo .env: FOUND
  findstr /b "DATABASE_URL HOST PORT ALLOW_DEFAULT_ADMIN_LOGIN" .env
) else (
  echo .env: NOT FOUND
)
echo.
if exist data\recruitiq.db (
  echo Database: FOUND
) else (
  echo Database: NOT FOUND
)
echo.
echo Testing Python import...
if exist .venv\Scripts\python.exe (
  .venv\Scripts\python.exe -c "import app.main; print('IMPORT OK'); print('Database:', app.main.settings.database_url); print('Host:', app.main.settings.host); print('Port:', app.main.settings.port)"
) else (
  python -c "import app.main; print('IMPORT OK')"
)
echo.
echo If you see IMPORT OK, run start_recruitiq.bat.
echo.
pause
