@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -c "import sys; from pathlib import Path; from examples.three_loop_stage5_vp05_native_resource_guard import supervise; sys.exit(supervise([sys.executable, '-u', '-m', 'examples.three_loop_stage5_vp05_203_audit_fast_benchmark'], 1800, Path.cwd()))"
exit /b %ERRORLEVEL%
