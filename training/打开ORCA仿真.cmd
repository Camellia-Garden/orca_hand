@echo off
setlocal
cd /d "%~dp0.." || exit /b 1
if not exist "training\.venv\Scripts\python.exe" (
    echo The training environment was not found. See training\README.md.
    pause
    exit /b 1
)
"training\.venv\Scripts\python.exe" "training\view_cube.py" %*
if errorlevel 1 (
    pause
    exit /b 1
)
