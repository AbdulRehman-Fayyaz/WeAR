@echo off
cd /d "%~dp0"

py -m pip install -r requirements.txt
if errorlevel 1 (
    echo Failed to install the required Python packages.
    pause
    exit /b 1
)

py -m streamlit run app.py --server.address 127.0.0.1
pause
