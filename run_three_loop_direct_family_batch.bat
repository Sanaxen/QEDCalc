@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_direct_family_batch examples.test_three_loop_family_reduction_reuse examples.test_three_loop_q08_coefficient_prepare examples.test_three_loop_exact_master_coefficient_api examples.test_three_loop_projected_amplitude_archive -v 2>&1
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -u -m examples.three_loop_direct_family_batch --guard %*
exit /b %ERRORLEVEL%
