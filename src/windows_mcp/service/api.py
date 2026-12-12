"""Minimal ``advapi32`` Service Control Manager bindings.

Services are an SCM surface (OpenSCManager/OpenService/CreateService/...), not
WinRT, so this is hand-rolled ctypes like the printer, share and event-log
layers. Structures are copied into dataclasses; no caller holds a pointer into
an API buffer.
"""

from __future__ import annotations

import ctypes
from ctypes import POINTER, Structure, byref, wintypes
from dataclasses import dataclass

_DWORD = wintypes.DWORD
_LPWSTR = wintypes.LPWSTR
_BOOL = wintypes.BOOL
_HANDLE = wintypes.HANDLE

_ERROR_INSUFFICIENT_BUFFER = 122
_ERROR_MORE_DATA = 234

_SC_MANAGER_CONNECT = 0x1
_SC_MANAGER_ENUMERATE_SERVICE = 0x4
_SC_MANAGER_CREATE_SERVICE = 0x2

_SERVICE_QUERY_STATUS = 0x4
_SERVICE_QUERY_CONFIG = 0x1
_SERVICE_START = 0x10
_SERVICE_STOP = 0x20
_SERVICE_PAUSE_CONTINUE = 0x40
_SERVICE_CHANGE_CONFIG = 0x2
_DELETE = 0x10000

_SERVICE_WIN32 = 0x30
_SERVICE_STATE_ALL = 0x3
_SC_ENUM_PROCESS_INFO = 0

_SERVICE_CONTROL_STOP = 1
_SERVICE_CONTROL_PAUSE = 2
_SERVICE_CONTROL_CONTINUE = 3

_SERVICE_NO_CHANGE = 0xFFFFFFFF
_SERVICE_CONFIG_DESCRIPTION = 1
_SERVICE_CONFIG_DELAYED_AUTO_START_INFO = 3

START_TYPES = {"boot": 0, "system": 1, "auto": 2, "demand": 3, "disabled": 4, "manual": 3}
START_TYPE_NAMES = {0: "boot", 1: "system", 2: "auto", 3: "demand", 4: "disabled"}
STATE_NAMES = {
    1: "stopped",
    2: "start pending",
    3: "stop pending",
    4: "running",
    5: "continue pending",
    6: "pause pending",
    7: "paused",
}


class ServiceError(RuntimeError):
    """An SCM call failed. ``code`` is the Win32 error."""

    def __init__(self, message: str, code: int | None = None) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class ServiceInfo:
    name: str
    display: str
    state: int
    start_type: int
    delayed: bool = False
    pid: int = 0


@dataclass(frozen=True)
class ServiceConfig(ServiceInfo):
    binary: str = ""
    account: str = ""
    description: str = ""
    dependencies: tuple[str, ...] = ()


class _SERVICE_STATUS_PROCESS(Structure):
    _fields_ = [
        ("dwServiceType", _DWORD),
        ("dwCurrentState", _DWORD),
        ("dwControlsAccepted", _DWORD),
        ("dwWin32ExitCode", _DWORD),
        ("dwServiceSpecificExitCode", _DWORD),
        ("dwCheckPoint", _DWORD),
        ("dwWaitHint", _DWORD),
        ("dwProcessId", _DWORD),
        ("dwServiceFlags", _DWORD),
    ]


class _ENUM_SERVICE_STATUS_PROCESS(Structure):
    _fields_ = [
        ("lpServiceName", _LPWSTR),
        ("lpDisplayName", _LPWSTR),
        ("ServiceStatusProcess", _SERVICE_STATUS_PROCESS),
    ]


class _QUERY_SERVICE_CONFIG(Structure):
    _fields_ = [
        ("dwServiceType", _DWORD),
        ("dwStartType", _DWORD),
        ("dwErrorControl", _DWORD),
        ("lpBinaryPathName", _LPWSTR),
        ("lpLoadOrderGroup", _LPWSTR),
        ("lpdwTagId", POINTER(_DWORD)),
        # Raw address: the MULTI_SZ block must be walked past its first string,
        # which an LPWSTR field would have converted (and truncated) for us.
        ("lpDependencies", ctypes.c_void_p),
        ("lpServiceStartName", _LPWSTR),
        ("lpDisplayName", _LPWSTR),
    ]


class _SERVICE_DESCRIPTION(Structure):
    _fields_ = [("lpDescription", _LPWSTR)]


class _DELAYED_AUTO_START(Structure):
    _fields_ = [("fDelayedAutostart", _BOOL)]


