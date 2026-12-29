@echo off
chcp 65001 >nul
setlocal
set "APACHE_ROOT=C:\Program Files\Apache"
set "SITE_ROOT=%~dp0..\.."

if not exist "%APACHE_ROOT%\bin\httpd.exe" (
    echo Apache не найден в папке "%APACHE_ROOT%".
    echo Для продолжения нажми любую клавишу.
    pause >nul
    exit /b 1
)

if not exist "%~dp0.runtime" mkdir "%~dp0.runtime"
pushd "%SITE_ROOT%"
"%APACHE_ROOT%\bin\httpd.exe" -d "%APACHE_ROOT%" -f "%APACHE_ROOT%\conf\httpd.conf" -t
if errorlevel 1 (
    popd
    echo Для продолжения нажми любую клавишу.
    pause >nul
    exit /b 1
)

echo.
echo Сайт KFproduction: http://localhost/
echo Проверка CGI:      http://localhost/server-scripts/test.py
echo Оставь это окно открытым. Чтобы остановить Apache, нажми здесь Ctrl+C.
echo Если Apache уже запущен, используй открытое окно сервера.
echo.
"%APACHE_ROOT%\bin\httpd.exe" -d "%APACHE_ROOT%" -f "%APACHE_ROOT%\conf\httpd.conf"
set "APACHE_EXIT=%ERRORLEVEL%"
popd
if not "%APACHE_EXIT%"=="0" (
    echo Apache завершился с ошибкой. Подробности: tools\apache\.runtime\error.log.
    echo Для продолжения нажми любую клавишу.
    pause >nul
)
exit /b %APACHE_EXIT%
