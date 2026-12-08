@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_stage5_vp05_parent204_shell07 examples.test_three_loop_stage5_vp05_parent204_shell08 examples.test_three_loop_stage5_vp05_parent204_shell09 examples.test_three_loop_stage5_vp05_parent204_shell10 -v
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m examples.three_loop_stage5_vp05_parent204_shell10 %*
exit /b %ERRORLEVEL%
