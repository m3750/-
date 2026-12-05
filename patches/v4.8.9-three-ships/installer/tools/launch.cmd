@echo off
setlocal
chcp 65001 >nul
if exist "%~dp0..\runtime\python.exe" (
    "%~dp0..\runtime\python.exe" -B -X utf8 "%~dp0start.py" %*
    goto done
)
py -3 -B -X utf8 "%~dp0start.py" %*
:done
exit /b %errorlevel%
