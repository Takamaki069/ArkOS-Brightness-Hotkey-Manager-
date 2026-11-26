#!/bin/bash

# Brightness Hotkey Manager
# ArkOS / R36S

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

MANAGER="$SCRIPT_DIR/BrightnessHotkeyManager/manager.py"

if [ ! -f "$MANAGER" ]; then
    echo "Brightness Hotkey Manager files not found!"
    echo "$MANAGER"
    read -p "Press Enter to exit..."
    exit 1
fi

python3 "$MANAGER"

exit 0