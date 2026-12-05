#!/bin/bash
launchctl unload "$HOME/Library/LaunchAgents/com.adb.blog-uploader.plist" 2>/dev/null
mv "$HOME/Library/LaunchAgents/com.adb.blog-uploader.plist" "$HOME/.Trash/" 2>/dev/null
security delete-generic-password -s adb-wp-uploader >/dev/null 2>&1
echo "Uploader stopped and password removed. ~/ADBBlogUploader is left in place."
