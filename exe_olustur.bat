@echo off
REM xMix.exe olusturur -> dist\xMix\xMix.exe
cd /d "%~dp0"
if not exist .venv ( py -3 -m venv .venv || python -m venv .venv )
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --onefile --windowed --name xMix --icon assets\xmix.ico --add-data "assets;assets" main.py
echo.
echo Bitti: dist\xMix.exe
pause
