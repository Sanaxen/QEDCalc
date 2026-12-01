@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" exit /b 1
if "%~1"=="" exit /b 2
if "%~2"=="" exit /b 2
set "COUNT=%~3"
if "%COUNT%"=="" set "COUNT=1"
".venv\Scripts\python.exe" -m examples.three_loop_master_basis_legacy_commit_retry --family "%~1" --baseline "%~2" --max-families "%COUNT%"
exit /b %ERRORLEVEL%
