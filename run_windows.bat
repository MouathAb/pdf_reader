@echo off
REM Quick Run Script for Windows
REM Use this to run the app without building

echo Starting PDF Reader...

REM Activate virtual environment
call venv_windows\Scripts\activate.bat

REM Run application
python main.py

pause
