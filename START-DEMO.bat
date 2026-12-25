@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>nul
  if errorlevel 1 (
    echo Install Python 3.11 or newer with the Python launcher first.
    pause
    exit /b 1
  )
  py -3 -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m streamlit --version >nul 2>nul
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto failed
)
set "OPENCARBON_DEMO=true"
echo OpenCarbon demo: http://127.0.0.1:8502
".venv\Scripts\python.exe" -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8502
goto end
:failed
echo Setup failed. Check Python and your internet connection.
:end
pause
