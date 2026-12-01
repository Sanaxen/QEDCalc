@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" exit /b 1
if "%~1"=="" goto :usage
if "%~2"=="" goto :usage
if "%~3"=="" goto :usage
if "%~4"=="" goto :usage
if not "%~5"=="" goto :usage
".venv\Scripts\python.exe" -m examples.three_loop_master_basis_sector_pilot "%~1" --family "%~2" --baseline "%~3" --envelope "%~4"
exit /b %ERRORLEVEL%
:usage
echo Usage: %~nx0 plan^|run FAMILY BASELINE ENVELOPE
exit /b 2
