#!/usr/bin/env python3

import curses
import glob
import os
import shutil
import struct
import sys
import tempfile
import time
import select

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

CONFIG = "/home/ark/ogage.conf"

BACKUP = "/home/ark/ogage.conf.brightness-manager-backup"

MODES = [
    (
        "Stock FN + D-pad",
        "BTN_MODE",
        "BTN_DPAD_UP",
        "BTN_DPAD_DOWN"
    ),
    (
        "Select + Volume buttons",
        "BTN_TRIGGER_HAPPY1",
        "KEY_VOLUMEUP",
        "KEY_VOLUMEDOWN"
    ),
    (
        "R3 + D-pad",
        "BTN_THUMBR",
        "BTN_DPAD_UP",
        "BTN_DPAD_DOWN"
    ),
    (
        "Disabled",
        "BTN_TRIGGER_HAPPY32",
        "BTN_DPAD_UP",
        "BTN_DPAD_DOWN"
    )
]

# --------------------------------------------------
# LINUX CONTROLLER INPUT CODES
# --------------------------------------------------

EV_KEY = 1

KEY_UP = 0x220
KEY_DOWN = 0x221

BTN_A = 0x131
BTN_B = 0x130

BTN_START = 0x2C1

EVENT_STRUCT = struct.Struct("@llHHi")


# --------------------------------------------------
# CONFIGURATION MANAGEMENT
# --------------------------------------------------

def read_config():

    with open(CONFIG, "r") as file:
        return file.read()


def get_current_mode(contents):

    values = {}

    for line in contents.splitlines():

        line = line.strip()

        if not line or line.startswith("#"):
            continue

        if "=" not in line:
            continue

        key, value = line.split("=", 1)

        values[key.strip()] = value.strip()

    for index, mode in enumerate(MODES):

        if (
            values.get("HOTKEY"),
            values.get("BRIGHT_UP"),
            values.get("BRIGHT_DOWN")
        ) == mode[1:]:

            return index

    return None


def save_mode(mode):

    if not os.path.isfile(CONFIG):
        raise RuntimeError("OGAGE configuration not found!")

    original = read_config()

    # Preserve the original configuration.
    if not os.path.exists(BACKUP):
        shutil.copy2(CONFIG, BACKUP)

    replacements = {
        "HOTKEY": mode[1],
        "BRIGHT_UP": mode[2],
        "BRIGHT_DOWN": mode[3]
    }

    output = []
    found = set()

    for line in original.splitlines():

        stripped = line.strip()

        if (
            stripped
            and not stripped.startswith("#")
            and "=" in stripped
        ):

            key = stripped.split("=", 1)[0].strip()

            if key in replacements:

                output.append(
                    f"{key}={replacements[key]}"
                )

                found.add(key)
                continue

        output.append(line)

    for key, value in replacements.items():

        if key not in found:
            output.append(f"{key}={value}")

    # Write safely without risking a partially written config.
    directory = os.path.dirname(CONFIG)

    fd, temporary = tempfile.mkstemp(
        prefix="ogage_",
        dir=directory
    )

    try:

        with os.fdopen(fd, "w") as file:
            file.write("\n".join(output) + "\n")

        shutil.copystat(CONFIG, temporary)

        os.replace(temporary, CONFIG)

    except Exception:

        if os.path.exists(temporary):
            os.remove(temporary)

        raise


def restore_backup():

    if not os.path.isfile(BACKUP):
        raise RuntimeError("No original backup exists!")

    shutil.copy2(BACKUP, CONFIG)


# --------------------------------------------------
# CONTROLLER INPUT
# --------------------------------------------------

def open_controllers():

    devices = []

    for path in glob.glob("/dev/input/event*"):

        try:

            fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)

            devices.append(fd)

        except OSError:
            pass

    return devices


def get_controller_input(devices):

    if not devices:
        return None

    try:

        ready, _, _ = select.select(
            devices, [], [], 0
        )

    except (OSError, ValueError):

        return None

    for fd in ready:

        try:

            data = os.read(
                fd,
                EVENT_STRUCT.size * 16
            )

        except OSError:
            continue

        for offset in range(
            0,
            len(data) - EVENT_STRUCT.size + 1,
            EVENT_STRUCT.size
        ):

            _, _, event_type, code, value = (
                EVENT_STRUCT.unpack_from(data, offset)
            )

            if event_type != EV_KEY or value != 1:
                continue

            if code == KEY_UP:
                return "up"

            if code == KEY_DOWN:
                return "down"

            if code == BTN_A:
                return "select"

            if code == BTN_B:
                return "back"

            if code == BTN_START:
                return "restore"

    return None


