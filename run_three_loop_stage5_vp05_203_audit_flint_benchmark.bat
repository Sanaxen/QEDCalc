@echo off
setlocal
cd /d "%~dp0"
set "PY=%LOCALAPPDATA%\QEDCalc\vp05-flint-venv\Scripts\python.exe"
if not exist "%PY%" (
  echo Missing isolated VP05 FLINT benchmark environment: "%PY%"
  exit /b 2
)
set "SYMPY_GROUND_TYPES=python"
"%PY%" -c "import sys; from pathlib import Path; from examples.three_loop_stage5_vp05_native_resource_guard import supervise; sys.exit(supervise([sys.executable, '-u', '-m', 'examples.three_loop_stage5_vp05_203_audit_flint_benchmark'], 1800, Path.cwd()))"
exit /b %ERRORLEVEL%
