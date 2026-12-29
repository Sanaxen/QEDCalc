@echo off
setlocal
cd /d "%~dp0"
set "VP05_FLINT_SITE=%LOCALAPPDATA%\QEDCalc\vp05-flint-venv\Lib\site-packages"
if not exist "%VP05_FLINT_SITE%\flint" (
  echo Missing isolated FLINT installation: "%VP05_FLINT_SITE%"
  exit /b 2
)
set "SYMPY_GROUND_TYPES=python"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_stage5_vp05_remaining_cut_diagnostic -v
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -c "import sys; from pathlib import Path; from examples.three_loop_stage5_vp05_native_resource_guard import supervise; sys.exit(supervise([sys.executable, '-u', '-m', 'examples.three_loop_stage5_vp05_remaining_lp_invariant_audit'], float('inf'), Path.cwd()))"
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -c "import sys; from pathlib import Path; from examples.three_loop_stage5_vp05_native_resource_guard import supervise; sys.exit(supervise([sys.executable, '-u', '-m', 'examples.three_loop_stage5_vp05_remaining_cut_diagnostic'] + sys.argv[1:], float('inf'), Path.cwd()))" %*
exit /b %ERRORLEVEL%
