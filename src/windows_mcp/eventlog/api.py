"""Minimal ``wevtapi.dll`` bindings for reading the Windows event log.

The Windows Runtime has no event log API, and ``win32evtlog`` only covers the
legacy ``OpenEventLog`` surface, so this is a hand-rolled ctypes binding like
``windows_mcp.uia``. Everything here is about handles and buffers; turning the
XML into something a model can read belongs to ``service``.
"""

from __future__ import annotations

import ctypes
import re
from collections.abc import Iterator
from ctypes import byref, wintypes
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

_HANDLE = wintypes.HANDLE
_DWORD = wintypes.DWORD

_ERROR_INSUFFICIENT_BUFFER = 122
_ERROR_NO_MORE_ITEMS = 259

_EVT_QUERY_CHANNEL_PATH = 0x1
_EVT_QUERY_REVERSE_DIRECTION = 0x200
_EVT_RENDER_EVENT_XML = 0x1
_EVT_FORMAT_MESSAGE_EVENT = 0x1
_EVT_OPEN_CHANNEL_PATH = 0x1
_EVT_LOG_LAST_WRITE_TIME = 2
_EVT_LOG_NUMBER_OF_LOG_RECORDS = 5

#: The channel that needs an elevated token to read.
PRIVILEGED_CHANNELS = frozenset({"security"})


class EventLogError(RuntimeError):
    """A Windows event log call failed.

    Carries the Win32 error code so the tool can explain the cases a caller can
    act on (access denied on Security, a channel that does not exist).
    """

    def __init__(self, message: str, code: int | None = None) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class EventRaw:
    """One rendered event, before parsing."""

    xml: str
    message: str | None


@dataclass(frozen=True)
class ChannelInfo:
    name: str
    records: int
    last_write: datetime | None


class _VariantValue(ctypes.Union):
    _fields_ = [
        ("BooleanVal", wintypes.BOOL),
        ("ByteVal", ctypes.c_byte),
        ("UInt16Val", ctypes.c_ushort),
        ("UInt32Val", ctypes.c_uint),
        ("UInt64Val", ctypes.c_ulonglong),
        ("FileTimeVal", ctypes.c_ulonglong),
        ("SysTimeVal", ctypes.c_void_p),
        ("GuidVal", ctypes.c_void_p),
        ("StringVal", wintypes.LPWSTR),
        ("AnsiStringVal", ctypes.c_char_p),
        ("BinaryVal", ctypes.c_void_p),
        ("SidVal", ctypes.c_void_p),
    ]


class _Variant(ctypes.Structure):
    _anonymous_ = ("Val",)
    _fields_ = [("Val", _VariantValue), ("Count", _DWORD), ("Type", _DWORD)]


#: Rendered event XML writes attributes with single quotes; accept both.
_PROVIDER_NAME = re.compile(r"<Provider\s+Name=(['\"])(.*?)\1")

_lib: ctypes.WinDLL | None = None


def _api() -> ctypes.WinDLL:
    """Load and type the DLL once. Importing this module does not touch it."""
    global _lib
    if _lib is not None:
        return _lib
    lib = ctypes.WinDLL("wevtapi", use_last_error=True)
    lib.EvtQuery.argtypes = [_HANDLE, wintypes.LPCWSTR, wintypes.LPCWSTR, _DWORD]
    lib.EvtQuery.restype = _HANDLE
    lib.EvtNext.argtypes = [
        _HANDLE,
        _DWORD,
        ctypes.POINTER(_HANDLE),
        _DWORD,
        _DWORD,
        ctypes.POINTER(_DWORD),
    ]
    lib.EvtNext.restype = wintypes.BOOL
    lib.EvtRender.argtypes = [
        _HANDLE,
        _HANDLE,
        _DWORD,
        _DWORD,
        ctypes.c_void_p,
        ctypes.POINTER(_DWORD),
        ctypes.POINTER(_DWORD),
    ]
    lib.EvtRender.restype = wintypes.BOOL
    lib.EvtFormatMessage.argtypes = [
        _HANDLE,
        _HANDLE,
        _DWORD,
        _DWORD,
        ctypes.c_void_p,
        _DWORD,
        _DWORD,
        wintypes.LPWSTR,
        ctypes.POINTER(_DWORD),
    ]
    lib.EvtFormatMessage.restype = wintypes.BOOL
    lib.EvtOpenPublisherMetadata.argtypes = [
        _HANDLE,
        wintypes.LPCWSTR,
        wintypes.LPCWSTR,
        _DWORD,
        _DWORD,
    ]
    lib.EvtOpenPublisherMetadata.restype = _HANDLE
    lib.EvtClose.argtypes = [_HANDLE]
    lib.EvtClose.restype = wintypes.BOOL
    lib.EvtOpenChannelEnum.argtypes = [_HANDLE, _DWORD]
    lib.EvtOpenChannelEnum.restype = _HANDLE
    lib.EvtNextChannelPath.argtypes = [
        _HANDLE,
        _DWORD,
        wintypes.LPWSTR,
        ctypes.POINTER(_DWORD),
    ]
    lib.EvtNextChannelPath.restype = wintypes.BOOL
    lib.EvtOpenPublisherEnum.argtypes = [_HANDLE, _DWORD]
    lib.EvtOpenPublisherEnum.restype = _HANDLE
    lib.EvtNextPublisherId.argtypes = [
        _HANDLE,
        _DWORD,
        wintypes.LPWSTR,
        ctypes.POINTER(_DWORD),
    ]
    lib.EvtNextPublisherId.restype = wintypes.BOOL
    lib.EvtOpenLog.argtypes = [_HANDLE, wintypes.LPCWSTR, _DWORD]
    lib.EvtOpenLog.restype = _HANDLE
    lib.EvtGetLogInfo.argtypes = [
        _HANDLE,
        ctypes.c_int,
        _DWORD,
        ctypes.POINTER(_Variant),
        ctypes.POINTER(_DWORD),
    ]
    lib.EvtGetLogInfo.restype = wintypes.BOOL
    _lib = lib
    return lib