_lib: ctypes.WinDLL | None = None


def _api() -> ctypes.WinDLL:
    global _lib
    if _lib is not None:
        return _lib
    lib = ctypes.WinDLL("advapi32", use_last_error=True)
    lib.OpenSCManagerW.argtypes = [_LPWSTR, _LPWSTR, _DWORD]
    lib.OpenSCManagerW.restype = _HANDLE
    lib.CloseServiceHandle.argtypes = [_HANDLE]
    lib.CloseServiceHandle.restype = _BOOL
    lib.OpenServiceW.argtypes = [_HANDLE, _LPWSTR, _DWORD]
    lib.OpenServiceW.restype = _HANDLE
    lib.EnumServicesStatusExW.argtypes = [
        _HANDLE,
        ctypes.c_int,
        _DWORD,
        _DWORD,
        ctypes.c_void_p,
        _DWORD,
        POINTER(_DWORD),
        POINTER(_DWORD),
        POINTER(_DWORD),
        _LPWSTR,
    ]
    lib.EnumServicesStatusExW.restype = _BOOL
    lib.QueryServiceStatusEx.argtypes = [
        _HANDLE,
        ctypes.c_int,
        ctypes.c_void_p,
        _DWORD,
        POINTER(_DWORD),
    ]
    lib.QueryServiceStatusEx.restype = _BOOL
    lib.QueryServiceConfigW.argtypes = [_HANDLE, ctypes.c_void_p, _DWORD, POINTER(_DWORD)]
    lib.QueryServiceConfigW.restype = _BOOL
    lib.QueryServiceConfig2W.argtypes = [_HANDLE, _DWORD, ctypes.c_void_p, _DWORD, POINTER(_DWORD)]
    lib.QueryServiceConfig2W.restype = _BOOL
    lib.StartServiceW.argtypes = [_HANDLE, _DWORD, ctypes.c_void_p]
    lib.StartServiceW.restype = _BOOL
    lib.ControlService.argtypes = [_HANDLE, _DWORD, ctypes.POINTER(_SERVICE_STATUS_PROCESS)]
    lib.ControlService.restype = _BOOL
    lib.CreateServiceW.argtypes = [
        _HANDLE,
        _LPWSTR,
        _LPWSTR,
        _DWORD,
        _DWORD,
        _DWORD,
        _DWORD,
        _LPWSTR,
        _LPWSTR,
        POINTER(_DWORD),
        _LPWSTR,
        _LPWSTR,
        _LPWSTR,
    ]
    lib.CreateServiceW.restype = _HANDLE
    lib.ChangeServiceConfigW.argtypes = [
        _HANDLE,
        _DWORD,
        _DWORD,
        _DWORD,
        _LPWSTR,
        _LPWSTR,
        POINTER(_DWORD),
        _LPWSTR,
        _LPWSTR,
        _LPWSTR,
        _LPWSTR,
    ]
    lib.ChangeServiceConfigW.restype = _BOOL
    lib.ChangeServiceConfig2W.argtypes = [_HANDLE, _DWORD, ctypes.c_void_p]
    lib.ChangeServiceConfig2W.restype = _BOOL
    lib.DeleteService.argtypes = [_HANDLE]
    lib.DeleteService.restype = _BOOL
    _lib = lib
    return lib


def _error_text(code: int) -> str:
    try:
        return ctypes.FormatError(code).strip()
    except Exception:  # pragma: no cover - defensive
        return f"error {code}"


def _raise(action: str, code: int | None = None) -> None:
    code = ctypes.get_last_error() if code is None else code
    raise ServiceError(f"{action}: {_error_text(code)}", code)


def _manager(*, create: bool = False, enumerate_services: bool = False) -> int:
    access = _SC_MANAGER_CONNECT
    if enumerate_services:
        access |= _SC_MANAGER_ENUMERATE_SERVICE
    if create:
        access |= _SC_MANAGER_CREATE_SERVICE
    handle = _api().OpenSCManagerW(None, None, access)
    if not handle:
        _raise("Could not open the service manager")
    return handle


def _open(name: str, access: int) -> int:
    manager = _manager()
    service = _api().OpenServiceW(manager, name, access)
    _api().CloseServiceHandle(manager)
    if not service:
        _raise(f"Could not open service '{name}'")
    return service


def _status(handle: int) -> _SERVICE_STATUS_PROCESS:
    status = _SERVICE_STATUS_PROCESS()
    needed = _DWORD(0)
    if not _api().QueryServiceStatusEx(
        handle, 0, byref(status), ctypes.sizeof(status), byref(needed)
    ):
        _raise("Could not read the service status")
    return status


