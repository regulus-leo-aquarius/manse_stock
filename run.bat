@echo off
chcp 65001 >nul
setlocal

cd /d "%~dp0"

echo === [1/4] git pull ===
git pull origin main
if errorlevel 1 (
    echo.
    echo git pull failed. Check network or git status.
    pause
    exit /b 1
)

echo.
echo === [2/4] Activate venv ===
if not exist .venv (
    echo .venv not found. Creating new venv...
    python -m venv .venv
    if errorlevel 1 (
        echo Python not found. Install Python 3.12 ^(64-bit^) from python.org first.
        pause
        exit /b 1
    )
)
call .venv\Scripts\activate.bat

echo.
echo === [3/4] Sync dependencies ===
python -m pip install --upgrade pip >nul
pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo Dependency install failed.
    pause
    exit /b 1
)

echo.
echo === [4/4] Launch Streamlit ===
echo Browser will open at http://localhost:8501
echo Press Ctrl+C in this window to stop.
echo.
streamlit run app.py

pause
