#!/bin/sh
# Builds dist/Eyegor.app on a Mac. Needs Python 3.10+ with tkinter (python.org installer recommended).
set -e
cd "$(dirname "$0")/.."
python3 -m pip install --upgrade pyinstaller pillow
python3 -m PyInstaller --noconfirm --clean --windowed --name Eyegor \
    --icon assets/eyegor-icon.png --add-data "assets:assets" \
    --osx-bundle-identifier org.safalab.eyegor eyegor.pyw
echo "Built dist/Eyegor.app - drag it into Applications."
