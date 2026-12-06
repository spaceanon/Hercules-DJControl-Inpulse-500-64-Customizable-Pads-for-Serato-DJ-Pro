"""Manage the per-user Windows startup entry for this application."""

from pathlib import Path
from subprocess import list2cmdline
import sys


RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
ENTRY = "Inpulse Extended"


def launch_command():
    executable = Path(sys.executable).resolve()
    if getattr(sys, "frozen", False):
        if executable.name == "Inpulse Extended Runtime.exe" and executable.parent.name == "_app":
            executable = executable.parent.parent / "Inpulse Extended.exe"
        return list2cmdline([str(executable)])
    pythonw = executable.with_name("pythonw.exe")
    return list2cmdline([str(pythonw if pythonw.is_file() else executable), str(Path(__file__).with_name("app.py").resolve())])


def read_startup_command():
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            value, _ = winreg.QueryValueEx(key, ENTRY)
            return value
    except FileNotFoundError:
        return None


def set_startup_command(command):
    import winreg

    if command is not None:
        # Windows Run accepts command lines of at most 260 characters.
        if len(command) > 260:
            raise OSError("Move Inpulse Extended to a shorter path to use Windows startup.")
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, ENTRY, 0, winreg.REG_SZ, command)
    else:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
                winreg.DeleteValue(key, ENTRY)
        except FileNotFoundError:
            pass
