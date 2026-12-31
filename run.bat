@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

set "PYTHON_CMD="

if not exist ".venv\Scripts\python.exe" goto check_py
".venv\Scripts\python.exe" -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 set "PYTHON_CMD=".venv\Scripts\python.exe""
if defined PYTHON_CMD goto run_launcher

:check_py
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 set "PYTHON_CMD=py -3"
if defined PYTHON_CMD goto run_launcher

python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 set "PYTHON_CMD=python"
if defined PYTHON_CMD goto run_launcher

python3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 set "PYTHON_CMD=python3"
if defined PYTHON_CMD goto run_launcher

where uv >nul 2>&1
if not errorlevel 1 set "PYTHON_CMD=uv run --no-project python"
if defined PYTHON_CMD goto run_launcher

echo [BŁĄD] Nie znaleziono Pythona 3.10 lub nowszego ani narzędzia uv.
echo.
echo Jak zainstalować Pythona lub uv w systemie Windows:
echo   1. Python (instalator): https://www.python.org/downloads/
echo      (zaznacz opcję "Add python.exe to PATH")
echo   2. Python (winget): winget install Python.Python.3.12
echo   3. Lub zainstaluj uv (sam pobierze Pythona):
echo      powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
echo.
pause
exit /b 1

:run_launcher
%PYTHON_CMD% "%~dp0launcher.py" %*
set "EXIT_CODE=%ERRORLEVEL%"

if not "%EXIT_CODE%"=="0" (
    echo.
    pause
)

exit /b %EXIT_CODE%
