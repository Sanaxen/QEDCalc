@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_stage5_master_correction_registration examples.test_three_loop_stage4_registration examples.test_three_loop_stage5_vp03_review_close examples.test_three_loop_stage5_vp05_registration -v
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m examples.three_loop_stage5_master_correction_registration
exit /b %ERRORLEVEL%
