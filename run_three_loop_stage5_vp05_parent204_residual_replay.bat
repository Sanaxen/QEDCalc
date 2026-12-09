@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_stage5_vp05_tensor_watchdog -v
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -c "import sys; from pathlib import Path; from examples.three_loop_stage5_vp05_tensor_watchdog import supervise; sys.exit(supervise([sys.executable, '-u', '-m', 'unittest', 'examples.test_three_loop_stage5_vp05_parent204_residual_replay', '-v'], 300, Path.cwd()))"
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -c "import sys; from pathlib import Path; from examples.three_loop_stage5_vp05_tensor_watchdog import supervise; sys.exit(supervise([sys.executable, '-u', '-m', 'examples.three_loop_stage5_vp05_parent204_residual_replay'], 1800, Path.cwd()))"
exit /b %ERRORLEVEL%
