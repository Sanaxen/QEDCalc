@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_q08_coefficient_prepare -v 2>&1
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -u -m examples.three_loop_q08_coefficient_prepare --guard %*
exit /b %ERRORLEVEL%
