@echo off
setlocal
cd /d "%~dp0"
set "SYMPY_GROUND_TYPES=python"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_stage5_vp05_alternative_closure_review -v
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m examples.three_loop_stage5_vp05_alternative_closure_review
exit /b %ERRORLEVEL%
