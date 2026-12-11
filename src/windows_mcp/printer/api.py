"""Minimal ``winspool.drv`` bindings for printers, drivers and print queues.

There is no WinRT printer-management API, so this is a hand-rolled ctypes layer
like ``windows_mcp.uia`` and ``windows_mcp.eventlog``. It is deliberately thin:
copy the Win32 structures into dataclasses so callers never hold a pointer into
a spooler buffer, and raise ``PrinterError`` with the Win32 code for the cases a
caller can act on (access denied, unknown driver, invalid printer name).
"""

from __future__ import annotations

import ctypes
from ctypes import POINTER, Structure, byref, wintypes
from dataclasses import dataclass

_HANDLE = wintypes.HANDLE
_DWORD = wintypes.DWORD
_LPWSTR = wintypes.LPWSTR
_BOOL = wintypes.BOOL

_ENUM_LOCAL = 0x2
_ENUM_CONNECTIONS = 0x4
_ERROR_INSUFFICIENT_BUFFER = 122

#: PRINTER_ALL_ACCESS: the default OpenPrinter access is use-only, and
#: DeletePrinter/SetPrinter need administer rights on the printer object.
_PRINTER_ALL_ACCESS = 0xF000C
_PRINTER_ACCESS_USE = 0x8

_PRINTER_CONTROL_PAUSE = 1
_PRINTER_CONTROL_RESUME = 2

#: ``SetJob`` commands.
JOB_ACTIONS = {"pause": 1, "resume": 2, "cancel": 3, "restart": 4}


class PrinterError(RuntimeError):
    """A spooler call failed. ``code`` is the Win32 error."""

    def __init__(self, message: str, code: int | None = None) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class PrinterInfo:
    name: str
    driver: str
    port: str
    comment: str
    location: str
    status: int
    attributes: int
    jobs: int
    share: str


@dataclass(frozen=True)
class JobInfo:
    id: int
    document: str
    user: str
    status: int
    pages_total: int
    pages_printed: int
    submitted: str


@dataclass(frozen=True)
class DriverInfo:
    name: str
    environment: str
    version: int


@dataclass(frozen=True)
class PortInfo:
    name: str
    monitor: str


class _PRINTER_DEFAULTS(Structure):
    _fields_ = [
        ("pDatatype", _LPWSTR),
        ("pDevMode", ctypes.c_void_p),
        ("DesiredAccess", _DWORD),
    ]


class _SYSTEMTIME(Structure):
    _fields_ = [
        ("wYear", wintypes.WORD),
        ("wMonth", wintypes.WORD),
        ("wDayOfWeek", wintypes.WORD),
        ("wDay", wintypes.WORD),
        ("wHour", wintypes.WORD),
        ("wMinute", wintypes.WORD),
        ("wSecond", wintypes.WORD),
        ("wMilliseconds", wintypes.WORD),
    ]


class _PRINTER_INFO_2(Structure):
    _fields_ = [
        ("pServerName", _LPWSTR),
        ("pPrinterName", _LPWSTR),
        ("pShareName", _LPWSTR),
        ("pPortName", _LPWSTR),
        ("pDriverName", _LPWSTR),
        ("pComment", _LPWSTR),
        ("pLocation", _LPWSTR),
        ("pDevMode", ctypes.c_void_p),
        ("pSepFile", _LPWSTR),
        ("pPrintProcessor", _LPWSTR),
        ("pDatatype", _LPWSTR),
        ("pParameters", _LPWSTR),
        ("pSecurityDescriptor", ctypes.c_void_p),
        ("Attributes", _DWORD),
        ("Priority", _DWORD),
        ("DefaultPriority", _DWORD),
        ("StartTime", _DWORD),
        ("UntilTime", _DWORD),
        ("Status", _DWORD),
        ("cJobs", _DWORD),
        ("AveragePPM", _DWORD),
    ]


class _JOB_INFO_1(Structure):
    _fields_ = [
        ("JobId", _DWORD),
        ("pPrinterName", _LPWSTR),
        ("pMachineName", _LPWSTR),
        ("pUserName", _LPWSTR),
        ("pDocument", _LPWSTR),
        ("pDatatype", _LPWSTR),
        ("pStatus", _LPWSTR),
        ("Status", _DWORD),
        ("Priority", _DWORD),
        ("Position", _DWORD),
        ("TotalPages", _DWORD),
        ("PagesPrinted", _DWORD),
        ("Submitted", _SYSTEMTIME),
    ]


