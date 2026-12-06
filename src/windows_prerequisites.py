"""Read Windows setup prerequisites without opening a physical MIDI port."""

import ctypes
from ctypes import wintypes as w
import os
from pathlib import Path
import re
import tempfile

from serato_connection import find_serato


SERATO_URL = "https://serato.com/dj/pro/downloads"
HERCULES_URL = "https://support.hercules.com/en/product/djcontrolinpulse500-en/"
CONTROLLER_NAME = re.compile(r"inpulse\s*500", re.IGNORECASE)


class MidiOutCaps(ctypes.Structure):
    _fields_ = [
        ("manufacturer", w.WORD), ("product", w.WORD), ("version", w.DWORD),
        ("name", w.WCHAR * 32), ("technology", w.WORD), ("voices", w.WORD),
        ("notes", w.WORD), ("channel_mask", w.WORD), ("support", w.DWORD),
    ]


def controller_detected():
    winmm = ctypes.WinDLL("winmm")
    caps = MidiOutCaps()
    winmm.midiOutGetDevCapsW.argtypes = [ctypes.c_size_t, ctypes.POINTER(MidiOutCaps), w.UINT]
    winmm.midiOutGetNumDevs.restype = w.UINT
    for index in range(winmm.midiOutGetNumDevs()):
        if winmm.midiOutGetDevCapsW(index, ctypes.byref(caps), ctypes.sizeof(caps)) == 0:
            if CONTROLLER_NAME.search(caps.name):
                return True
    return False


def hercules_driver_installed():
    import winreg

    access = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\ASIO\DJControl Inpulse 500 ASIO",
                            0, access) as key:
            driver_id, _ = winreg.QueryValueEx(key, "CLSID")
        if not isinstance(driver_id, str) or not driver_id:
            return False
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            rf"SOFTWARE\Classes\CLSID\{driver_id}\InprocServer32", 0, access) as key:
            driver, _ = winreg.QueryValueEx(key, "")
        if not isinstance(driver, str) or not driver:
            return False
        path = Path(os.path.expandvars(driver.strip('"')))
        return path.is_absolute() and path.is_file()
    except OSError:
        return False


def setup_status(executable, state):
    # A running Serato is usable even if it was started from a custom location.
    serato_ready = bool(find_serato(executable)) or state.serato_running
    return serato_ready, hercules_driver_installed(), controller_detected()


def check_settings_writable(directory):
    # Use the same directory as the atomic profile writer. Leave existing files untouched.
    with tempfile.NamedTemporaryFile(dir=directory, prefix=".write-check-") as probe:
        probe.write(b"ok")
        probe.flush()
    for name in ("profiles.json", "window.ini"):
        path = directory / name
        if path.exists():
            with path.open("r+b"):
                pass
