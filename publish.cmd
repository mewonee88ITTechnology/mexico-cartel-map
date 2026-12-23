@echo off
cd /d "%~dp0"
echo [1/3] Собираю index.html из исходников...
python scripts\build_site.py
if errorlevel 1 goto err
echo [2/3] Коммичу изменения...
git add -A
git commit -m "Update atlas" || echo Нет изменений для коммита.
echo [3/3] Отправляю на GitHub...
git push
if errorlevel 1 goto err
echo.
echo Готово! GitHub Pages обновится примерно через минуту:
echo https://mewonee88ittechnology.github.io/mexico-cartel-map/
echo.
pause
exit /b 0
:err
echo.
echo Что-то пошло не так - смотри сообщение выше.
pause
exit /b 1
