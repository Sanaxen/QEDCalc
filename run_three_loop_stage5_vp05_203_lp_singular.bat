@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m examples.three_loop_stage5_vp05_203_lp_singular
if errorlevel 1 exit /b 1
for %%Z in (7 generic) do (
 echo VP05_LP_SINGULAR_CASE %%Z
 wsl -- bash -c "set -o pipefail; tr -d '\r' < examples/run_vp05_203_lp_singular_guard.sh | bash -s -- %%Z"
 if errorlevel 1 exit /b 1
)
exit /b 0
