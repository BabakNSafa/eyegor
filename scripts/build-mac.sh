#!/bin/sh
# Builds dist/Eyegor.app on a Mac. Needs Python 3.10+ with tkinter (python.org installer recommended).
# Build tools go into a private virtual environment (.venv-build), so your own Python packages are not changed.
set -e
cd "$(dirname "$0")/.."
[ -x .venv-build/bin/python ] || python3 -m venv .venv-build
PY=.venv-build/bin/python
"$PY" -m pip install --quiet --upgrade pip pyinstaller pillow certifi
"$PY" -m PyInstaller --noconfirm --clean --windowed --name Eyegor \
    --icon assets/eyegor-icon.png --add-data "assets:assets" \
    --osx-bundle-identifier org.safalab.eyegor eyegor.pyw
echo "Built dist/Eyegor.app - drag it into Applications."
