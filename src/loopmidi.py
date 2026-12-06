"""Discover and open the separately installed loopMIDI application on Windows."""

import ctypes
from ctypes import wintypes as w
import os
from pathlib import Path
import subprocess
from time import monotonic, sleep

from serato_connection import external_dll_search
from windows_processes import session_pids


DOWNLOAD_URL = "https://www.tobias-erichsen.de/software/loopmidi.html"
EXE_NAME = "loopMIDI.exe"
MAIN_WINDOW_CLASS = "TloopMIDIForm"
# The loopMIDI executable's component ID in the 1.0.16.27 Windows Installer package.
EXE_COMPONENT = "{F9BF43B2-0CAE-56C9-AECA-BD30FEFAC385}"
REGISTRY = r"Software\Microsoft\Windows\CurrentVersion"


def registry_value(key, name):
    import winreg

    try:
        return winreg.QueryValueEx(key, name)[0]
    except OSError:
        return ""


def msi_executable(product):
    component_path = ctypes.WinDLL("msi").MsiGetComponentPathW
    component_path.argtypes = [w.LPCWSTR, w.LPCWSTR, w.LPWSTR, ctypes.POINTER(w.DWORD)]
    component_path.restype = ctypes.c_int
    path = ctypes.create_unicode_buffer(32768)
    size = w.DWORD(len(path))
    if component_path(product, EXE_COMPONENT, path, ctypes.byref(size)) == 3:  # INSTALLSTATE_LOCAL
        return checked_executable(path.value)
    return None


def checked_executable(value):
    if isinstance(value, str) and value:
        path = Path(os.path.expandvars(value.strip('"')))
        if path.is_absolute() and path.name.casefold() == EXE_NAME.casefold() and path.is_file():
            return path
    return None


def find_installation():
    """Return whether Windows lists loopMIDI and the registered executable, if found."""
    import winreg

    installed = False
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            access = winreg.KEY_READ | view
            try:
                with winreg.OpenKey(hive, REGISTRY + rf"\App Paths\{EXE_NAME}", 0, access) as key:
                    path = checked_executable(registry_value(key, ""))
                    if path is not None:
                        return True, path
            except OSError:
                pass
            try:
                with winreg.OpenKey(hive, REGISTRY + r"\Uninstall", 0, access) as uninstall:
                    for index in range(winreg.QueryInfoKey(uninstall)[0]):
                        product = winreg.EnumKey(uninstall, index)
                        try:
                            with winreg.OpenKey(uninstall, product, 0, access) as key:
                                if str(registry_value(key, "DisplayName")).casefold() != "loopmidi":
                                    continue
                                installed = True
                                folder = registry_value(key, "InstallLocation")
                                path = (checked_executable(str(Path(folder) / EXE_NAME))
                                        if isinstance(folder, str) and folder else None)
                                if not path and registry_value(key, "WindowsInstaller") == 1:
                                    path = msi_executable(product)
                                if path:
                                    return True, path
                        except OSError:
                            continue
            except OSError:
                continue
    return installed, None


def running_pid():
    """Find loopMIDI in this logon session, independently of the Serato connection."""
    return next(iter(session_pids(EXE_NAME)), None)


def window_api():
    user32 = ctypes.WinDLL("user32")
    callback = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    user32.EnumWindows.argtypes = [callback, w.LPARAM]
    user32.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
    user32.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
    user32.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
    user32.IsIconic.argtypes = user32.IsWindowVisible.argtypes = [w.HWND]
    user32.ShowWindowAsync.argtypes = [w.HWND, ctypes.c_int]
    user32.SetForegroundWindow.argtypes = [w.HWND]
    user32.GetForegroundWindow.restype = w.HWND
    user32.FlashWindow.argtypes = [w.HWND, w.BOOL]
    user32.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
    return user32, callback


def owns_window(user32, hwnd, pid):
    owner = w.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
    return owner.value == pid


def main_window_for(user32, callback, pid):
    main_window = None
    titled_window = None

    @callback
    def collect(hwnd, _):
        nonlocal main_window, titled_window
        if not owns_window(user32, hwnd, pid):
            return True
        name = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(hwnd, name, len(name))
        if name.value == MAIN_WINDOW_CLASS:
            main_window = hwnd
            return False
        if titled_window is None and name.value != "#32770":
            user32.GetWindowTextW(hwnd, name, len(name))
            if name.value.casefold().startswith("loopmidi"):
                titled_window = hwnd
        return True

    user32.EnumWindows(collect, 0)
    return main_window or titled_window


