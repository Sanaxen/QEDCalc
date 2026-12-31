@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest examples.test_three_loop_projected_amplitude_archive -v 2>&1
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -u -m examples.three_loop_projected_amplitude_archive --guard %*
exit /b %ERRORLEVEL%
