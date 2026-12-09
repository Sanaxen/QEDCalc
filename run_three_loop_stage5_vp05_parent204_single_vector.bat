@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_stage5_vp05_tensor_watchdog -v
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -c "import sys; from examples.three_loop_stage5_vp05_tensor_watchdog import supervise; from pathlib import Path; sys.exit(supervise([sys.executable, '-u', '-m', 'unittest', 'examples.test_three_loop_stage5_vp05_parent204_single_vector', '-v'], 300, Path.cwd()))"
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -c "import sys; from examples.three_loop_stage5_vp05_tensor_watchdog import supervise; from pathlib import Path; sys.exit(supervise([sys.executable, '-u', '-m', 'examples.three_loop_stage5_vp05_parent204_single_vector'], 600, Path.cwd()))"
exit /b %ERRORLEVEL%
