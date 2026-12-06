"""Find Windows processes in the application's logon session."""

import ctypes
from ctypes import wintypes as w
import os


class ProcessInfo(ctypes.Structure):
    _fields_ = [("session", w.DWORD), ("pid", w.DWORD), ("name", w.LPWSTR), ("sid", ctypes.c_void_p)]


def session_pids(executable, *, same_user=False):
    session = w.DWORD()
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.ProcessIdToSessionId.argtypes = [w.DWORD, ctypes.POINTER(w.DWORD)]
    if not kernel.ProcessIdToSessionId(os.getpid(), ctypes.byref(session)):
        raise ctypes.WinError(ctypes.get_last_error())
    wts = ctypes.WinDLL("wtsapi32", use_last_error=True)
    processes = ctypes.POINTER(ProcessInfo)()
    count = w.DWORD()
    wts.WTSEnumerateProcessesW.argtypes = [
        w.HANDLE, w.DWORD, w.DWORD, ctypes.POINTER(type(processes)), ctypes.POINTER(w.DWORD),
    ]
    wts.WTSFreeMemory.argtypes = [ctypes.c_void_p]
    wts.WTSFreeMemory.restype = None
    if not wts.WTSEnumerateProcessesW(None, 0, 1, ctypes.byref(processes), ctypes.byref(count)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        name = executable.casefold()
        matches = [p for p in processes[:count.value] if p.session == session.value and p.name and p.name.casefold() == name]
        if same_user:
            sid = next((p.sid for p in processes[:count.value] if p.pid == os.getpid()), None)
            if not sid:
                raise OSError("Could not identify the current Windows user.")
            equal_sid = ctypes.WinDLL("advapi32").EqualSid
            equal_sid.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
            matches = [p for p in matches if p.sid and equal_sid(sid, p.sid)]
        return [p.pid for p in matches]
    finally:
        wts.WTSFreeMemory(processes)
