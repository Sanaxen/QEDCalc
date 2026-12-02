@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" exit /b 1
".venv\Scripts\python.exe" -m examples.three_loop_lbl01_monitor_retry
exit /b %ERRORLEVEL%
