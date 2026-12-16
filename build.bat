@echo off
echo [1/3] Installing packages (first time takes a few minutes)...
python -m pip install --upgrade pip
python -m pip install PySide6-Essentials pyinstaller
echo [2/3] Building CatPet.exe ...
python -m PyInstaller --noconfirm --onefile --noconsole --name CatPet --icon cat.ico --add-data "sprites;sprites" --exclude-module tkinter cat_pet.py
echo [3/3] Done! Your program is dist\CatPet.exe
pause
