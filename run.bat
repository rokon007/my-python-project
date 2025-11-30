@echo off
REM Crazy Time Analyzer Bot - Quick Start Script
REM Windows Batch File

echo ================================
echo Crazy Time Analyzer Bot
echo ================================
echo.

REM Check if virtual environment exists
if not exist "venv\" (
    echo [ERROR] Virtual environment not found!
    echo Please run setup.bat first.
    pause
    exit /b 1
)

REM Activate virtual environment
echo [INFO] Activating virtual environment...
call venv\Scripts\activate.bat

REM Check if .env exists
if not exist ".env" (
    echo [WARNING] .env file not found!
    echo Creating from template...
    copy .env.example .env
    echo.
    echo [ACTION REQUIRED] Please edit .env file with your settings!
    echo Press any key to continue anyway...
    pause >nul
)

REM Check for required folders
if not exist "data\" mkdir data
if not exist "logs\" mkdir logs
if not exist "models\" mkdir models

echo.
echo [INFO] Starting Crazy Time Analyzer...
echo.

REM Run the application
python main.py

REM Check exit code
if %ERRORLEVEL% neq 0 (
    echo.
    echo [ERROR] Application crashed with error code %ERRORLEVEL%
    echo Check logs\crazytime_bot.log for details
    pause
)

deactivate