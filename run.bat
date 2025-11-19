@echo off
echo ========================================
echo Interactive Wall - Computer Science IA
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8 or higher from https://www.python.org/
    pause
    exit /b 1
)

REM Check if requirements are installed
echo Checking dependencies...
python -c "import cv2, mediapipe, numpy" >nul 2>&1
if errorlevel 1 (
    echo Installing required packages...
    echo (You may see PATH warnings - these are safe to ignore)
    pip install -r requirements.txt --no-warn-script-location
    if errorlevel 1 (
        echo ERROR: Failed to install dependencies
        pause
        exit /b 1
    )
    echo.
    echo Verifying installation...
    python verify_installation.py
    if errorlevel 1 (
        echo.
        echo WARNING: Some packages may not be installed correctly
        pause
    )
)

echo.
echo Starting Interactive Wall application...
echo.
echo Usage examples:
echo   run.bat                    - Use default camera (camera 1)
echo   run.bat -c 0               - Use camera 0
echo   run.bat -c 1 -c2 0         - Dual camera mode (camera 1 + camera 0)
echo.
echo.

REM Pass all command line arguments to Python script
python main.py %*

pause

