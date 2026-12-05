@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
"runtime\python.exe" -B -X utf8 "check.py" %*
set "audit_result=%errorlevel%"
pause
exit /b %audit_result%
