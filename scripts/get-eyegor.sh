#!/bin/sh
# One-line Eyegor install for macOS (Apple Silicon):
#   curl -fsSL https://raw.githubusercontent.com/BabakNSafa/eyegor/main/scripts/get-eyegor.sh | sh
#
# Downloads the latest release from GitHub, checks it against the SHA-256 checksum that
# GitHub publishes, asks where to put Eyegor.app (Applications by default) and opens it.
# Turn "start at login" on inside the app: right-click Eyegor > Settings.
set -eu
REPO="BabakNSafa/eyegor"
ASSET="Eyegor-macOS.zip"
UA="Eyegor-installer"

echo "Looking up the latest Eyegor release..."
JSON=$(curl -fsSL -A "$UA" -H "Accept: application/vnd.github+json" \
       "https://api.github.com/repos/$REPO/releases/latest")
# One field per line; in GitHub's JSON an asset's "digest" and "browser_download_url" follow its "name".
INFO=$(printf '%s\n' "$JSON" | tr ',{}' '\n\n\n' | awk -v want="\"$ASSET\"" '
  /"name":/ { found = (index($0, want) > 0) }
  found && /"digest":/ { sub(/.*"sha256:/, ""); sub(/".*/, ""); digest = $0 }
  found && /"browser_download_url":/ { sub(/^"browser_download_url": *"/, ""); sub(/".*/, ""); url = $0; found = 0 }
  END { print digest " " url }')
WANT=${INFO%% *}
URL=${INFO#* }
case "$URL" in https://github.com/$REPO/releases/download/*) ;; *)
  echo "Couldn't find the Mac download. Get it from https://github.com/$REPO/releases" >&2; exit 1;; esac
if [ ${#WANT} -ne 64 ]; then
  echo "GitHub didn't publish a checksum for this download, so it was not installed." >&2; exit 1
fi

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
echo "Downloading $URL ..."
curl -fsSL -A "$UA" -o "$WORK/$ASSET" "$URL"
GOT=$(shasum -a 256 "$WORK/$ASSET" | awk '{print $1}')
if [ "$GOT" != "$WANT" ]; then
  echo "The download didn't match GitHub's checksum, so it was not installed." >&2; exit 1
fi
echo "Checksum OK."
ditto -x -k "$WORK/$ASSET" "$WORK/app"

DEST="/Applications"
if [ -r /dev/tty ]; then
  printf "Where should Eyegor.app go? [Enter = %s]: " "$DEST" > /dev/tty
  read -r ANSWER < /dev/tty || ANSWER=""
  [ -n "$ANSWER" ] && DEST=$ANSWER
fi
case "$DEST" in "~"*) DEST="$HOME${DEST#\~}";; esac
mkdir -p "$DEST"
if [ ! -w "$DEST" ]; then
  echo "Can't write to $DEST. Run again and choose a folder you own, e.g. $HOME/Applications" >&2; exit 1
fi
osascript -e 'tell application "Eyegor" to quit' >/dev/null 2>&1 || true
rm -rf "$DEST/Eyegor.app"
mv "$WORK/app/Eyegor.app" "$DEST/Eyegor.app"
echo "Installed: $DEST/Eyegor.app"
open "$DEST/Eyegor.app"
echo "To start Eyegor at login: right-click Eyegor > Settings > Start Eyegor at login."
