@echo off
rem Sets up SmartHealth AI the first time, then starts it.
cd /d "%~dp0"

if not exist backend\.venv (
  echo Setting up Python, this takes a few minutes the first time...
  py -3.11 -m venv backend\.venv 2>nul || python -m venv backend\.venv || goto :fail
  backend\.venv\Scripts\python -m pip install -q -r backend\requirements.txt || goto :fail
)
if not exist frontend\dist\index.html (
  echo Building the website...
  pushd frontend
  call npm install || goto :fail
  call npm run build || goto :fail
  popd
)
start "" /min cmd /c "timeout /t 6 >nul & start http://localhost:5000"
backend\.venv\Scripts\python backend\run.py
pause
exit /b

:fail
echo.
echo Setup stopped. Check that Python 3.10 or newer and Node.js are installed, then try again.
pause
exit /b 1
