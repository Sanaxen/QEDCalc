@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m examples.three_loop_stage5_console_recovery
exit /b %ERRORLEVEL%
