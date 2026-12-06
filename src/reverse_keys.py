"""Send the documented Serato keyboard shortcut only while Serato is foreground."""
import ctypes as c
from ctypes import wintypes as w

ULONG_PTR=c.c_size_t
class MOUSEINPUT(c.Structure):
    _fields_=[('dx',w.LONG),('dy',w.LONG),('mouseData',w.DWORD),('dwFlags',w.DWORD),('time',w.DWORD),('dwExtraInfo',ULONG_PTR)]
class KEYBDINPUT(c.Structure):
    _fields_=[('wVk',w.WORD),('wScan',w.WORD),('dwFlags',w.DWORD),('time',w.DWORD),('dwExtraInfo',ULONG_PTR)]
class HARDWAREINPUT(c.Structure):
    _fields_=[('uMsg',w.DWORD),('wParamL',w.WORD),('wParamH',w.WORD)]
class INPUTUNION(c.Union):
    _fields_=[('mi',MOUSEINPUT),('ki',KEYBDINPUT),('hi',HARDWAREINPUT)]
class INPUT(c.Structure):
    _fields_=[('type',w.DWORD),('u',INPUTUNION)]

def reverse(pid,deck):
    if deck not in (1,2): raise ValueError('Deck')
    u=c.WinDLL('user32',use_last_error=True)
    u.GetForegroundWindow.argtypes=[];u.GetForegroundWindow.restype=w.HWND
    u.GetWindowThreadProcessId.argtypes=[w.HWND,c.POINTER(w.DWORD)];u.GetWindowThreadProcessId.restype=w.DWORD
    u.GetAsyncKeyState.argtypes=[c.c_int];u.GetAsyncKeyState.restype=c.c_short
    u.GetKeyState.argtypes=[c.c_int];u.GetKeyState.restype=c.c_short
    u.SendInput.argtypes=[w.UINT,c.POINTER(INPUT),c.c_int];u.SendInput.restype=w.UINT
    def foreground_matches():
        owner=w.DWORD(); hwnd=u.GetForegroundWindow()
        return bool(hwnd and u.GetWindowThreadProcessId(hwnd,c.byref(owner)) and owner.value==pid)
    if not foreground_matches(): return 'Reverse skipped. Bring Serato to the foreground.'
    vk=0x51 if deck==1 else 0x41
    if any(u.GetAsyncKeyState(k)&0x8000 for k in (0x10,0x11,0x12,0x5b,0x5c,vk)) or u.GetKeyState(0x14)&1:
        return 'Reverse skipped. Release modifier and shortcut keys and turn off Caps Lock.'
    keys=(INPUT*2)()
    for i,flags in enumerate((0,2)):
        keys[i].type=1;keys[i].u.ki=KEYBDINPUT(vk,0,flags,0,0)
    if not foreground_matches(): return 'Reverse skipped. Serato lost focus.'
    sent=u.SendInput(2,keys,c.sizeof(INPUT))
    if sent!=2:
        if sent==1: u.SendInput(1,c.byref(keys[1]),c.sizeof(INPUT))
        raise OSError(c.get_last_error(), f'Could not send both shortcut events ({sent}/2). Check app permissions.')
    return f'Verify reverse playback in Serato after sending {chr(vk)}.'
