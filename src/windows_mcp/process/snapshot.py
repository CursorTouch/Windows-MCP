"""Read every running process with one system call.

psutil opens each process in turn. For one it may not open (a service or a
protected process, when the server is not elevated) it falls back to
``NtQuerySystemInformation``, which returns every process on the system, and
keeps the one entry it asked for. With 178 such processes out of 429, listing
them made 532 of those calls and took about 4 seconds. The call already holds
the name, memory and CPU time of them all, so make it once.
"""

import ctypes
from ctypes import wintypes
from typing import NamedTuple

_SYSTEM_PROCESS_INFORMATION_CLASS = 5
_STATUS_INFO_LENGTH_MISMATCH = 0xC0000004
_INITIAL_BUFFER_BYTES = 1024 * 1024
#: FILETIME units (100 ns) in a second.
_TICKS_PER_SECOND = 10_000_000


class ProcessSample(NamedTuple):
    """One process as it was when the snapshot was taken."""

    name: str
    create_time: int
    cpu_seconds: float
    rss: int


class _UnicodeString(ctypes.Structure):
    _fields_ = [
        ("Length", wintypes.USHORT),
        ("MaximumLength", wintypes.USHORT),
        ("Buffer", ctypes.c_void_p),
    ]


class _SystemProcessInformation(ctypes.Structure):
    # The fields up to WorkingSetSize; the thread list that follows is not read.
    _fields_ = [
        ("NextEntryOffset", wintypes.ULONG),
        ("NumberOfThreads", wintypes.ULONG),
        ("WorkingSetPrivateSize", ctypes.c_longlong),
        ("HardFaultCount", wintypes.ULONG),
        ("NumberOfThreadsHighWatermark", wintypes.ULONG),
        ("CycleTime", ctypes.c_ulonglong),
        ("CreateTime", ctypes.c_longlong),
        ("UserTime", ctypes.c_longlong),
        ("KernelTime", ctypes.c_longlong),
        ("ImageName", _UnicodeString),
        ("BasePriority", wintypes.LONG),
        ("UniqueProcessId", ctypes.c_void_p),
        ("InheritedFromUniqueProcessId", ctypes.c_void_p),
        ("HandleCount", wintypes.ULONG),
        ("SessionId", wintypes.ULONG),
        ("UniqueProcessKey", ctypes.c_void_p),
        ("PeakVirtualSize", ctypes.c_size_t),
        ("VirtualSize", ctypes.c_size_t),
        ("PageFaultCount", wintypes.ULONG),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
    ]


def _query_buffer() -> ctypes.Array:
    """Return the raw process list, growing the buffer until it fits."""
    query = ctypes.WinDLL("ntdll").NtQuerySystemInformation
    query.argtypes = [
        wintypes.ULONG,
        ctypes.c_void_p,
        wintypes.ULONG,
        ctypes.POINTER(wintypes.ULONG),
    ]
    query.restype = wintypes.LONG
    size = _INITIAL_BUFFER_BYTES
    while True:
        buffer = ctypes.create_string_buffer(size)
        needed = wintypes.ULONG()
        status = query(_SYSTEM_PROCESS_INFORMATION_CLASS, buffer, size, ctypes.byref(needed))
        status &= 0xFFFFFFFF
        if status == 0:
            return buffer
        if status != _STATUS_INFO_LENGTH_MISMATCH:
            raise OSError(f"NtQuerySystemInformation failed with status 0x{status:08X}")
        # Leave room for processes and threads that start before the next try.
        size = max(size * 2, needed.value + 64 * 1024)


def query_processes() -> dict[int, ProcessSample]:
    """Return every running process by PID, in PID order.

    Raises:
        OSError: Windows refused the query.
    """
    buffer = _query_buffer()
    processes: dict[int, ProcessSample] = {}
    offset = 0
    while True:
        entry = _SystemProcessInformation.from_buffer(buffer, offset)
        image = entry.ImageName
        name = ctypes.wstring_at(image.Buffer, image.Length // 2) if image.Buffer else ""
        processes[entry.UniqueProcessId or 0] = ProcessSample(
            name=name,
            create_time=entry.CreateTime,
            cpu_seconds=(entry.UserTime + entry.KernelTime) / _TICKS_PER_SECOND,
            rss=entry.WorkingSetSize,
        )
        if not entry.NextEntryOffset:
            return dict(sorted(processes.items()))
        offset += entry.NextEntryOffset
