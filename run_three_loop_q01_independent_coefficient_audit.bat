@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_q01_independent_coefficient_audit examples.test_three_loop_q01_exact_replay examples.test_three_loop_q01_coefficient_archive examples.test_three_loop_coefficient_inventory -v 2>&1
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -u -m examples.three_loop_q01_independent_coefficient_audit --guard %*
exit /b %ERRORLEVEL%
