@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Запускаю шаринг атласа (локальный сервер + публичная ссылка)...
echo.
python scripts\share.py start
echo.
echo Окно можно закрыть — шаринг продолжит работать в фоне.
echo Остановить шаринг: stop-sharing.cmd
echo.
pause
