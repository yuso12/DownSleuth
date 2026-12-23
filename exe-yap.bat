@echo off
cd /d "%~dp0"
python -m pip install pyinstaller
python -m PyInstaller --onefile --windowed --name IndirilenlerDedektifi baslat.pyw
pause