def _error(code: int) -> str:
    try:
        return ctypes.FormatError(code).strip()
    except Exception:  # pragma: no cover - defensive
        return f"error {code}"


def _raise(what: str, code: int | None = None) -> None:
    code = ctypes.get_last_error() if code is None else code
    raise EventLogError(f"{what}: {_error(code)}", code)


def _channel_error(channel: str, code: int | None = None) -> EventLogError:
    """The error for a channel that could not be opened or read.

    Access denied is the one a caller can act on: Security is filtered for a
    normal user, so say which endpoint to use instead of a bare Win32 code.
    """
    code = ctypes.get_last_error() if code is None else code
    if code == 5:
        return EventLogError(
            f"Access denied reading channel '{channel}'. The Security channel needs "
            "an elevated server; use the admin endpoint.",
            5,
        )
    return EventLogError(f"Could not query channel '{channel}': {_error(code)}", code)


def _render_xml(lib: ctypes.WinDLL, handle: int) -> str:
    used = _DWORD(0)
    props = _DWORD(0)
    if not lib.EvtRender(None, handle, _EVT_RENDER_EVENT_XML, 0, None, byref(used), byref(props)):
        code = ctypes.get_last_error()
        if code != _ERROR_INSUFFICIENT_BUFFER:
            _raise("EvtRender", code)
    buffer = ctypes.create_string_buffer(max(used.value, 2))
    if not lib.EvtRender(
        None, handle, _EVT_RENDER_EVENT_XML, len(buffer), buffer, byref(used), byref(props)
    ):
        _raise("EvtRender")
    return buffer.raw[: used.value].decode("utf-16-le", "replace").rstrip("\x00")


def _provider_of(xml: str) -> str:
    match = _PROVIDER_NAME.search(xml)
    return match.group(2) if match else ""


def _publisher(lib: ctypes.WinDLL, cache: dict[str, int], name: str) -> int:
    """Publisher metadata handle for *name*, opened once per query.

    EvtFormatMessage needs it: with NULL metadata many providers answer
    ERROR_EVT_MESSAGE_NOT_FOUND (15027) even though Event Viewer shows text.
    A failed open is cached as 0 so one unknown provider does not cost a call
    per event.
    """
    if not name:
        return 0
    if name not in cache:
        cache[name] = lib.EvtOpenPublisherMetadata(None, name, None, 0, 0) or 0
    return cache[name]


def _format_message(lib: ctypes.WinDLL, handle: int, publisher: int) -> str | None:
    """The localized message, or None when the provider has no message table.

    Third-party providers routinely omit one, and Windows reports that as
    ERROR_EVT_MESSAGE_NOT_FOUND rather than returning empty text.
    """
    if not publisher:
        return None
    size = _DWORD(0)
    ok = lib.EvtFormatMessage(
        publisher, handle, 0, 0, None, _EVT_FORMAT_MESSAGE_EVENT, 0, None, byref(size)
    )
    if not ok:
        code = ctypes.get_last_error()
        if code != _ERROR_INSUFFICIENT_BUFFER:
            return None
    if size.value == 0:
        return None
    buffer = ctypes.create_unicode_buffer(size.value)
    ok = lib.EvtFormatMessage(
        publisher, handle, 0, 0, None, _EVT_FORMAT_MESSAGE_EVENT, size.value, buffer, byref(size)
    )
    text = buffer.value.strip()
    if not text:
        return None
    # An unresolved insert still yields readable text; a hard failure does not.
    if not ok and size.value == 0:
        return None
    return text


