@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_stage5_vp05_parent204_shell05 examples.test_three_loop_stage5_vp05_parent204_shell06 -v
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m examples.three_loop_stage5_vp05_parent204_shell06 %*
exit /b %ERRORLEVEL%
