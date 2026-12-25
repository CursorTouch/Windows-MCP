"""Keep the PC awake while tools are in use.

Windows turns the display off and goes to sleep after some minutes without mouse or
keyboard input. Clicks and keys from the server count as input, but a call that only reads
or runs something does not, however long it takes, and a remote client cannot reach a PC
that is asleep (#408).
"""

import asyncio
import contextvars
import ctypes
import logging
import os
from ctypes import wintypes
from functools import cache
from typing import Any, Callable

from fastmcp.server.middleware import Middleware, MiddlewareContext

logger = logging.getLogger(__name__)

_OFF_VALUES = {"0", "false", "no", "off"}

# How long the PC stays awake after a call, so that it does not fall asleep in a pause between
# two calls. By default, a plugged-in PC with Windows 11 goes to sleep after 5 or 15 minutes.
_MINUTES_AFTER_CALL = 15

_SIMPLE_STRING = 0x1  # POWER_REQUEST_CONTEXT_SIMPLE_STRING
_DISPLAY_REQUIRED = 0  # PowerRequestDisplayRequired
_SYSTEM_REQUIRED = 1  # PowerRequestSystemRequired
_INVALID_HANDLE = ctypes.c_void_p(-1).value


class _ReasonContext(ctypes.Structure):
    """REASON_CONTEXT with a plain text. The other form of its union is longer."""

    _fields_ = [
        ("Version", wintypes.ULONG),
        ("Flags", wintypes.DWORD),
        ("SimpleReasonString", wintypes.LPWSTR),
        ("_unused", ctypes.c_void_p * 2),
    ]


_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_kernel32.PowerCreateRequest.argtypes = [ctypes.POINTER(_ReasonContext)]
_kernel32.PowerCreateRequest.restype = wintypes.HANDLE
_kernel32.PowerSetRequest.argtypes = [wintypes.HANDLE, ctypes.c_int]
_kernel32.PowerClearRequest.argtypes = [wintypes.HANDLE, ctypes.c_int]
_kernel32.CloseHandle.argtypes = [wintypes.HANDLE]


def keep_awake_enabled() -> bool:
    """Return True unless ``WINDOWS_MCP_KEEP_AWAKE`` is ``0``, ``false``, ``no`` or ``off``."""
    return os.getenv("WINDOWS_MCP_KEEP_AWAKE", "").strip().lower() not in _OFF_VALUES


@cache
def _warn(error: int) -> None:
    """Log it for the first call only."""
    logger.warning("The PC can go to sleep while a tool runs: %s", ctypes.WinError(error))


class _PowerRequest:
    """Keeps the PC or its display on until it ends, or until the process does.

    `powercfg /requests` shows the reason below the path of python.exe.
    """

    def __init__(self, reason: str, *kinds: int) -> None:
        self._kinds = kinds
        context = _ReasonContext(0, _SIMPLE_STRING, reason)
        self._handle = _kernel32.PowerCreateRequest(ctypes.byref(context))
        if self._handle == _INVALID_HANDLE:
            # The other functions fail then, and nothing else happens.
            _warn(ctypes.get_last_error())
        for kind in kinds:
            _kernel32.PowerSetRequest(self._handle, kind)

    def end(self) -> None:
        for kind in self._kinds:
            _kernel32.PowerClearRequest(self._handle, kind)
        _kernel32.CloseHandle(self._handle)


class KeepAwake(Middleware):
    """Keep the PC and its display on while a tool call runs, and the PC for a while after it.

    Every call makes new requests, because Windows ends the old ones when somebody puts the PC
    to sleep by hand. They are still listed then, but have no effect (microsoft/PowerToys#44286).
    """

    def __init__(self) -> None:
        self._after_call: _PowerRequest | None = None
        self._timer: asyncio.TimerHandle | None = None

    async def on_call_tool(self, context: MiddlewareContext, call_next: Callable) -> Any:
        # The display too: a PC with Modern Standby starts to go to sleep when it turns off.
        during_call = _PowerRequest(
            "A Windows-MCP tool is running", _SYSTEM_REQUIRED, _DISPLAY_REQUIRED
        )
        try:
            return await call_next(context)
        finally:
            # This one has to start before the others end. Windows 11 counts from the last mouse
            # or keyboard input and can sleep as soon as the last request ends, and
            # SetThreadExecutionState(ES_SYSTEM_REQUIRED) has no effect there (Microsoft Q&A,
            # question 999348).
            after_call = _PowerRequest(
                f"A Windows-MCP tool ran in the last {_MINUTES_AFTER_CALL} minutes",
                _SYSTEM_REQUIRED,
            )
            # The display's timer starts again now. A display that is already off stays off.
            during_call.end()
            self.release()
            self._after_call = after_call
            self._timer = asyncio.get_running_loop().call_later(
                _MINUTES_AFTER_CALL * 60,
                self.release,
                # The current context would keep the whole tool call in memory until then.
                context=contextvars.Context(),
            )

    def release(self) -> None:
        """End the request that goes on after the last call."""
        if self._after_call:
            self._timer.cancel()
            self._after_call.end()
            self._after_call = None
