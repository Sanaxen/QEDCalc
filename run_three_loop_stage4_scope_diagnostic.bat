@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" exit /b 1
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_stage4_scope_diagnostic -v
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m examples.three_loop_stage4_scope_diagnostic
exit /b %ERRORLEVEL%
