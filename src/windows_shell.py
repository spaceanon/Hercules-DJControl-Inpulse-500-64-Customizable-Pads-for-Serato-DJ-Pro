"""Windows taskbar identity and registration checks for the Qt tray icon."""

import ctypes
from ctypes import wintypes as w
import sys


APP_USER_MODEL_ID = "InpulseExtended.Desktop"


def set_process_app_id():
    if sys.platform == "win32":
        setter = ctypes.WinDLL("shell32").SetCurrentProcessExplicitAppUserModelID
        setter.argtypes = [w.LPCWSTR]
        setter.restype = w.LONG
        return setter(APP_USER_MODEL_ID) == 0
    return True


def explorer_tray_available():
    find_window = ctypes.WinDLL("user32").FindWindowW
    find_window.argtypes = [w.LPCWSTR, w.LPCWSTR]
    find_window.restype = w.HWND
    return bool(find_window("Shell_TrayWnd", None))


class NotifyIconIdentifier(ctypes.Structure):
    _fields_ = [("size", w.DWORD), ("window", w.HWND), ("icon_id", w.UINT), ("guid", ctypes.c_byte * 16)]


def tray_registered():
    """Check the shell entry without requiring the icon to be outside overflow."""
    user32 = ctypes.WinDLL("user32")
    current_thread = ctypes.WinDLL("kernel32").GetCurrentThreadId
    current_thread.restype = w.DWORD
    query = ctypes.WinDLL("shell32").Shell_NotifyIconGetRect
    query.argtypes = [ctypes.POINTER(NotifyIconIdentifier), ctypes.POINTER(w.RECT)]
    query.restype = w.LONG
    window_text = user32.GetWindowTextW
    window_text.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
    callback = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    user32.EnumThreadWindows.argtypes = [w.DWORD, callback, w.LPARAM]
    title = ctypes.create_unicode_buffer(32)
    registered = False

    @callback
    def find_icon(window, _):
        nonlocal registered
        # Qt 6.8.3 uses this private window and icon ID 0 on the GUI thread.
        if window_text(window, title, len(title)) and title.value == "QTrayIconMessageWindow":
            identifier = NotifyIconIdentifier(ctypes.sizeof(NotifyIconIdentifier), window, 0)
            # S_FALSE on Windows 10 can mean the shell placed the icon in overflow.
            registered = query(ctypes.byref(identifier), ctypes.byref(w.RECT())) >= 0
        return not registered

    user32.EnumThreadWindows(current_thread(), find_icon, 0)
    return registered
