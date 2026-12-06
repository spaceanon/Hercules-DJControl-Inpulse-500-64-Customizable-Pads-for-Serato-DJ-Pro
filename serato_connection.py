"""Discover Serato and install the existing MIDI filter before resuming a new process."""

from contextlib import contextmanager
import logging
import os
from pathlib import Path
import sys
from threading import Timer

from windows_processes import session_pids


ROOT = Path(__file__).resolve().parent
EXE_NAME = "Serato DJ Pro.exe"
START_TIMEOUT = 15
CLEANUP_TIMEOUT = 3
LOG = logging.getLogger("inpulse")


@contextmanager
def frida_deadline(seconds):
    import frida

    with frida.Cancellable() as cancellation:
        timer = Timer(seconds, cancellation.cancel)
        timer.start()
        try:
            yield
        except frida.OperationCancelledError as error:
            raise TimeoutError(f"Timed out after {seconds:g} seconds.") from error
        finally:
            timer.cancel()


def find_serato(selected=""):
    if selected:
        candidates = [Path(selected)]
    else:
        candidates = [
            Path(os.environ[key]) / "Serato" / "Serato DJ Pro" / EXE_NAME
            for key in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)")
            if os.environ.get(key)
        ]
    for candidate in candidates:
        if candidate.name.casefold() == EXE_NAME.casefold() and candidate.is_file():
            return candidate.resolve()
    return None


def running_serato():
    return session_pids(EXE_NAME)


def request_serato_close(pid):
    """Ask the visible Serato main window to close through its normal exit path."""
    import ctypes
    from ctypes import wintypes as w

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    window_callback = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    user32.EnumWindows.argtypes = [window_callback, w.LPARAM]
    user32.EnumWindows.restype = w.BOOL
    user32.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
    user32.GetWindowThreadProcessId.restype = w.DWORD
    user32.IsWindowVisible.argtypes = [w.HWND]
    user32.IsWindowVisible.restype = w.BOOL
    user32.GetWindow.argtypes = [w.HWND, w.UINT]
    user32.GetWindow.restype = w.HWND
    user32.GetWindowTextLengthW.argtypes = [w.HWND]
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
    user32.PostMessageW.restype = w.BOOL
    windows = []

    @window_callback
    def collect(hwnd, _):
        owner = w.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if (owner.value == pid and user32.IsWindowVisible(hwnd)
                and not user32.GetWindow(hwnd, 4) and user32.GetWindowTextLengthW(hwnd)):
            windows.append(hwnd)
        return True

    if not user32.EnumWindows(collect, 0):
        raise ctypes.WinError(ctypes.get_last_error())
    if len(windows) != 1:
        raise RuntimeError("Could not identify a single Serato main window.")
    owner = w.DWORD()
    if not user32.GetWindowThreadProcessId(windows[0], ctypes.byref(owner)) or owner.value != pid:
        raise RuntimeError("The Serato window is no longer available.")
    if not user32.PostMessageW(windows[0], 0x0010, 0, 0):  # WM_CLOSE
        raise ctypes.WinError(ctypes.get_last_error())


@contextmanager
def external_dll_search():
    if os.name != "nt" or not getattr(sys, "frozen", False):
        yield
        return

    import ctypes
    from ctypes import wintypes

    # Keep PyInstaller's bundled Qt DLLs out of external programs' search path.
    set_dll_directory = ctypes.WinDLL("kernel32", use_last_error=True).SetDllDirectoryW
    set_dll_directory.argtypes = [wintypes.LPCWSTR]
    set_dll_directory.restype = wintypes.BOOL
    if not set_dll_directory(None):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        yield
    finally:
        set_dll_directory(sys._MEIPASS)


def spawn_serato(device, executable):
    with external_dll_search():
        return device.spawn([str(executable)], cwd=str(executable.parent))


class SeratoConnectionError(RuntimeError):
    def __init__(self, message, pid):
        super().__init__(message)
        self.pid = pid


class SeratoConnection:
    def __init__(self, device, on_message, on_detached):
        self.device = device
        self.on_message = on_message
        self.on_detached = on_detached
        self.pid = None
        self.session = None
        self.script = None
        self.loaded = False

    def connect(self, cfg, executable=None, *, fresh_only=False):
        pids = running_serato()
        if len(pids) > 1:
            raise RuntimeError("More than one Serato instance is running.")
        if pids and fresh_only:
            return False
        if not pids and executable is None:
            return False
        start_mode = "existing process" if pids else "fresh start"
        suspended = None
        phase = "Read MIDI filter scripts"
        try:
            source = "\n".join((ROOT / name).read_text(encoding="utf-8")
                               for name in ("modes.js", "hooks.js"))
            with frida_deadline(START_TIMEOUT):
                if pids:
                    self.pid = pids[0]
                else:
                    phase = "Start Serato process"
                    suspended = spawn_serato(self.device, executable)
                    self.pid = suspended
                phase = "Attach Frida to Serato"
                self.session = self.device.attach(self.pid)
                self.session.on("detached", self.on_detached)
                phase = "Load MIDI filter script"
                self.script = self.session.create_script(source, name="inpulse-filter")
                self.script.on("message", self.on_message)
                self.script.load()
                self.loaded = True
                phase = "Configure MIDI filter"
                self.script.exports_sync.configure(cfg, bool(pids))
                if suspended is not None:
                    phase = "Resume Serato process"
                    self.device.resume(suspended)
                    suspended = None
            return True
        except Exception as error:
            pid = self.pid
            LOG.error("%s failed (%s)", phase, type(error).__name__)
            context = start_mode if pid is None else f"{start_mode}, PID {pid}"
            details = [f"{phase} ({context}): {type(error).__name__}: {error}", *self.close()]
            if suspended is not None:
                try:
                    with frida_deadline(CLEANUP_TIMEOUT):
                        self.device.resume(suspended)
                except Exception as resume_error:
                    LOG.error("Could not resume uninstrumented Serato (%s)", type(resume_error).__name__)
                    details.append(f"Could not resume Serato PID {suspended}: {resume_error}. "
                                   "Check Serato before trying again.")
            raise SeratoConnectionError(" · ".join(details), pid) from error

    @property
    def api(self):
        return self.script.exports_sync

    def close(self):
        errors = []
        if self.script is not None:
            if self.loaded:
                try:
                    with frida_deadline(CLEANUP_TIMEOUT):
                        self.api.cleanup()
                except Exception as exc:
                    LOG.warning("MIDI filter cleanup failed (%s)", type(exc).__name__)
                    errors.append(f"Restore original MIDI controls: {exc}")
            try:
                with frida_deadline(CLEANUP_TIMEOUT):
                    self.script.unload()
            except Exception as exc:
                LOG.warning("MIDI filter unload failed (%s)", type(exc).__name__)
                errors.append(f"Unload MIDI filter script: {exc}")
        if self.session is not None:
            try:
                with frida_deadline(CLEANUP_TIMEOUT):
                    self.session.detach()
            except Exception as exc:
                LOG.warning("Frida detach failed (%s)", type(exc).__name__)
                errors.append(f"Detach Frida from Serato: {exc}")
        self.loaded = False
        self.script = self.session = self.pid = None
        return errors
