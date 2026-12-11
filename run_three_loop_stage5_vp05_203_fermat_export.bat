@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -c "import sys; from pathlib import Path; from examples.three_loop_stage5_vp05_tensor_watchdog import supervise; sys.exit(supervise([sys.executable, '-u', '-m', 'examples.three_loop_stage5_vp05_203_fermat_export'], 1800, Path.cwd()))"
if errorlevel 1 exit /b 1
wsl.exe -- sh -lc "echo FERMAT_DISCOVERY; printenv FERMATPATH; command -v fer64; command -v fermat; find /home /opt /usr/local -type f -name fer64 -print 2>/dev/null | head -20"
exit /b %ERRORLEVEL%
