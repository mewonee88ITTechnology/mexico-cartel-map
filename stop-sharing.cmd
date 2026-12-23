@echo off
chcp 65001 >nul
cd /d "%~dp0"
python scripts\share.py stop
echo.
pause
