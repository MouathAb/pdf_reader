@echo off
echo ================================================
echo PDF Reader - Initial Setup for Windows
echo ================================================
echo.

REM Check Python installation
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.11 or higher from https://www.python.org/
    echo Make sure to check "Add Python to PATH" during installation
    pause
    exit /b 1
)

echo [1/4] Checking Python version...
python --version

echo.
echo [2/4] Creating virtual environment...
if exist .venv (
    echo Virtual environment already exists, skipping creation
) else (
    python -m venv .venv
    if %errorlevel% neq 0 (
        echo ERROR: Failed to create virtual environment
        pause
        exit /b 1
    )
    echo Virtual environment created successfully
)

echo.
echo [3/4] Activating virtual environment...
call .venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)

echo.
echo [4/6] Upgrading pip...
python -m pip install --upgrade pip

echo.
echo [5/6] Installing llama-cpp-python (AI support)...
echo Using pre-built wheels to avoid compilation errors...
pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu

if %errorlevel% neq 0 (
    echo.
    echo WARNING: Failed to install llama-cpp-python
    echo AI features may not work, but continuing with other packages...
    echo.
)

echo.
echo [6/6] Installing remaining dependencies...
echo This may take 5-10 minutes depending on your internet connection...
echo.

pip install PyQt6 PyQt6-Charts PyMuPDF Pillow pytesseract scikit-learn sentence-transformers numpy camel-tools pyarabic sqlalchemy python-dotenv pyyaml tqdm

if %errorlevel% neq 0 (
    echo.
    echo ERROR: Failed to install dependencies
    echo Please check your internet connection and try again
    pause
    exit /b 1
)

echo.
echo ================================================
echo Setup completed successfully!
echo ================================================
echo.
echo Next steps:
echo 1. Close this window
echo 2. Double-click "run.bat" to start the application
echo.
pause