# --------------------------------------------------
# MENU DISPLAY
# --------------------------------------------------

def draw_menu(
    screen,
    selected,
    current,
    message
):

    screen.erase()

    height, width = screen.getmaxyx()

    def write(y, x, text, attribute=0):

        if y >= height or x >= width:
            return

        try:

            screen.addnstr(
                y,
                x,
                text,
                width - x - 1,
                attribute
            )

        except curses.error:
            pass

    write(
        0, 2,
        "BRIGHTNESS HOTKEY MANAGER",
        curses.A_BOLD
    )

    write(
        1, 2,
        "ArkOS / R36S - OGAGE",
        curses.A_DIM
    )

    write(
        3, 2,
        "Select your brightness shortcut:",
        curses.A_BOLD
    )

    for index, mode in enumerate(MODES):

        y = 5 + index * 2

        prefix = " > " if index == selected else "   "

        attribute = (
            curses.A_REVERSE
            if index == selected
            else curses.A_NORMAL
        )

        label = mode[0]

        if current == index:
            label += " [CURRENT]"

        write(
            y,
            3,
            prefix + label,
            attribute
        )

    write(
        14, 2,
        "A: Apply       B: Exit"
    )

    write(
        15, 2,
        "START: Restore original configuration"
    )

    current_name = (
        MODES[current][0]
        if current is not None
        else "Custom / Unknown"
    )

    write(
        17, 2,
        "Current mode: " + current_name
    )

    write(
        19, 2,
        message,
        curses.A_BOLD
    )

    write(
        21, 2,
        "Changes require a reboot to activate."
    )

    screen.refresh()


# --------------------------------------------------
# MAIN MENU
# --------------------------------------------------

def menu(screen):

    curses.curs_set(0)

    screen.nodelay(True)
    screen.keypad(True)

    devices = open_controllers()

    selected = 0
    message = "Ready."

    try:

        current = get_current_mode(read_config())

        if current is not None:
            selected = current

    except Exception as error:

        current = None
        message = str(error)

    last_action = 0

    while True:

        draw_menu(
            screen,
            selected,
            current,
            message
        )

        action = get_controller_input(devices)

        key = screen.getch()

        if key in (curses.KEY_UP, ord("w")):
            action = "up"

        elif key in (curses.KEY_DOWN, ord("s")):
            action = "down"

        elif key in (10, 13, ord(" "), ord("a")):
            action = "select"

        elif key in (27, ord("q")):
            action = "back"

        elif key in (ord("r"),):
            action = "restore"

        now = time.monotonic()

        if action and now - last_action > 0.16:

            last_action = now

            if action == "up":

                selected = (
                    selected - 1
                ) % len(MODES)

            elif action == "down":

                selected = (
                    selected + 1
                ) % len(MODES)

            elif action == "select":

                try:

                    save_mode(MODES[selected])

                    current = selected

                    message = (
                        "Saved! Reboot to activate."
                    )

                except Exception as error:

                    message = f"Save failed: {error}"

            elif action == "restore":

                try:

                    restore_backup()

                    current = get_current_mode(
                        read_config()
                    )

                    message = (
                        "Original configuration restored!"
                    )

                except Exception as error:

                    message = f"Restore failed: {error}"

            elif action == "back":

                break

        time.sleep(0.025)

    for fd in devices:

        try:
            os.close(fd)

        except OSError:
            pass


# --------------------------------------------------
# PROGRAM ENTRY
# --------------------------------------------------

def main():

    if not os.path.isfile(CONFIG):

        print("OGAGE configuration not found:")
        print(CONFIG)

        input("Press Enter to exit.")

        return

    try:

        curses.wrapper(menu)

    except Exception as error:

        print("Brightness Manager Error:")
        print(error)

        input("Press Enter to exit.")


if __name__ == "__main__":

    main()