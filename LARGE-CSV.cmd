@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" large_csv.py --interactive
    goto finish
)
py -3 -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 (
    py -3 large_csv.py --interactive
    goto finish
)
python -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 (
    python large_csv.py --interactive
    goto finish
)
echo Install Python 3.10 or newer and try again.
:finish
pause
