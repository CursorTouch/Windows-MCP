"""Interactive-session state and actions: lock and minimize-all.

Locking is ``LockWorkStation``; the minimize is the shell's own ``MinimizeAll``,
so it behaves like "show desktop" rather than walking every window by hand.
Session state comes from the WTS API and the name of the current input desktop,
the same pair the control layer uses to decide whether a desktop is interactive.
"""

from __future__ import annotations

import ctypes
from ctypes import POINTER, byref, wintypes
from dataclasses import dataclass

_DWORD = wintypes.DWORD

_WTS_CURRENT_SESSION = 0xFFFFFFFF
_WTS_CONNECT_STATE = 8
_WTS_DOMAIN_NAME = 7
_WTS_USER_NAME = 5

_DESKTOP_READOBJECTS = 0x0001
_UOI_NAME = 2

CONNECT_STATES = {
    0: "active",
    1: "connected",
    2: "connect query",
    3: "shadow",
    4: "disconnected",
    5: "idle",
    6: "listen",
    7: "reset",
    8: "down",
    9: "initializing",
}


class SessionError(RuntimeError):
    """A session action failed. ``code`` is the Win32 error."""

    def __init__(self, message: str, code: int | None = None) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class SessionStatus:
    session_id: int
    user: str
    connect_state: int
    desktop: str

    @property
    def interactive(self) -> bool:
        return self.desktop.casefold() == "default"

    @property
    def state(self) -> str:
        return CONNECT_STATES.get(self.connect_state, f"state {self.connect_state}")


_libs: dict[str, ctypes.WinDLL] = {}


def _lib(name: str) -> ctypes.WinDLL:
    if name not in _libs:
        _libs[name] = ctypes.WinDLL(name, use_last_error=True)
    return _libs[name]


def _error_text(code: int) -> str:
    try:
        return ctypes.FormatError(code).strip()
    except Exception:  # pragma: no cover - defensive
        return f"error {code}"


def _session_id() -> int:
    kernel32 = _lib("kernel32")
    session = _DWORD(0)
    if not kernel32.ProcessIdToSessionId(kernel32.GetCurrentProcessId(), byref(session)):
        return -1
    return int(session.value)


def _query(info_class: int) -> str:
    wts = _lib("wtsapi32")
    buffer = ctypes.c_void_p()
    length = _DWORD(0)
    if not wts.WTSQuerySessionInformationW(
        None, _WTS_CURRENT_SESSION, info_class, byref(buffer), byref(length)
    ):
        return ""
    try:
        return ctypes.wstring_at(buffer) or ""
    finally:
        wts.WTSFreeMemory(buffer)


def _connect_state() -> int:
    wts = _lib("wtsapi32")
    buffer = ctypes.c_void_p()
    length = _DWORD(0)
    if not wts.WTSQuerySessionInformationW(
        None, _WTS_CURRENT_SESSION, _WTS_CONNECT_STATE, byref(buffer), byref(length)
    ):
        return -1
    try:
        return int(ctypes.cast(buffer, POINTER(ctypes.c_int)).contents.value)
    finally:
        wts.WTSFreeMemory(buffer)


def _input_desktop() -> str:
    """The desktop currently receiving input: Default, Winlogon (lock/UAC), ..."""
    user32 = _lib("user32")
    desktop = user32.OpenInputDesktop(0, False, _DESKTOP_READOBJECTS)
    if not desktop:
        return ""
    try:
        name = ctypes.create_unicode_buffer(256)
        needed = _DWORD(0)
        if not user32.GetUserObjectInformationW(
            desktop, _UOI_NAME, name, ctypes.sizeof(name), byref(needed)
        ):
            return ""
        return name.value
    finally:
        user32.CloseDesktop(desktop)


def status() -> SessionStatus:
    domain = _query(_WTS_DOMAIN_NAME)
    user = _query(_WTS_USER_NAME)
    if domain and user:
        user = f"{domain}\\{user}"
    return SessionStatus(
        session_id=_session_id(),
        user=user,
        connect_state=_connect_state(),
        desktop=_input_desktop(),
    )


def lock_screen() -> None:
    user32 = _lib("user32")
    if not user32.LockWorkStation():
        code = ctypes.get_last_error()
        raise SessionError(f"Could not lock the workstation: {_error_text(code)}", code)


_SW_MINIMIZE = 6
_GWL_EXSTYLE = -20
_WS_EX_TOOLWINDOW = 0x80


def minimize_all() -> int:
    """Minimize every titled, visible top-level window and return how many.

    EnumWindows rather than the shell's MinimizeAll: the server calls this from a
    worker thread, where Shell.Application is not a usable dispatch object
    (a COM apartment issue), and ShowWindow has no such dependency. Elevated
    windows cannot be minimized from a medium-integrity process by either route.
    """
    user32 = _lib("user32")
    count = 0

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, _lparam):
        nonlocal count
        if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return True
        if not user32.GetWindowTextLengthW(hwnd):
            return True
        if user32.GetWindowLongW(hwnd, _GWL_EXSTYLE) & _WS_EX_TOOLWINDOW:
            return True
        if user32.ShowWindow(hwnd, _SW_MINIMIZE):
            count += 1
        return True

    user32.EnumWindows(callback, 0)
    return count
