@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m examples.three_loop_stage5_q30_registration
exit /b %ERRORLEVEL%
