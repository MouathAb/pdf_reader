@echo off
REM Windows Build Script for PDF Reader with AI
REM Run this script on a Windows machine

echo ========================================
echo PDF Reader - Windows Build Script
echo ========================================
echo.

REM Check Python version
python --version
if errorlevel 1 (
    echo ERROR: Python not found! Please install Python 3.11
    pause
    exit /b 1
)

echo.
echo Step 1: Cleaning previous builds...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist .venv rmdir /s /q .venv

echo.
echo Step 2: Creating virtual environment...
python -m venv .venv
call .venv\Scripts\activate.bat

echo.
echo Step 3: Upgrading pip...
python -m pip install --upgrade pip

echo.
echo Step 4: Installing dependencies...
pip install -r requirements.txt

echo.
echo Step 5: Installing llama-cpp-python for Windows...
pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu

echo.
echo Step 6: Installing PyInstaller...
pip install pyinstaller

echo.
echo Step 7: Building Windows executable...
pyinstaller pdf_reader_windows.spec --clean

echo.
echo Step 8: Creating distribution package...
if not exist "dist\PDF_Reader_Windows" mkdir "dist\PDF_Reader_Windows"
xcopy /E /I /Y "dist\PDF_Reader" "dist\PDF_Reader_Windows\PDF_Reader"
copy README.md "dist\PDF_Reader_Windows\"
copy WINDOWS_README.md "dist\PDF_Reader_Windows\README_AR.md"
copy requirements.txt "dist\PDF_Reader_Windows\"

echo.
echo Step 9: Creating README for distribution...
(
echo PDF Reader - Windows Edition
echo ============================
echo.
echo Quick Start:
echo 1. Extract this folder to your desired location
echo 2. Run PDF_Reader\PDF_Reader.exe
echo 3. Add your PDF files and start reading!
echo.
echo AI Summarization:
echo - Click the settings button to download AI models
echo - Models are stored in: %USERPROFILE%\.pdf_reader\models
echo - Recommended: Llama-3.2-1B (770MB^)
echo.
echo System Requirements:
echo - Windows 10/11 (64-bit^)
echo - 4GB RAM minimum (8GB+ for AI features^)
echo - 2GB disk space for app + models
echo.
echo For support and updates:
echo https://github.com/yourusername/pdf_reader
) > "dist\PDF_Reader_Windows\QUICK_START.txt"

echo.
echo ========================================
echo Build Complete!
echo ========================================
echo.
echo Package location: dist\PDF_Reader_Windows\
echo.
echo You can now:
echo 1. Test: cd dist\PDF_Reader_Windows\PDF_Reader ^&^& PDF_Reader.exe
echo 2. Zip and distribute: dist\PDF_Reader_Windows\
echo.
pause
echo.
echo Executable location: dist\PDF_Reader\PDF_Reader.exe
echo.
echo You can now distribute the entire 'dist\PDF_Reader' folder.
echo.
pause
