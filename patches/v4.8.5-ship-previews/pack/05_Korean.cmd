@echo off
setlocal
call "%~dp0tools\launch.cmd" korean-apply %*
set "rc=%errorlevel%"
if "%~1"=="" pause
exit /b %rc%
