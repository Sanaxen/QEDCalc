@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m examples.three_loop_stage5_vp05_d_trial
exit /b %ERRORLEVEL%
