@echo off
setlocal
cd /d "%~dp0"
set "SYMPY_GROUND_TYPES=python"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_stage5_vp05_global_closure_ancestry -v
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -c "import sys; from pathlib import Path; from examples.three_loop_stage5_vp05_native_resource_guard import supervise; sys.exit(supervise([sys.executable, '-u', '-m', 'examples.three_loop_stage5_vp05_global_closure_ancestry'], float('inf'), Path.cwd()))"
exit /b %ERRORLEVEL%
