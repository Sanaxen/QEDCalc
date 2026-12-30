@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_stage5_master_correction_preflight -v
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m examples.three_loop_stage5_master_correction_preflight
exit /b %ERRORLEVEL%
