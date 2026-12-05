#!/bin/bash
# ADB Blog Uploader installer for the Mac mini. Run once:  bash install.sh
set -e
SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/ADBBlogUploader"
LABEL="com.adb.blog-uploader"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"

mkdir -p "$DEST"
cp "$SRC/adb_wp_uploader.py" "$DEST/"
[ -f "$DEST/config.json" ] || cp "$SRC/config.json" "$DEST/"
USER_NAME=$(/usr/bin/python3 -c "import json;print(json.load(open('$DEST/config.json'))['wp_user'])")

echo "Paste the WordPress Application Password for $USER_NAME (typing is hidden), then press Return:"
security add-generic-password -U -s adb-wp-uploader -a "$USER_NAME" -w
echo "Saved to Keychain."

mkdir -p "$HOME/Library/LaunchAgents"
cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array><string>/usr/bin/python3</string><string>$DEST/adb_wp_uploader.py</string></array>
  <key>StartInterval</key><integer>900</integer>
  <key>RunAtLoad</key><true/>
  <key>StandardOutPath</key><string>$DEST/run.log</string>
  <key>StandardErrorPath</key><string>$DEST/run.log</string>
</dict></plist>
PL
launchctl unload "$PLIST" 2>/dev/null || true
launchctl load "$PLIST"

echo "Test run (checks the queue folder and Keychain):"
/usr/bin/python3 "$DEST/adb_wp_uploader.py" --dry-run && echo "Installed. It checks the queue every 15 minutes."
