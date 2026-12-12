"""Minimal ``netapi32`` and ``mpr`` bindings for SMB shares and drive mappings.

Local shares are a NetShare* surface (netapi32); client connections are a
WNet* surface (mpr). Neither is WinRT, so both are hand-rolled ctypes like the
printer and event-log layers. The Win32 structures are copied into dataclasses
so no caller holds a pointer into an API-allocated buffer.
"""

from __future__ import annotations

import ctypes
from ctypes import POINTER, Structure, byref, wintypes
from dataclasses import dataclass

_DWORD = wintypes.DWORD
_LPWSTR = wintypes.LPWSTR
_BOOL = wintypes.BOOL
_HANDLE = wintypes.HANDLE

_ERROR_MORE_DATA = 234
_ERROR_NO_MORE_ITEMS = 259

_SHARE_TYPE_NAMES = {0: "disk", 1: "print", 2: "device", 3: "ipc"}
_SHARE_TYPE_SPECIAL = 0x80000000

_RESOURCE_CONNECTED = 0x1
_RESOURCE_REMEMBERED = 0x3
_RESOURCETYPE_DISK = 0x1
_CONNECT_PERSIST = 0x1


class ShareError(RuntimeError):
    """A share or connection call failed. ``code`` is the Win32/NERR code."""

    def __init__(self, message: str, code: int | None = None) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class ShareInfo:
    name: str
    path: str
    remark: str
    kind: str
    current_uses: int
    max_uses: int


@dataclass(frozen=True)
class MappingInfo:
    local: str
    remote: str
    provider: str
    connected: bool


class _SHARE_INFO_2(Structure):
    _fields_ = [
        ("shi2_netname", _LPWSTR),
        ("shi2_type", _DWORD),
        ("shi2_remark", _LPWSTR),
        ("shi2_permissions", _DWORD),
        ("shi2_max_uses", _DWORD),
        ("shi2_current_uses", _DWORD),
        ("shi2_path", _LPWSTR),
        ("shi2_passwd", _LPWSTR),
    ]


class _NETRESOURCE(Structure):
    _fields_ = [
        ("dwScope", _DWORD),
        ("dwType", _DWORD),
        ("dwDisplayType", _DWORD),
        ("dwUsage", _DWORD),
        ("lpLocalName", _LPWSTR),
        ("lpRemoteName", _LPWSTR),
        ("lpComment", _LPWSTR),
        ("lpProvider", _LPWSTR),
    ]


_netapi32: ctypes.WinDLL | None = None
_mpr: ctypes.WinDLL | None = None


def _net() -> ctypes.WinDLL:
    global _netapi32
    if _netapi32 is not None:
        return _netapi32
    lib = ctypes.WinDLL("netapi32", use_last_error=True)
    lib.NetShareEnum.argtypes = [
        _LPWSTR,
        _DWORD,
        POINTER(ctypes.c_void_p),
        _DWORD,
        POINTER(_DWORD),
        POINTER(_DWORD),
        POINTER(_DWORD),
    ]
    lib.NetShareEnum.restype = _DWORD
    lib.NetShareGetInfo.argtypes = [_LPWSTR, _LPWSTR, _DWORD, POINTER(ctypes.c_void_p)]
    lib.NetShareGetInfo.restype = _DWORD
    lib.NetShareAdd.argtypes = [_LPWSTR, _DWORD, ctypes.c_void_p, POINTER(_DWORD)]
    lib.NetShareAdd.restype = _DWORD
    lib.NetShareSetInfo.argtypes = [
        _LPWSTR,
        _LPWSTR,
        _DWORD,
        ctypes.c_void_p,
        POINTER(_DWORD),
    ]
    lib.NetShareSetInfo.restype = _DWORD
    lib.NetShareDel.argtypes = [_LPWSTR, _LPWSTR, _DWORD]
    lib.NetShareDel.restype = _DWORD
    lib.NetApiBufferFree.argtypes = [ctypes.c_void_p]
    lib.NetApiBufferFree.restype = _DWORD
    _netapi32 = lib
    return lib


def _net_mpr() -> ctypes.WinDLL:
    global _mpr
    if _mpr is not None:
        return _mpr
    lib = ctypes.WinDLL("mpr", use_last_error=True)
    lib.WNetAddConnection2W.argtypes = [POINTER(_NETRESOURCE), _LPWSTR, _LPWSTR, _DWORD]
    lib.WNetAddConnection2W.restype = _DWORD
    lib.WNetCancelConnection2W.argtypes = [_LPWSTR, _DWORD, _BOOL]
    lib.WNetCancelConnection2W.restype = _DWORD
    lib.WNetOpenEnumW.argtypes = [
        _DWORD,
        _DWORD,
        _DWORD,
        POINTER(_NETRESOURCE),
        POINTER(_HANDLE),
    ]
    lib.WNetOpenEnumW.restype = _DWORD
    lib.WNetEnumResourceW.argtypes = [
        _HANDLE,
        POINTER(_DWORD),
        ctypes.c_void_p,
        POINTER(_DWORD),
    ]
    lib.WNetEnumResourceW.restype = _DWORD
    lib.WNetCloseEnum.argtypes = [_HANDLE]
    lib.WNetCloseEnum.restype = _DWORD
    _mpr = lib
    return lib


def _error_text(code: int) -> str:
    try:
        text = ctypes.FormatError(code).strip()
    except Exception:  # pragma: no cover - defensive
        text = ""
    # netapi32 returns NERR_* codes that FormatError does not always know.
    return text or f"error {code}"


def _raise(action: str, code: int) -> None:
    raise ShareError(f"{action}: {_error_text(code)}", code)


