@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0" || exit /b 1
if not exist "backend\.venv\Scripts\pythonw.exe" (
    echo Подготовка Python для первого запуска…
    python -m venv "backend\.venv" || goto error
)
if not exist "backend\.venv\Lib\site-packages\uvicorn\__init__.py" (
    "backend\.venv\Scripts\python.exe" -m pip install -r "backend\requirements.txt" || goto error
)
if not exist "frontend\node_modules\vite\bin\vite.js" (
    echo Подготовка интерфейса для первого запуска…
    call npm.cmd --prefix "frontend" ci || goto error
)
start "" "backend\.venv\Scripts\pythonw.exe" "backend\launcher.py"
exit /b 0

:error
echo.
echo Проверьте установку Python и Node.js, а также подключение к интернету.
pause
exit /b 1
