@echo off
setlocal
chcp 65001 >nul
"%~dp0runtime\python.exe" -B -X utf8 "%~dp0tools\collect.py" %*
set "rc=%errorlevel%"
if "%~1"=="" pause
exit /b %rc%
