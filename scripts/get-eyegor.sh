#!/bin/sh
# One-line Eyegor install for macOS (Apple Silicon) and Linux (64-bit Intel/AMD):
#   curl -fsSL https://raw.githubusercontent.com/BabakNSafa/eyegor/main/scripts/get-eyegor.sh | sh
#
# Downloads the latest release from GitHub, checks it against the SHA-256 checksum that
# GitHub publishes, asks where to put Eyegor and opens it. On Linux it also asks about
# adding Eyegor to your applications menu.
# Turn "start at login" on inside the app: right-click Eyegor > Settings.
set -eu
REPO="BabakNSafa/eyegor"
UA="Eyegor-installer"
SYSTEM=$(uname -s)
case "$SYSTEM" in
  Darwin) ASSET="Eyegor-macOS.zip" ;;
  Linux)
    ASSET="Eyegor-Linux.zip"
    if [ "$(uname -m)" != "x86_64" ]; then
      echo "The Linux download is for 64-bit Intel/AMD computers. On others, run eyegor.pyw with Python 3." >&2; exit 1
    fi ;;
  *) echo "This installer is for macOS and Linux." >&2; exit 1 ;;
esac

ask() {   # ask "question" "default": the answer, or the default when there is no terminal
  ANSWER=""
  if (: < /dev/tty) 2>/dev/null; then
    printf "%s [Enter = %s]: " "$1" "$2" > /dev/tty
    read -r ANSWER < /dev/tty || ANSWER=""
  fi
  [ -n "$ANSWER" ] || ANSWER=$2
}

echo "Looking up the latest Eyegor release..."
JSON=$(curl -fsSL -A "$UA" -H "Accept: application/vnd.github+json" \
       "https://api.github.com/repos/$REPO/releases/latest")
# One field per line; in GitHub's JSON an asset's "digest" and "browser_download_url" follow its "name".
INFO=$(printf '%s\n' "$JSON" | tr ',{}' '\n\n\n' | awk -v want="\"$ASSET\"" '
  /"name":/ { found = (index($0, want) > 0) }
  found && /"digest":/ { sub(/.*"sha256:/, ""); sub(/".*/, ""); digest = $0 }
  found && /"browser_download_url":/ { sub(/^ *"browser_download_url": *"/, ""); sub(/".*/, ""); url = $0; found = 0 }
  END { print digest " " url }')
WANT=${INFO%% *}
URL=${INFO#* }
case "$URL" in https://github.com/$REPO/releases/download/*) ;; *)
  echo "Couldn't find the download for your system. See https://github.com/$REPO/releases" >&2; exit 1;; esac
if [ ${#WANT} -ne 64 ]; then
  echo "GitHub didn't publish a checksum for this download, so it was not installed." >&2; exit 1
fi

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
echo "Downloading $URL ..."
curl -fsSL -A "$UA" -o "$WORK/$ASSET" "$URL"
if command -v sha256sum >/dev/null 2>&1; then GOT=$(sha256sum "$WORK/$ASSET"); else GOT=$(shasum -a 256 "$WORK/$ASSET"); fi
GOT=${GOT%% *}
if [ "$GOT" != "$WANT" ]; then
  echo "The download didn't match GitHub's checksum, so it was not installed." >&2; exit 1
fi
echo "Checksum OK."

if [ "$SYSTEM" = "Darwin" ]; then
  ditto -x -k "$WORK/$ASSET" "$WORK/app"
  ask "Where should Eyegor.app go?" "/Applications"
else
  mkdir "$WORK/app"
  if command -v unzip >/dev/null 2>&1; then unzip -q "$WORK/$ASSET" -d "$WORK/app"
  elif command -v python3 >/dev/null 2>&1; then python3 -m zipfile -e "$WORK/$ASSET" "$WORK/app"
  else echo "Please install unzip and run this again." >&2; exit 1; fi
  ask "Which folder should Eyegor go in?" "$HOME/.local/bin"
fi
DEST=$ANSWER
case "$DEST" in "~"*) DEST="$HOME${DEST#\~}";; esac
mkdir -p "$DEST"
if [ ! -w "$DEST" ]; then
  echo "Can't write to $DEST. Run again and choose a folder you own." >&2; exit 1
fi
DEST=$(cd "$DEST" && pwd)

if [ "$SYSTEM" = "Darwin" ]; then
  osascript -e 'tell application "Eyegor" to quit' >/dev/null 2>&1 || true
  rm -rf "$DEST/Eyegor.app"
  mv "$WORK/app/Eyegor.app" "$DEST/Eyegor.app"
  echo "Installed: $DEST/Eyegor.app"
  open "$DEST/Eyegor.app"
else
  pkill -u "$(id -u)" -x Eyegor 2>/dev/null || true
  chmod 755 "$WORK/app/Eyegor"
  mv -f "$WORK/app/Eyegor" "$DEST/Eyegor"
  echo "Installed: $DEST/Eyegor"
  ask "Add Eyegor to your applications menu? (yes/no)" "yes"
  case "$ANSWER" in [Yy]*)
    DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
    mkdir -p "$DATA/applications" "$DATA/icons"
    cp "$WORK/app/eyegor-icon.png" "$DATA/icons/eyegor.png"
    printf '[Desktop Entry]\nType=Application\nName=Eyegor\nComment=Walking-eyeball break buddy\nExec="%s"\nIcon=%s\nTerminal=false\nCategories=Utility;\n' \
      "$DEST/Eyegor" "$DATA/icons/eyegor.png" > "$DATA/applications/eyegor.desktop"
    echo "Added to your applications menu." ;;
  esac
  if [ -n "${DISPLAY:-}" ]; then
    nohup "$DEST/Eyegor" >/dev/null 2>&1 &
  fi
fi
echo "To start Eyegor at login: right-click Eyegor > Settings > Start Eyegor at login."