def _kind(value: int) -> str:
    base = _SHARE_TYPE_NAMES.get(value & 0xFF, "unknown")
    return f"special, {base}" if value & _SHARE_TYPE_SPECIAL else base


def _share(info: _SHARE_INFO_2) -> ShareInfo:
    return ShareInfo(
        name=info.shi2_netname or "",
        path=info.shi2_path or "",
        remark=info.shi2_remark or "",
        kind=_kind(int(info.shi2_type)),
        current_uses=int(info.shi2_current_uses),
        max_uses=int(info.shi2_max_uses),
    )


def list_shares(server: str = "") -> list[ShareInfo]:
    lib = _net()
    buffer = ctypes.c_void_p()
    read = _DWORD(0)
    total = _DWORD(0)
    resume = _DWORD(0)
    code = lib.NetShareEnum(
        server or None, 2, byref(buffer), 0xFFFFFFFF, byref(read), byref(total), byref(resume)
    )
    if code not in (0, _ERROR_MORE_DATA):
        _raise("Could not enumerate shares", code)
    try:
        array = ctypes.cast(buffer, POINTER(_SHARE_INFO_2))
        return [_share(array[index]) for index in range(read.value)]
    finally:
        if buffer:
            lib.NetApiBufferFree(buffer)


def get_share(name: str, server: str = "") -> ShareInfo:
    lib = _net()
    buffer = ctypes.c_void_p()
    code = lib.NetShareGetInfo(server or None, name, 2, byref(buffer))
    if code != 0:
        _raise(f"Could not read share '{name}'", code)
    try:
        return _share(ctypes.cast(buffer, POINTER(_SHARE_INFO_2))[0])
    finally:
        lib.NetApiBufferFree(buffer)


def add_share(
    name: str,
    path: str,
    remark: str = "",
    max_uses: int = 0,
    server: str = "",
) -> None:
    lib = _net()
    info = _SHARE_INFO_2()
    info.shi2_netname = name
    info.shi2_type = 0
    info.shi2_remark = remark
    info.shi2_path = path
    info.shi2_max_uses = max_uses
    parameter = _DWORD(0)
    code = lib.NetShareAdd(server or None, 2, byref(info), byref(parameter))
    if code != 0:
        _raise(f"Could not create share '{name}'", code)


def modify_share(
    name: str,
    *,
    remark: str | None = None,
    max_uses: int | None = None,
    server: str = "",
) -> None:
    """Change the fields NetShareSetInfo level 2 allows; the path is immutable."""
    current = get_share(name, server)
    lib = _net()
    info = _SHARE_INFO_2()
    info.shi2_netname = current.name
    info.shi2_type = 0
    info.shi2_remark = current.remark if remark is None else remark
    info.shi2_path = current.path
    info.shi2_max_uses = current.max_uses if max_uses is None else max_uses
    parameter = _DWORD(0)
    code = lib.NetShareSetInfo(server or None, name, 2, byref(info), byref(parameter))
    if code != 0:
        _raise(f"Could not modify share '{name}'", code)


def delete_share(name: str, server: str = "") -> None:
    code = _net().NetShareDel(server or None, name, 0)
    if code != 0:
        _raise(f"Could not delete share '{name}'", code)


def _enum_connections(scope: int, connected: bool) -> list[MappingInfo]:
    lib = _net_mpr()
    handle = _HANDLE()
    code = lib.WNetOpenEnumW(scope, _RESOURCETYPE_DISK, 0, None, byref(handle))
    if code != 0:
        return []
    try:
        found: list[MappingInfo] = []
        size = 16384
        while True:
            count = _DWORD(0xFFFFFFFF)
            buffer = ctypes.create_string_buffer(size)
            used = _DWORD(size)
            code = lib.WNetEnumResourceW(handle, byref(count), buffer, byref(used))
            if code == _ERROR_NO_MORE_ITEMS:
                break
            if code not in (0, _ERROR_MORE_DATA):
                break
            array = ctypes.cast(buffer, POINTER(_NETRESOURCE))
            for index in range(count.value):
                entry = array[index]
                if not entry.lpRemoteName:
                    continue
                found.append(
                    MappingInfo(
                        local=entry.lpLocalName or "",
                        remote=entry.lpRemoteName or "",
                        provider=entry.lpProvider or "",
                        connected=connected,
                    )
                )
            if code == 0:
                break
            size = max(size, used.value)
        return found
    finally:
        lib.WNetCloseEnum(handle)


def list_mappings() -> list[MappingInfo]:
    """Connected drives first, then remembered ones that are not connected."""
    connected = _enum_connections(_RESOURCE_CONNECTED, True)
    seen = {mapping.local.casefold() for mapping in connected if mapping.local}
    remembered = [
        mapping
        for mapping in _enum_connections(_RESOURCE_REMEMBERED, False)
        if not mapping.local or mapping.local.casefold() not in seen
    ]
    return connected + remembered


def mount(
    remote: str,
    *,
    drive: str = "",
    user: str = "",
    password: str = "",
    persistent: bool = False,
) -> None:
    lib = _net_mpr()
    resource = _NETRESOURCE()
    resource.dwType = _RESOURCETYPE_DISK
    resource.lpLocalName = drive or None
    resource.lpRemoteName = remote
    flags = _CONNECT_PERSIST if persistent else 0
    code = lib.WNetAddConnection2W(
        byref(resource), password or None, user or None, flags
    )
    if code != 0:
        _raise(f"Could not connect '{remote}'", code)


def unmount(name: str) -> None:
    code = _net_mpr().WNetCancelConnection2W(name, 0, True)
    if code != 0:
        _raise(f"Could not disconnect '{name}'", code)
