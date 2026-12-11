@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m examples.three_loop_stage5_vp05_203_lp_singular
if errorlevel 1 exit /b 1
for %%Z in (7 generic) do (
 echo VP05_LP_SINGULAR_CASE %%Z
 wsl -- bash -c "ulimit -v 2097152; exec timeout --signal=TERM --kill-after=10s 1800s Singular -q output/vp05_stage5_203_lp_singular/critical_%%Z.sing"
 if errorlevel 1 exit /b 1
)
exit /b 0
