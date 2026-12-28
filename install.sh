#!/bin/bash
# Builds ~/Applications/PurrPace.app from the official Electron download plus the files next to this script.
# Run it again after `git pull` to update; your time log is kept.
set -euo pipefail
V=45.8.2; HERE=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
[ "$(uname -m)" = arm64 ] && A=arm64 || A=x64
Z=electron-v$V-darwin-$A.zip; U=https://github.com/electron/electron/releases/download/v$V
curl -fL --retry 3 -o "$T/$Z" "$U/$Z"; curl -fsSL "$U/SHASUMS256.txt" | grep " \*$Z\$" > "$T/sum"
(cd "$T" && shasum -a 256 -c sum && ditto -xk "$Z" x)
N="$T/x/Electron.app"; R="$N/Contents/Resources"; I="$N/Contents/Info.plist"
rm -f "$R/default_app.asar"; cp -R "$HERE/app" "$R/app"; cp "$HERE/icon.icns" "$R/electron.icns"
for kv in "CFBundleName PurrPace" "CFBundleDisplayName PurrPace" "CFBundleIdentifier local.purrpace"; do plutil -replace "${kv%% *}" -string "${kv#* }" "$I"; done
plutil -replace LSUIElement -bool true "$I"
codesign --force --deep -s - "$N"
osascript -e 'if application id "local.purrpace" is running then tell application id "local.purrpace" to quit' 2>/dev/null || true
mkdir -p "$HOME/Applications"; D="$HOME/Applications/PurrPace.app"
sleep 1; rm -rf "$D"; mv "$N" "$D"; echo "installed: $D"
