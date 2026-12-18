@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_stage5_vp05_native_resource_guard examples.test_three_loop_stage5_vp05_203_independent_audit examples.test_three_loop_stage5_vp05_203_independent_audit_fast -v
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -c "import sys; from pathlib import Path; from examples.three_loop_stage5_vp05_native_resource_guard import supervise; sys.exit(supervise([sys.executable, '-u', '-m', 'examples.three_loop_stage5_vp05_203_independent_audit_fast'], 43200, Path.cwd()))"
exit /b %ERRORLEVEL%