class _DRIVER_INFO_2(Structure):
    _fields_ = [
        ("cVersion", _DWORD),
        ("pName", _LPWSTR),
        ("pEnvironment", _LPWSTR),
        ("pDriverPath", _LPWSTR),
        ("pDataFile", _LPWSTR),
        ("pConfigFile", _LPWSTR),
    ]


class _PORT_INFO_2(Structure):
    _fields_ = [
        ("pPortName", _LPWSTR),
        ("pMonitorName", _LPWSTR),
        ("pDescription", _LPWSTR),
        ("fPortType", _DWORD),
        ("Reserved", _DWORD),
    ]


_lib: ctypes.WinDLL | None = None


def _api() -> ctypes.WinDLL:
    global _lib
    if _lib is not None:
        return _lib
    lib = ctypes.WinDLL("winspool.drv", use_last_error=True)
    lib.OpenPrinterW.argtypes = [_LPWSTR, POINTER(_HANDLE), ctypes.c_void_p]
    lib.OpenPrinterW.restype = _BOOL
    lib.ClosePrinter.argtypes = [_HANDLE]
    lib.ClosePrinter.restype = _BOOL
    lib.AddPrinterW.argtypes = [_LPWSTR, _DWORD, POINTER(_PRINTER_INFO_2)]
    lib.AddPrinterW.restype = _HANDLE
    lib.DeletePrinter.argtypes = [_HANDLE]
    lib.DeletePrinter.restype = _BOOL
    lib.GetPrinterW.argtypes = [_HANDLE, _DWORD, ctypes.c_void_p, _DWORD, POINTER(_DWORD)]
    lib.GetPrinterW.restype = _BOOL
    lib.SetPrinterW.argtypes = [_HANDLE, _DWORD, ctypes.c_void_p, _DWORD]
    lib.SetPrinterW.restype = _BOOL
    lib.EnumPrintersW.argtypes = [
        _DWORD,
        _LPWSTR,
        _DWORD,
        ctypes.c_void_p,
        _DWORD,
        POINTER(_DWORD),
        POINTER(_DWORD),
    ]
    lib.EnumPrintersW.restype = _BOOL
    lib.GetDefaultPrinterW.argtypes = [_LPWSTR, POINTER(_DWORD)]
    lib.GetDefaultPrinterW.restype = _BOOL
    lib.SetDefaultPrinterW.argtypes = [_LPWSTR]
    lib.SetDefaultPrinterW.restype = _BOOL
    lib.EnumJobsW.argtypes = [
        _HANDLE,
        _DWORD,
        _DWORD,
        _DWORD,
        ctypes.c_void_p,
        _DWORD,
        POINTER(_DWORD),
        POINTER(_DWORD),
    ]
    lib.EnumJobsW.restype = _BOOL
    lib.SetJobW.argtypes = [_HANDLE, _DWORD, _DWORD, ctypes.c_void_p, _DWORD]
    lib.SetJobW.restype = _BOOL
    lib.EnumPrinterDriversW.argtypes = [
        _LPWSTR,
        _LPWSTR,
        _DWORD,
        ctypes.c_void_p,
        _DWORD,
        POINTER(_DWORD),
        POINTER(_DWORD),
    ]
    lib.EnumPrinterDriversW.restype = _BOOL
    lib.EnumPortsW.argtypes = [
        _LPWSTR,
        _DWORD,
        ctypes.c_void_p,
        _DWORD,
        POINTER(_DWORD),
        POINTER(_DWORD),
    ]
    lib.EnumPortsW.restype = _BOOL
    _lib = lib
    return lib


def _error_text(code: int) -> str:
    try:
        return ctypes.FormatError(code).strip()
    except Exception:  # pragma: no cover - defensive
        return f"error {code}"


def _fail(what: str) -> None:
    code = ctypes.get_last_error()
    raise PrinterError(f"{what}: {_error_text(code)}", code)


