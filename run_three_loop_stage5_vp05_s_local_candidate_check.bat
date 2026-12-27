@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_stage5_vp05_s_local_candidate_check -v
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -u -m examples.three_loop_stage5_vp05_s_local_candidate_check %*
exit /b %ERRORLEVEL%
