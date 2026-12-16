#!/bin/bash
# Desinstala el LaunchAgent local.whisper.input.
set -euo pipefail
LABEL="local.whisper.input"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
rm -f "$PLIST"
echo "Desinstalado: $LABEL"