def _state_name(value: int) -> str:
    return STATE_NAMES.get(value, f"state {value}")


def list_services() -> list[ServiceInfo]:
    """Enumerate Win32 services; long lists are handled by the caller's cap."""
    lib = _api()
    manager = _manager(enumerate_services=True)
    try:
        needed = _DWORD(0)
        returned = _DWORD(0)
        resume = _DWORD(0)
        lib.EnumServicesStatusExW(
            manager,
            _SC_ENUM_PROCESS_INFO,
            _SERVICE_WIN32,
            _SERVICE_STATE_ALL,
            None,
            0,
            byref(needed),
            byref(returned),
            byref(resume),
            None,
        )
        code = ctypes.get_last_error()
        if needed.value == 0:
            raise ServiceError(f"Could not enumerate services: {_error_text(code)}", code)
        buffer = ctypes.create_string_buffer(needed.value)
        resume = _DWORD(0)
        if not lib.EnumServicesStatusExW(
            manager,
            _SC_ENUM_PROCESS_INFO,
            _SERVICE_WIN32,
            _SERVICE_STATE_ALL,
            buffer,
            needed.value,
            byref(needed),
            byref(returned),
            byref(resume),
            None,
        ):
            _raise("Could not enumerate services")
        array = ctypes.cast(buffer, POINTER(_ENUM_SERVICE_STATUS_PROCESS))
        found = []
        for index in range(returned.value):
            entry = array[index]
            status = entry.ServiceStatusProcess
            found.append(
                ServiceInfo(
                    name=entry.lpServiceName or "",
                    display=entry.lpDisplayName or "",
                    state=int(status.dwCurrentState),
                    start_type=-1,  # list mode does not open every service for its config
                    pid=int(status.dwProcessId),
                )
            )
        return found
    finally:
        lib.CloseServiceHandle(manager)


@dataclass(frozen=True)
class _RawConfig:
    start_type: int
    binary: str
    account: str
    display: str
    dependencies: tuple[str, ...]


def _dependencies(address: int | None) -> tuple[str, ...]:
    """Read a MULTI_SZ while the buffer that owns it is still alive."""
    if not address:
        return ()
    names: list[str] = []
    offset = 0
    while True:
        value = ctypes.wstring_at(address + offset * 2)
        if not value:
            return tuple(names)
        names.append(value)
        offset += len(value) + 1


def _config(handle: int) -> _RawConfig:
    lib = _api()
    needed = _DWORD(0)
    lib.QueryServiceConfigW(handle, None, 0, byref(needed))
    if needed.value == 0:
        _raise("Could not read the service configuration")
    buffer = ctypes.create_string_buffer(needed.value)
    if not lib.QueryServiceConfigW(handle, buffer, needed.value, byref(needed)):
        _raise("Could not read the service configuration")
    config = ctypes.cast(buffer, POINTER(_QUERY_SERVICE_CONFIG))[0]
    return _RawConfig(
        start_type=int(config.dwStartType),
        binary=config.lpBinaryPathName or "",
        account=config.lpServiceStartName or "",
        display=config.lpDisplayName or "",
        dependencies=_dependencies(config.lpDependencies),
    )


def _delayed(handle: int) -> bool:
    lib = _api()
    info = _DELAYED_AUTO_START()
    needed = _DWORD(0)
    if not lib.QueryServiceConfig2W(
        handle,
        _SERVICE_CONFIG_DELAYED_AUTO_START_INFO,
        byref(info),
        ctypes.sizeof(info),
        byref(needed),
    ):
        return False
    return bool(info.fDelayedAutostart)


def get_service(name: str) -> ServiceConfig:
    lib = _api()
    handle = _open(name, _SERVICE_QUERY_STATUS | _SERVICE_QUERY_CONFIG)
    try:
        status = _status(handle)
        config = _config(handle)
        description = ""
        needed = _DWORD(0)
        lib.QueryServiceConfig2W(
            handle, _SERVICE_CONFIG_DESCRIPTION, None, 0, byref(needed)
        )
        if needed.value:
            desc_buffer = ctypes.create_string_buffer(needed.value)
            if lib.QueryServiceConfig2W(
                handle,
                _SERVICE_CONFIG_DESCRIPTION,
                desc_buffer,
                needed.value,
                byref(needed),
            ):
                description = (
                    ctypes.cast(desc_buffer, POINTER(_SERVICE_DESCRIPTION))[0].lpDescription or ""
                )
        return ServiceConfig(
            name=name,
            display=config.display,
            state=int(status.dwCurrentState),
            start_type=config.start_type,
            delayed=_delayed(handle),
            pid=int(status.dwProcessId),
            binary=config.binary,
            account=config.account,
            description=description,
            dependencies=config.dependencies,
        )
    finally:
        lib.CloseServiceHandle(handle)


