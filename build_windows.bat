@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

cd /d "%~dp0"

echo === [1/4] Create venv ===
if not exist .venv (
    python -m venv .venv
    if errorlevel 1 (
        echo.
        echo Python not found. Install Python 3.11 ^(Windows installer 64-bit^) from python.org
        echo Make sure to check "Add Python to PATH" during install.
        pause
        exit /b 1
    )
)

call .venv\Scripts\activate.bat

echo === [2/4] Install dependencies ===
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install pyinstaller

echo === [3/4] Clean previous build ===
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo === [4/4] Run PyInstaller ===
pyinstaller --noconfirm manse-stock.spec
if errorlevel 1 (
    echo.
    echo Build failed. See log above.
    pause
    exit /b 1
)

echo.
echo ============================================
echo Build complete.
echo Executable: dist\manse-stock\manse-stock.exe
echo Distribute the entire dist\manse-stock\ folder.
echo ============================================
pause
