@echo off
setlocal
cd /d "%~dp0"
set "VP05_FLINT_SITE=%LOCALAPPDATA%\QEDCalc\vp05-flint-venv\Lib\site-packages"
if not exist "%VP05_FLINT_SITE%\flint" (
  echo Missing isolated FLINT installation: "%VP05_FLINT_SITE%"
  exit /b 2
)
set "SYMPY_GROUND_TYPES=python"
".venv\Scripts\python.exe" -c "import sys,os,unittest;sys.path.append(os.environ['VP05_FLINT_SITE']);sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['examples.test_three_loop_stage5_vp05_native_resource_guard','examples.test_three_loop_stage5_vp05_203_uv_exact_flint','examples.test_three_loop_stage5_vp05_203_uv_unit_arithmetic','examples.test_three_loop_stage5_vp05_203_uv_unit_migration','examples.test_three_loop_stage5_vp05_203_uv_audit_core'])).wasSuccessful())"
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -c "import sys; from pathlib import Path; from examples.three_loop_stage5_vp05_native_resource_guard import supervise; sys.exit(supervise([sys.executable, '-u', '-m', 'examples.three_loop_stage5_vp05_203_uv_independent_audit'], 43200, Path.cwd()))"
exit /b %ERRORLEVEL%
