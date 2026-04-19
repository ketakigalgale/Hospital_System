@echo off
echo =========================================
echo  Hospital Bed Allocation System - Setup
echo =========================================

REM ── Step 1: Compile C Backend ──────────────────────────
echo.
echo [1/3] Compiling C backend...
gcc hospital_core.c -o hospital_core.exe -Wall -O2
IF %ERRORLEVEL% NEQ 0 (
    echo ERROR: Compilation failed! Make sure GCC is installed.
    echo Install MinGW from: https://winlibs.com/
    pause
    exit /b 1
)
echo     C backend compiled successfully!

REM ── Step 2: Install Python packages ────────────────────
echo.
echo [2/3] Installing Python packages...
pip install -r requirements.txt
IF %ERRORLEVEL% NEQ 0 (
    echo ERROR: pip install failed!
    pause
    exit /b 1
)
echo     Python packages installed!

REM ── Step 3: Launch Streamlit ────────────────────────────
echo.
echo [3/3] Launching Streamlit app...
echo     Open your browser at: http://localhost:8501
echo.
streamlit run app.py

pause