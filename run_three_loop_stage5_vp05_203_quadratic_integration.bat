@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_stage5_vp05_tensor_watchdog examples.test_three_loop_stage5_vp05_203_linear_joint examples.test_three_loop_stage5_vp05_202_quadratic_integration examples.test_three_loop_stage5_vp05_202_linear_integration -v
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -c "import sys; from pathlib import Path; from examples.three_loop_stage5_vp05_tensor_watchdog import supervise; sys.exit(supervise([sys.executable, '-u', '-m', 'examples.three_loop_stage5_vp05_203_quadratic_integration'], 600, Path.cwd()))"
exit /b %ERRORLEVEL%
