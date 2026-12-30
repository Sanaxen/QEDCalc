@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_coefficient_inventory -v 2>&1
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m examples.three_loop_coefficient_inventory
exit /b %ERRORLEVEL%
