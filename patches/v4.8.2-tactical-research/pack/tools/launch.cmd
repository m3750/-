@echo off
setlocal
chcp 65001 >nul
set "base=%~dp0.."
for %%P in ("%base%\runtime\python.exe" "%base%\..\DCM90s_v4.8.0\runtime\python.exe" "%base%\..\DCM90s_v4.8.0_WorldBalance_Playtest\DCM90s_v4.8.0\runtime\python.exe") do if exist "%%~fP" (
    set "exe=%%~fP"
    goto run
)
py -3 -c "import sys;sys.exit(sys.version_info<(3,11))" >nul 2>nul
if not errorlevel 1 goto py
python -c "import sys;sys.exit(sys.version_info<(3,11))" >nul 2>nul
if not errorlevel 1 (
    set "exe=python"
    goto run
)
echo v4.8.0 압축을 푼 DCM90s_v4.8.0 폴더와 DCM90s_v4.8.2 폴더를 나란히 두고 다시 실행하세요.
echo Python 3.11 이상이 설치된 PC에서도 실행할 수 있습니다.
exit /b 1
:py
py -3 -B -X utf8 "%~dp0start.py" %*
exit /b %errorlevel%
:run
"%exe%" -B -X utf8 "%~dp0start.py" %*
exit /b %errorlevel%
