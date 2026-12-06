@echo off
setlocal
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
py -3 -c "import sys" >nul 2>&1
if not errorlevel 1 goto launcher
python -c "import sys; sys.exit(sys.version_info.major != 3)" >nul 2>&1
if not errorlevel 1 goto pythonpath
echo Python 3을 찾지 못했습니다. 설치안내.txt의 수동 설치를 이용해 주세요.
set "installResult=1"
goto finish
:launcher
py -3 -B "%~dp0install.py" %*
set "installResult=%errorlevel%"
goto finish
:pythonpath
python -B "%~dp0install.py" %*
set "installResult=%errorlevel%"
:finish
pause
exit /b %installResult%
