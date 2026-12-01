@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" exit /b 1
if "%~1"=="" exit /b 2
if "%~2"=="" exit /b 2
if "%~3"=="" exit /b 2
".venv\Scripts\python.exe" -m examples.three_loop_master_basis_defer_closure_mismatch "%~1" "%~2" "%~3"
exit /b %ERRORLEVEL%