def show_window(pid):
    user32, callback = window_api()
    hwnd = main_window_for(user32, callback, pid)
    if hwnd is None or not owns_window(user32, hwnd, pid):
        return "pending"

    if user32.IsIconic(hwnd):
        if not user32.ShowWindowAsync(hwnd, 9):  # SW_RESTORE
            return "pending"
    elif not user32.IsWindowVisible(hwnd):
        if not user32.ShowWindowAsync(hwnd, 5):  # SW_SHOW
            return "pending"
    # Wait for the other process to handle the show request before trying to activate it.
    deadline = monotonic() + 0.15
    while not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
        if monotonic() >= deadline:
            return "pending"
        sleep(0.01)
    if not owns_window(user32, hwnd, pid):
        return "pending"
    if user32.SetForegroundWindow(hwnd) or user32.GetForegroundWindow() == hwnd:
        return "visible"
    user32.FlashWindow(hwnd, True)
    return "attention"


class LoopMidiProcess:
    """Keep the original process handle so PID reuse cannot redirect termination."""

    def __init__(self, pid, executable):
        self.pid = pid
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel = self.kernel
        kernel.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        kernel.OpenProcess.restype = w.HANDLE
        kernel.QueryFullProcessImageNameW.argtypes = [w.HANDLE, w.DWORD, w.LPWSTR, ctypes.POINTER(w.DWORD)]
        kernel.CloseHandle.argtypes = [w.HANDLE]
        kernel.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
        kernel.WaitForSingleObject.restype = w.DWORD
        kernel.TerminateProcess.argtypes = [w.HANDLE, w.UINT]
        # SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_TERMINATE
        self.handle = kernel.OpenProcess(0x00101001, False, pid)
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            buffer = ctypes.create_unicode_buffer(32768)
            length = w.DWORD(len(buffer))
            if not kernel.QueryFullProcessImageNameW(self.handle, 0, buffer, ctypes.byref(length)):
                raise ctypes.WinError(ctypes.get_last_error())
            if Path(buffer.value).resolve() != executable.resolve() or session_pids(EXE_NAME, same_user=True) != [pid]:
                raise OSError("The running process could not be matched to the installed loopMIDI in this session.")
        except OSError:
            self.close()
            raise

    def exited(self):
        result = self.kernel.WaitForSingleObject(self.handle, 0)
        if result == 0xFFFFFFFF:
            raise ctypes.WinError(ctypes.get_last_error())
        return result == 0

    def request_close(self):
        user32, callback = window_api()
        hwnd = main_window_for(user32, callback, self.pid)
        if hwnd is not None and not self.exited() and owns_window(user32, hwnd, self.pid):
            user32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE

    def terminate(self):
        if not self.exited() and not self.kernel.TerminateProcess(self.handle, 1) and not self.exited():
            raise ctypes.WinError(ctypes.get_last_error())

    def close(self):
        self.kernel.CloseHandle(self.handle)


class LoopMidi:
    def __init__(self):
        self.installed = None
        self.executable = None
        self.child = None

    def discover(self):
        self.installed, self.executable = find_installation()

    def pid(self):
        if self.child is not None and self.child.poll() is None:
            return self.child.pid
        return running_pid()

    def open(self, *, minimized):
        pid = self.pid()
        if pid is not None:
            return minimized or show_window(pid)
        if self.executable is None:
            return False
        startup = subprocess.STARTUPINFO()
        startup.dwFlags = subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 7 if minimized else 1  # SW_SHOWMINNOACTIVE or SW_SHOWNORMAL
        with external_dll_search():
            self.child = subprocess.Popen([str(self.executable)], cwd=self.executable.parent, startupinfo=startup)
        return True if minimized else "pending"

    def reveal(self):
        pid = self.pid()
        return "pending" if pid is None else show_window(pid)

    def prepare_stop(self):
        pids = session_pids(EXE_NAME, same_user=True)
        if not pids:
            raise OSError("No running loopMIDI process belongs to the current Windows user.")
        if len(pids) != 1 or self.executable is None:
            raise OSError("Expected one running instance from the installed loopMIDI in this session.")
        return LoopMidiProcess(pids[0], self.executable)
