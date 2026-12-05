@echo off
setlocal
chcp 65001 >nul
pushd "%~dp0"
if exist "..\DCM90s_v4.8.0\runtime\python.exe" (
  "..\DCM90s_v4.8.0\runtime\python.exe" scan_workshop.py %*
  goto finish
)
where py >nul 2>nul
if not errorlevel 1 (
  py -3 scan_workshop.py %*
  goto finish
)
where python >nul 2>nul
if not errorlevel 1 (
  python scan_workshop.py %*
  goto finish
)
echo Python 3.9+ is required. See README_KO.md.
popd
pause
exit /b 1
:finish
set "rc=%errorlevel%"
popd
pause
exit /b %rc%
