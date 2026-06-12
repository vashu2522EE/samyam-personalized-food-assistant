@echo off
echo Cleaning up old Mac environment...
if exist "venv" rmdir /s /q "venv"
if exist ".venv" rmdir /s /q ".venv"

echo Creating new Windows virtual environment...
python -m venv venv

echo Activating environment and installing requirements...
call venv\Scripts\activate.bat
pip install --no-cache-dir -r requirements.txt

echo Starting FastAPI server...
python -m app.main