def iter_events(channel: str, xpath: str, limit: int) -> Iterator[EventRaw]:
    """Yield at most *limit* events, newest first, as XML plus formatted message."""
    lib = _api()
    result = lib.EvtQuery(
        None, channel, xpath, _EVT_QUERY_CHANNEL_PATH | _EVT_QUERY_REVERSE_DIRECTION
    )
    if not result:
        raise _channel_error(channel)
    publishers: dict[str, int] = {}
    try:
        remaining = limit
        while remaining > 0:
            batch = min(8, remaining)
            handles = (_HANDLE * batch)()
            returned = _DWORD(0)
            if not lib.EvtNext(result, batch, handles, 0, 0, byref(returned)):
                code = ctypes.get_last_error()
                if code == _ERROR_NO_MORE_ITEMS:
                    return
                raise _channel_error(channel, code)
            if returned.value == 0:
                return
            for index in range(returned.value):
                handle = handles[index]
                try:
                    xml = _render_xml(lib, handle)
                    publisher = _publisher(lib, publishers, _provider_of(xml))
                    yield EventRaw(xml=xml, message=_format_message(lib, handle, publisher))
                finally:
                    lib.EvtClose(handle)
                remaining -= 1
                if remaining <= 0:
                    return
    finally:
        lib.EvtClose(result)
        for publisher in publishers.values():
            if publisher:
                lib.EvtClose(publisher)


def count_events(channel: str, xpath: str, cap: int) -> tuple[int, bool]:
    """Count events matching *xpath*, stopping once *cap* is reached."""
    lib = _api()
    result = lib.EvtQuery(None, channel, xpath, _EVT_QUERY_CHANNEL_PATH)
    if not result:
        raise _channel_error(channel)
    total = 0
    try:
        while True:
            batch = 64
            handles = (_HANDLE * batch)()
            returned = _DWORD(0)
            if not lib.EvtNext(result, batch, handles, 0, 0, byref(returned)):
                code = ctypes.get_last_error()
                if code == _ERROR_NO_MORE_ITEMS:
                    return total, False
                raise _channel_error(channel, code)
            if returned.value == 0:
                return total, False
            for index in range(returned.value):
                lib.EvtClose(handles[index])
            total += returned.value
            if total >= cap:
                return cap, True
    finally:
        lib.EvtClose(result)


def _filetime(value: int) -> datetime:
    return datetime(1601, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=value // 10)


def _log_info(lib: ctypes.WinDLL, path: str) -> tuple[int, datetime | None]:
    handle = lib.EvtOpenLog(None, path, _EVT_OPEN_CHANNEL_PATH)
    if not handle:
        return 0, None
    try:
        records = 0
        last: datetime | None = None
        variant = _Variant()
        used = _DWORD(0)
        if lib.EvtGetLogInfo(
            handle, _EVT_LOG_NUMBER_OF_LOG_RECORDS, ctypes.sizeof(variant), byref(variant), byref(used)
        ):
            records = int(variant.UInt64Val)
        variant = _Variant()
        if lib.EvtGetLogInfo(
            handle, _EVT_LOG_LAST_WRITE_TIME, ctypes.sizeof(variant), byref(variant), byref(used)
        ):
            last = _filetime(int(variant.FileTimeVal))
        return records, last
    finally:
        lib.EvtClose(handle)


def _next_string(lib: ctypes.WinDLL, enum: int, function) -> str | None:
    size = _DWORD(512)
    buffer = ctypes.create_unicode_buffer(size.value)
    if function(enum, size.value, buffer, byref(size)):
        return buffer.value
    code = ctypes.get_last_error()
    if code == _ERROR_NO_MORE_ITEMS:
        return None
    if code == _ERROR_INSUFFICIENT_BUFFER and size.value:
        buffer = ctypes.create_unicode_buffer(size.value)
        if function(enum, size.value, buffer, byref(size)):
            return buffer.value
        _raise("Could not read the enumeration", ctypes.get_last_error())
    _raise("Could not read the enumeration", code)


def channels() -> Iterator[ChannelInfo]:
    lib = _api()
    enum = lib.EvtOpenChannelEnum(None, 0)
    if not enum:
        _raise("Could not enumerate channels")
    try:
        while True:
            name = _next_string(lib, enum, lib.EvtNextChannelPath)
            if name is None:
                return
            records, last = _log_info(lib, name)
            yield ChannelInfo(name=name, records=records, last_write=last)
    finally:
        lib.EvtClose(enum)


def providers() -> Iterator[str]:
    lib = _api()
    enum = lib.EvtOpenPublisherEnum(None, 0)
    if not enum:
        _raise("Could not enumerate publishers")
    try:
        while True:
            name = _next_string(lib, enum, lib.EvtNextPublisherId)
            if name is None:
                return
            yield name
    finally:
        lib.EvtClose(enum)
