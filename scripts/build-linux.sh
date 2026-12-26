#!/bin/sh
# Builds dist/Eyegor on Linux. Needs Python 3.10+ with tkinter and venv
# (Debian/Ubuntu: sudo apt install python3-tk python3-venv).
# Build tools go into a private virtual environment (.venv-build), so your own Python packages are not changed.
set -e
cd "$(dirname "$0")/.."
[ -x .venv-build/bin/python ] || python3 -m venv .venv-build
PY=.venv-build/bin/python
"$PY" -m pip install --quiet --upgrade pip pyinstaller certifi
"$PY" -m PyInstaller --noconfirm --clean --onefile --name Eyegor --add-data "assets:assets" eyegor.pyw
echo "Built dist/Eyegor"
