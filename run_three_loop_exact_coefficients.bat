@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_exact_master_coefficient_api examples.test_three_loop_exact_coefficients examples.test_three_loop_exact_coefficient_archive examples.test_three_loop_q41_coefficient_adapter examples.test_three_loop_q08_coefficient_adapter -v 2>&1
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -u -m examples.three_loop_exact_coefficients --guard %*
exit /b %ERRORLEVEL%
