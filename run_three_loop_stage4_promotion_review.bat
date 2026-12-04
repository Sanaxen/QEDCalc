@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" exit /b 1
".venv\Scripts\python.exe" -m examples.three_loop_stage4_promotion_review
exit /b %ERRORLEVEL%
