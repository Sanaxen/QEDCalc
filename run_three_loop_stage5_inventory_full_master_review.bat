@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_stage5_inventory_full_master_plan examples.test_three_loop_stage5_legacy_full_master_review -v
if errorlevel 1 exit /b 1
if not "%~1"=="" (
    ".venv\Scripts\python.exe" -m examples.three_loop_stage5_legacy_full_master_review %*
    exit /b
)
for %%F in (Q20 Q18 Q12 Q17 Q22) do (
    ".venv\Scripts\python.exe" -m examples.three_loop_stage5_legacy_full_master_review %%F
    if errorlevel 1 exit /b 2
)
exit /b 0
