@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto setup
if not exist ".venv\ready" goto setup
echo Running synthetic 20,000-row performance check. No personal data needed.
".venv\Scripts\python.exe" benchmark.py --exports
if errorlevel 1 goto fail
echo.
echo Copy the JSON above to share results. No data has been uploaded.
pause
exit /b 0
:setup
echo First run START.cmd to finish setup, then stop the app with Ctrl+C.
pause
exit /b 1
:fail
echo Benchmark failed. See START-HERE.md.
pause
exit /b 1
