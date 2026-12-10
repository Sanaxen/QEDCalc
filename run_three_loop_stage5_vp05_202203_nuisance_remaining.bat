@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_stage5_vp05_tensor_watchdog -v
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -c "import sys; from pathlib import Path; from examples.three_loop_stage5_vp05_tensor_watchdog import supervise; sys.exit(supervise([sys.executable, '-u', '-m', 'unittest', 'examples.test_three_loop_stage5_vp05_202203_adaptive_joint', 'examples.test_three_loop_stage5_vp05_202203_residual_symmetry', 'examples.test_three_loop_stage5_vp05_202203_nuisance_projection', '-v'], 300, Path.cwd()))"
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -c "import sys; from pathlib import Path; from examples.three_loop_stage5_vp05_tensor_watchdog import supervise; sys.exit(supervise([sys.executable, '-u', '-m', 'examples.three_loop_stage5_vp05_202203_nuisance_remaining']+sys.argv[1:], 3660, Path.cwd()))" %*
exit /b %ERRORLEVEL%