def _two_call(call, size_index: int = 0):
    """Run a Win32 enumeration twice: once for the size, once for the data."""
    needed = _DWORD(0)
    returned = _DWORD(0)
    call(None, 0, byref(needed), byref(returned))
    if needed.value == 0:
        return None, 0
    buffer = ctypes.create_string_buffer(needed.value)
    if not call(buffer, needed.value, byref(needed), byref(returned)):
        code = ctypes.get_last_error()
        if code == _ERROR_INSUFFICIENT_BUFFER:  # grew between the calls
            buffer = ctypes.create_string_buffer(needed.value)
            if not call(buffer, needed.value, byref(needed), byref(returned)):
                _fail("Could not read the spooler enumeration")
        else:
            raise PrinterError(f"Could not read the spooler enumeration: {_error_text(code)}", code)
    return buffer, returned.value


def list_printers() -> list[PrinterInfo]:
    lib = _api()

    def call(buffer, size, needed, returned):
        return lib.EnumPrintersW(
            _ENUM_LOCAL | _ENUM_CONNECTIONS, None, 2, buffer, size, needed, returned
        )

    buffer, count = _two_call(call)
    if buffer is None:
        return []
    array = ctypes.cast(buffer, POINTER(_PRINTER_INFO_2))
    printers = []
    for index in range(count):
        info = array[index]
        printers.append(
            PrinterInfo(
                name=info.pPrinterName or "",
                driver=info.pDriverName or "",
                port=info.pPortName or "",
                comment=info.pComment or "",
                location=info.pLocation or "",
                status=int(info.Status),
                attributes=int(info.Attributes),
                jobs=int(info.cJobs),
                share=info.pShareName or "",
            )
        )
    return printers


def _open(name: str, *, full: bool = False) -> int:
    """Open a printer. *full* asks for administer rights, which writes need."""
    defaults = _PRINTER_DEFAULTS()
    defaults.DesiredAccess = _PRINTER_ALL_ACCESS if full else _PRINTER_ACCESS_USE
    handle = _HANDLE()
    if not _api().OpenPrinterW(name, byref(handle), byref(defaults)):
        _fail(f"Could not open printer '{name}'")
    return handle


def get_printer(name: str) -> PrinterInfo:
    lib = _api()
    handle = _open(name)
    try:
        needed = _DWORD(0)
        lib.GetPrinterW(handle, 2, None, 0, byref(needed))
        buffer = ctypes.create_string_buffer(needed.value)
        if not lib.GetPrinterW(handle, 2, buffer, needed.value, byref(needed)):
            _fail(f"Could not read printer '{name}'")
        info = ctypes.cast(buffer, POINTER(_PRINTER_INFO_2))[0]
        return PrinterInfo(
            name=info.pPrinterName or "",
            driver=info.pDriverName or "",
            port=info.pPortName or "",
            comment=info.pComment or "",
            location=info.pLocation or "",
            status=int(info.Status),
            attributes=int(info.Attributes),
            jobs=int(info.cJobs),
            share=info.pShareName or "",
        )
    finally:
        lib.ClosePrinter(handle)


def add_printer(
    name: str,
    driver: str,
    port: str,
    comment: str = "",
    location: str = "",
) -> None:
    lib = _api()
    # Keep the strings alive: the structure holds pointers, not copies.
    info = _PRINTER_INFO_2()
    info.pPrinterName = name
    info.pDriverName = driver
    info.pPortName = port
    info.pComment = comment
    info.pLocation = location
    handle = lib.AddPrinterW(None, 2, byref(info))
    if not handle:
        _fail(f"Could not add printer '{name}'")
    lib.ClosePrinter(handle)


def delete_printer(name: str) -> None:
    lib = _api()
    handle = _open(name, full=True)
    try:
        if not lib.DeletePrinter(handle):
            _fail(f"Could not delete printer '{name}'")
    finally:
        lib.ClosePrinter(handle)


