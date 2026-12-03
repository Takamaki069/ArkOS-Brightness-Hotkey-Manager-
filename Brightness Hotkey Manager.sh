#!/bin/bash

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
MANAGER="$SCRIPT_DIR/BrightnessHotkeyManager/manager.py"
LOG="$SCRIPT_DIR/brightness_manager_debug.log"

{
    echo "=== Brightness Hotkey Manager Diagnostics ==="
    echo "Date: $(date)"
    echo "Script directory: $SCRIPT_DIR"
    echo "Manager: $MANAGER"

    echo ""
    echo "=== Python ==="
    command -v python3
    python3 --version

    echo ""
    echo "=== Required Python modules ==="
    python3 -c "import curses, select, struct; print('Modules OK')"

    echo ""
    echo "=== Configuration ==="

    if [ -f /home/ark/ogage.conf ]; then
        echo "OGAGE configuration found."
    else
        echo "OGAGE configuration NOT found."
    fi

    echo ""
    echo "=== Manager file ==="

    if [ -f "$MANAGER" ]; then
        echo "Manager found."
    else
        echo "Manager NOT found."
    fi

    echo ""
    echo "=== Terminal ==="
    echo "TERM=$TERM"
    if [ -t 0 ]; then
        echo "Interactive input available."
    else
        echo "No interactive input terminal."
    fi

    echo ""
    echo "=== Starting application ==="

    export TERM="${TERM:-xterm}"

    python3 -u "$MANAGER"

    echo ""
    echo "Application exit code: $?"

    echo ""
    echo "=== Diagnostics finished ==="

} > "$LOG" 2>&1