def _wait(handle: int, wanted: set[int], timeout: float = 10.0) -> int:
    import time

    deadline = time.monotonic() + timeout
    while True:
        status = _status(handle)
        if status.dwCurrentState in wanted:
            return int(status.dwCurrentState)
        if time.monotonic() >= deadline:
            return int(status.dwCurrentState)
        time.sleep(0.1)


def start_service(name: str) -> str:
    import time

    lib = _api()
    handle = _open(name, _SERVICE_START | _SERVICE_QUERY_STATUS)
    try:
        if not lib.StartServiceW(handle, 0, None):
            code = ctypes.get_last_error()
            if code == 1056:  # already running
                return int(_status(handle).dwCurrentState)
            _raise(f"Could not start service '{name}'", code)
        time.sleep(0.2)
        return _wait(handle, {4})
    finally:
        lib.CloseServiceHandle(handle)


def control_service(name: str, control: int) -> str:
    lib = _api()
    access = _SERVICE_STOP | _SERVICE_PAUSE_CONTINUE | _SERVICE_QUERY_STATUS
    handle = _open(name, access)
    try:
        status = _SERVICE_STATUS_PROCESS()
        if not lib.ControlService(handle, control, byref(status)):
            _raise(f"Could not control service '{name}'")
        wanted = (
            {1}
            if control == _SERVICE_CONTROL_STOP
            else {4}
            if control == _SERVICE_CONTROL_CONTINUE
            else {7}
        )
        return _wait(handle, wanted)
    finally:
        lib.CloseServiceHandle(handle)


def install_service(
    name: str,
    binary_path: str,
    display_name: str = "",
    start_type: int = 3,
    account: str = "",
    password: str = "",
    description: str = "",
) -> None:
    lib = _api()
    manager = _manager(create=True)
    try:
        handle = lib.CreateServiceW(
            manager,
            name,
            display_name or name,
            0xF01FF,  # SERVICE_ALL_ACCESS
            0x10,  # SERVICE_WIN32_OWN_PROCESS
            start_type,
            1,  # SERVICE_ERROR_NORMAL
            binary_path,
            None,
            None,
            None,
            account or None,
            password or None,
        )
        if not handle:
            _raise(f"Could not create service '{name}'")
        try:
            if description:
                info = _SERVICE_DESCRIPTION()
                info.lpDescription = description
                if not lib.ChangeServiceConfig2W(handle, _SERVICE_CONFIG_DESCRIPTION, byref(info)):
                    _raise(f"Created '{name}' but could not set its description")
        finally:
            lib.CloseServiceHandle(handle)
    finally:
        lib.CloseServiceHandle(manager)


def change_service(
    name: str,
    *,
    start_type: int | None = None,
    display_name: str | None = None,
    description: str | None = None,
) -> None:
    lib = _api()
    handle = _open(name, _SERVICE_CHANGE_CONFIG | _SERVICE_QUERY_CONFIG)
    try:
        if start_type is not None or display_name is not None:
            if not lib.ChangeServiceConfigW(
                handle,
                _SERVICE_NO_CHANGE,
                _SERVICE_NO_CHANGE if start_type is None else start_type,
                _SERVICE_NO_CHANGE,
                None,
                None,
                None,
                None,
                None,
                None,
                display_name,
            ):
                _raise(f"Could not change service '{name}'")
        if description is not None:
            info = _SERVICE_DESCRIPTION()
            info.lpDescription = description
            if not lib.ChangeServiceConfig2W(handle, _SERVICE_CONFIG_DESCRIPTION, byref(info)):
                _raise(f"Could not change the description of '{name}'")
    finally:
        lib.CloseServiceHandle(handle)


def delete_service(name: str) -> int:
    """Mark *name* for deletion and return its state at that moment."""
    lib = _api()
    handle = _open(name, _DELETE | _SERVICE_QUERY_STATUS)
    try:
        state = int(_status(handle).dwCurrentState)
        if not lib.DeleteService(handle):
            _raise(f"Could not delete service '{name}'")
        return state
    finally:
        lib.CloseServiceHandle(handle)
