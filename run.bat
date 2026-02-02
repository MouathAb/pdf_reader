@echo off
echo ================================================
echo PDF Reader - Starting Application
echo ================================================
echo.

REM Check if virtual environment exists
if not exist .venv (
    echo ERROR: Virtual environment not found!
    echo Please run "setup.bat" first to complete the initial setup
    echo.
    pause
    exit /b 1
)

REM Activate virtual environment
call .venv\Scripts\activate.bat

REM Check if activation was successful
if %errorlevel% neq 0 (
    echo ERROR: Failed to activate virtual environment
    echo Please run "setup.bat" again
    echo.
    pause
    exit /b 1
)

REM Run the application
echo Starting PDF Reader...
echo.
python main.py

REM If the application exits with an error
if %errorlevel% neq 0 (
    echo.
    echo ERROR: Application exited with an error
    echo Please check the error messages above
    echo.
    pause
)
