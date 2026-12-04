@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" exit /b 1
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_stage5_recovery_preflight examples.test_three_loop_stage5_recovery_run -v
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m examples.three_loop_stage5_recovery_run
exit /b %ERRORLEVEL%
