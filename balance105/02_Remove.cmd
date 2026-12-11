@echo off
chcp 65001 >nul
set PYTHONUTF8=1
"%~dp0runtime\python.exe" -X utf8 "%~dp0install.py" --remove %*
set "result=%errorlevel%"
pause
exit /b %result%