def modify_printer(
    name: str,
    *,
    comment: str | None = None,
    location: str | None = None,
    port: str | None = None,
) -> None:
    """Read the printer's level-2 structure, change fields, write it back."""
    lib = _api()
    handle = _open(name, full=True)
    try:
        needed = _DWORD(0)
        lib.GetPrinterW(handle, 2, None, 0, byref(needed))
        buffer = ctypes.create_string_buffer(needed.value)
        if not lib.GetPrinterW(handle, 2, buffer, needed.value, byref(needed)):
            _fail(f"Could not read printer '{name}'")
        info = ctypes.cast(buffer, POINTER(_PRINTER_INFO_2))
        # The buffer must stay alive while its other pointers are in use.
        if comment is not None:
            info.contents.pComment = comment
        if location is not None:
            info.contents.pLocation = location
        if port is not None:
            info.contents.pPortName = port
        if not lib.SetPrinterW(handle, 2, info, 0):
            _fail(f"Could not modify printer '{name}'")
    finally:
        lib.ClosePrinter(handle)


def default_printer() -> str:
    lib = _api()
    needed = _DWORD(0)
    lib.GetDefaultPrinterW(None, byref(needed))
    if needed.value == 0:
        return ""
    buffer = ctypes.create_unicode_buffer(needed.value)
    if not lib.GetDefaultPrinterW(buffer, byref(needed)):
        return ""
    return buffer.value


def set_default_printer(name: str) -> None:
    if not _api().SetDefaultPrinterW(name):
        _fail(f"Could not make '{name}' the default printer")


def _submitted(value: _SYSTEMTIME) -> str:
    if not value.wYear:
        return ""
    return (
        f"{value.wYear:04d}-{value.wMonth:02d}-{value.wDay:02d}"
        f"T{value.wHour:02d}:{value.wMinute:02d}:{value.wSecond:02d}"
    )


def list_jobs(printer: str) -> list[JobInfo]:
    lib = _api()
    handle = _open(printer)
    try:
        needed = _DWORD(0)
        returned = _DWORD(0)
        lib.EnumJobsW(handle, 0, 100, 1, None, 0, byref(needed), byref(returned))
        if needed.value == 0:
            return []
        buffer = ctypes.create_string_buffer(needed.value)
        if not lib.EnumJobsW(
            handle, 0, 100, 1, buffer, needed.value, byref(needed), byref(returned)
        ):
            _fail(f"Could not read the queue for '{printer}'")
        array = ctypes.cast(buffer, POINTER(_JOB_INFO_1))
        jobs = []
        for index in range(returned.value):
            job = array[index]
            jobs.append(
                JobInfo(
                    id=int(job.JobId),
                    document=job.pDocument or "",
                    user=job.pUserName or "",
                    status=int(job.Status),
                    pages_total=int(job.TotalPages),
                    pages_printed=int(job.PagesPrinted),
                    submitted=_submitted(job.Submitted),
                )
            )
        return jobs
    finally:
        lib.ClosePrinter(handle)


def set_job(printer: str, job_id: int, action: str) -> None:
    command = JOB_ACTIONS.get(action)
    if command is None:
        raise PrinterError(f"Unknown job action '{action}'")
    lib = _api()
    handle = _open(printer)
    try:
        if not lib.SetJobW(handle, job_id, 0, None, command):
            _fail(f"Could not {action} job {job_id} on '{printer}'")
    finally:
        lib.ClosePrinter(handle)


def list_drivers() -> list[DriverInfo]:
    lib = _api()

    def call(buffer, size, needed, returned):
        return lib.EnumPrinterDriversW(None, None, 2, buffer, size, needed, returned)

    buffer, count = _two_call(call)
    if buffer is None:
        return []
    array = ctypes.cast(buffer, POINTER(_DRIVER_INFO_2))
    return [
        DriverInfo(
            name=array[index].pName or "",
            environment=array[index].pEnvironment or "",
            version=int(array[index].cVersion),
        )
        for index in range(count)
    ]


def list_ports() -> list[PortInfo]:
    lib = _api()

    def call(buffer, size, needed, returned):
        return lib.EnumPortsW(None, 2, buffer, size, needed, returned)

    buffer, count = _two_call(call)
    if buffer is None:
        return []
    array = ctypes.cast(buffer, POINTER(_PORT_INFO_2))
    return [
        PortInfo(name=array[index].pPortName or "", monitor=array[index].pMonitorName or "")
        for index in range(count)
    ]


# Kept for callers that want the raw constants.
PRINTER_CONTROL_PAUSE = _PRINTER_CONTROL_PAUSE
PRINTER_CONTROL_RESUME = _PRINTER_CONTROL_RESUME
