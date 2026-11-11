#!/usr/bin/env bash
# Zip each skill for upload at claude.ai > Settings > Capabilities > Skills.
# Output: dist/<skill-name>.zip  (the zip contains the skill folder at its root)
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/validate_skills.py
rm -rf dist && mkdir -p dist
for d in skills/*/; do
  n=$(basename "$d")
  (cd skills && zip -qr "../dist/$n.zip" "$n" -x '*/__pycache__/*' '*.pyc')
  echo "dist/$n.zip"
done
