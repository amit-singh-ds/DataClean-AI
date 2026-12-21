@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto packages
py -3 -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if errorlevel 1 goto fallback
py -3 -m venv .venv
if errorlevel 1 goto fail
goto packages
:fallback
python -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if errorlevel 1 goto missing
python -m venv .venv
if errorlevel 1 goto fail
:packages
if exist ".venv\ready" goto launch
echo First setup - internet required...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
echo ready > ".venv\ready"
:launch
".venv\Scripts\python.exe" app.py
if errorlevel 1 goto fail
exit /b 0
:missing
echo Install Python 3.12 from python.org and enable Add Python to PATH.
pause
exit /b 1
:fail
echo Setup or launch failed. Check the error above and see START-HERE.md.
pause
exit /b 1
