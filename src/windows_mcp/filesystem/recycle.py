"""Move explicitly named Windows files and directories to the Recycle Bin."""

import ctypes
from ctypes import wintypes
import os
import stat
import time
import winreg
from concurrent.futures import Future
from contextlib import contextmanager
from itertools import islice
from pathlib import Path
from threading import Event, Lock, Thread
from uuid import uuid4

import pythoncom
import pywintypes
import win32api
import win32file
import win32gui
from win32com.server.exception import COMException
from win32com.server.util import wrap
from win32com.shell import shell, shellcon

_MIB = 1024**2
# Each path runs a separate Shell operation. Recheck MCP client timeouts before raising this limit.
_MAX_RECYCLE_PATHS = 1024
_MAX_FAILURES = 20
# No new item is started after _TIME_LIMIT seconds. An item already in progress gets _GRACE more
# seconds; if Windows still has not finished it, the call returns and releases _BATCH_LOCK.
_TIME_LIMIT = 60.0
_GRACE = 30.0
_NOT_ATTEMPTED = "Not attempted: the call reached its time limit. The item was left in place."
_UNFINISHED = (
    "Windows did not finish this item within the time limit. Check whether it is still in place."
)
_BUSY = "Another Recycle Bin request is still running. Nothing was changed; try again later."
_BIT_BUCKET = r"Software\Microsoft\Windows\CurrentVersion\Explorer\BitBucket\Volume"
_EXPLORER_POLICY = r"Software\Microsoft\Windows\CurrentVersion\Policies\Explorer"
_NO_BIN = "The Recycle Bin is unavailable or disabled for this drive."
_TOO_LARGE = "Item is too large for the Recycle Bin."
_PATH_TOO_LONG = "Path is too long for the Recycle Bin."
_IN_USE = "File is in use by another process."
_SHELL_ERRORS = {
    shellcon.COPYENGINE_E_SHARING_VIOLATION_SRC: _IN_USE,
    shellcon.COPYENGINE_E_SHARING_VIOLATION_DEST: _IN_USE,
    shellcon.COPYENGINE_E_ACCESS_DENIED_SRC: "Access denied.",
    shellcon.COPYENGINE_E_ACCESS_DENIED_DEST: "Access denied.",
    shellcon.COPYENGINE_E_USER_CANCELLED: "Windows declined to move the item to the Recycle Bin.",
    shellcon.COPYENGINE_E_RECYCLE_BIN_NOT_FOUND: _NO_BIN,
    shellcon.COPYENGINE_E_RECYCLE_FORCE_NUKE: _NO_BIN,
    shellcon.COPYENGINE_E_RECYCLE_SIZE_TOO_BIG: _TOO_LARGE,
    shellcon.COPYENGINE_E_RECYCLE_PATH_TOO_LONG: _PATH_TOO_LONG,
    shellcon.COPYENGINE_E_PATH_NOT_FOUND_SRC: "Path not found.",
    shellcon.COPYENGINE_E_ACCESSDENIED_READONLY: "The drive or item is read-only.",
    0x80070002: "Path not found.",
    0x80070003: "Path not found.",
    0x80070005: "Access denied.",
    0x80070013: "The drive is read-only.",
    0x80070015: "The drive is not ready.",
    0x80070020: _IN_USE,
    0x800700CE: _PATH_TOO_LONG,
}

# Explorer's warning is required even if its size settings change during this call.
_FLAGS = (
    0x00080000  # FOFX_RECYCLEONDELETE
    | shellcon.FOF_SILENT
    | shellcon.FOF_NOERRORUI
    | shellcon.FOF_NOCONFIRMATION
    | shellcon.FOF_WANTNUKEWARNING
)
_E_ABORT = -2147467260
_BATCH_LOCK = Lock()
_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.CreateDesktopW.argtypes = (
    wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD,
    ctypes.c_void_p,
)
_USER32.CreateDesktopW.restype = wintypes.HANDLE
_USER32.GetThreadDesktop.argtypes = (wintypes.DWORD,)
_USER32.GetThreadDesktop.restype = wintypes.HANDLE
_USER32.SetThreadDesktop.argtypes = (wintypes.HANDLE,)
_USER32.SetThreadDesktop.restype = wintypes.BOOL
_USER32.CloseDesktop.argtypes = (wintypes.HANDLE,)
_USER32.CloseDesktop.restype = wintypes.BOOL


def _shell_error(result: int) -> str:
    code = result & 0xFFFFFFFF
    return _SHELL_ERRORS.get(code, f"Windows Shell error 0x{code:08X}.")


@contextmanager
def _private_desktop():
    """Keep Shell confirmation dialogs off the interactive desktop and cancel them."""
    original = _USER32.GetThreadDesktop(win32api.GetCurrentThreadId())
    # DESKTOP_CREATEWINDOW | DESKTOP_ENUMERATE | DESKTOP_READOBJECTS | DESKTOP_WRITEOBJECTS
    desktop = _USER32.CreateDesktopW(f"Recycle-{uuid4().hex}", None, None, 0, 0x00C3, None)
    if not desktop:
        raise ctypes.WinError(ctypes.get_last_error())
    stop = Event()

    def cancel_window(hwnd, _):
        if win32gui.IsWindowVisible(hwnd):
            try:
                win32gui.PostMessage(hwnd, 0x0010, 0, 0)  # WM_CLOSE, never consent.
            except pywintypes.error:
                pass  # The window may have disappeared between enumeration and posting.
        return True

    def cancel_dialogs():
        while not stop.wait(0.05):
            win32gui.EnumDesktopWindows(desktop, cancel_window, None)

    watcher = Thread(target=cancel_dialogs, name="recycle-dialogs", daemon=True)
    try:
        # Confirm that the dialog guard can enumerate this desktop before Shell receives any path.
        win32gui.EnumDesktopWindows(desktop, cancel_window, None)
        if not _USER32.SetThreadDesktop(desktop):
            raise ctypes.WinError(ctypes.get_last_error())
        watcher.start()
        yield
    finally:
        if watcher.ident is not None:
            stop.set()
            watcher.join()
        _USER32.SetThreadDesktop(original)
        _USER32.CloseDesktop(desktop)


class _RecycleSink:
    _com_interfaces_ = [shell.IID_IFileOperationProgressSink]
    _public_methods_ = [
        "PreDeleteItem", "PostDeleteItem", "StartOperations", "FinishOperations",
        "UpdateProgress", "ResetTimer", "PauseTimer", "ResumeTimer",
    ]

    def __init__(self) -> None:
        self.recycled = False
        self.error: str | None = None

    def PreDeleteItem(self, flags, item):
        if not flags & shellcon.TSF_DELETE_RECYCLE_IF_POSSIBLE:
            self.error = _NO_BIN
            raise COMException(desc=self.error, scode=_E_ABORT)

    def PostDeleteItem(self, flags, item, result, recycled_item):
        if self.error is not None:
            return
        if result & 0x80000000:
            self.error = _shell_error(result)
        elif recycled_item is not None:
            self.recycled = True

    def _no_op(self, *args):
        pass

    StartOperations = FinishOperations = UpdateProgress = _no_op
    ResetTimer = PauseTimer = ResumeTimer = _no_op


def _recycle_item(path: Path) -> str | None:
    sink = _RecycleSink()
    try:
        op = pythoncom.CoCreateInstance(
            shell.CLSID_FileOperation, None, pythoncom.CLSCTX_INPROC_SERVER, shell.IID_IFileOperation
        )
        op.SetOperationFlags(_FLAGS)
        item = shell.SHCreateItemFromParsingName(str(path), None, shell.IID_IShellItem)
        op.DeleteItem(item, wrap(sink, iid=pythoncom.IID_IUnknown))
        op.PerformOperations()
        if sink.recycled:
            return None
        if op.GetAnyOperationsAborted() and sink.error is None:
            return "Windows declined to move the item to the Recycle Bin."
    except pythoncom.com_error as exc:
        return sink.error or _shell_error(exc.hresult)

    return sink.error or "Windows did not return a Recycle Bin entry."


def _normalize(raw: str) -> tuple[Path | None, str | None]:
    # GetFullPathName can silently strip trailing spaces or dots from a component.
    for component in raw.replace("/", "\\").split("\\"):
        if component not in (".", "..") and component.endswith((".", " ")):
            return None, "A path component ends in a dot or a space."
    path = Path(raw)
    if (
        not path.is_absolute() or len(path.drive) != 2 or not path.drive[0].isascii()
        or not path.drive[0].isalpha() or any(char in raw[2:] for char in '*?\0:')
    ):
        return None, "Use a specific file or directory path on a drive."
    # Before abspath(), which turns D:\NUL into \\.\NUL (a single path part).
    if os.path.isreserved(path):
        return None, "A device name such as NUL or CON is not a file or directory."
    path = Path(os.path.abspath(path))
    if len(path.parts) < 2:
        return None, "A drive root cannot be recycled. Name a file or directory on the drive."
    if any(part.casefold() == "$recycle.bin" for part in path.parts[1:]):
        return None, "Use a specific file or directory outside the Recycle Bin."
    if len(str(path).encode("utf-16-le", errors="surrogatepass")) // 2 >= 260:
        return None, _PATH_TOO_LONG
    return path, None


def _is_directory(info: os.stat_result) -> bool:
    return stat.S_ISDIR(info.st_mode) and info.st_reparse_tag not in (
        stat.IO_REPARSE_TAG_SYMLINK, stat.IO_REPARSE_TAG_MOUNT_POINT
    )


def _path_error(exc: OSError) -> str:
    if isinstance(exc, FileNotFoundError):
        return "Path not found."
    default = exc.strerror or "Cannot inspect this path."
    code = getattr(exc, "winerror", None)
    return _SHELL_ERRORS.get(0x80070000 | code, default) if code is not None else default


def _size(path: Path, info: os.stat_result, limit: int, progress: "_Progress") -> int:
    """Count file data up to the limit or the deadline, without following links."""
    size = info.st_size
    pending = [path] if _is_directory(info) else []
    while pending and size <= limit:
        with os.scandir(pending.pop()) as entries:
            for entry in entries:
                info = entry.stat(follow_symlinks=False)
                size += info.st_size
                if size > limit or time.monotonic() > progress.deadline:
                    return size
                if _is_directory(info):
                    pending.append(Path(entry.path))
    return size


def _setting(key: str, name: str) -> int | None:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as handle:
            value, kind = winreg.QueryValueEx(handle, name)
        return value if kind == winreg.REG_DWORD else None
    except FileNotFoundError:
        return None


def _capacity(root: str) -> int | None:
    """Read the configured size to keep a single request within each volume's bin."""
    if win32file.GetDriveType(root) != win32file.DRIVE_FIXED:
        return None
    volume = win32file.GetVolumeNameForVolumeMountPoint(root)
    key = f"{_BIT_BUCKET}\\{volume[10:-1]}"
    if _setting(_EXPLORER_POLICY, "NoRecycleFiles") or _setting(key, "NukeOnDelete"):
        return None
    quota = win32api.GetDiskFreeSpaceEx(root)[1]
    percent = _setting(_EXPLORER_POLICY, "RecycleBinSize")
    if percent is not None:
        return quota * percent // 100
    configured = _setting(key, "MaxCapacity")
    if configured is not None:
        return configured * _MIB
    first = min(quota, 40 * 1024**3)
    return (first + quota) // 20


class _Progress:
    """What the worker has done so far, readable when a call returns before the worker ends."""

    def __init__(self, time_limit: float) -> None:
        self.deadline = time.monotonic() + time_limit
        self.moved = 0
        self.included = 0
        self.current: Path | None = None
        self.finished: set[Path] = set()


def _perform(
    paths: list[Path], recursive: bool, failures: dict[str, str], progress: _Progress
) -> None:
    with _private_desktop():
        pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
        try:
            _move_paths(paths, recursive, failures, progress)
        finally:
            pythoncom.CoUninitialize()


def _move_paths(
    paths: list[Path], recursive: bool, failures: dict[str, str], progress: _Progress
) -> None:
    moved_dirs = set()
    capacity = {}
    used = {}
    # Keep request order except for ancestors explicitly named with their descendants.
    requested = set(paths)
    ordered = {}
    for path in paths:
        for parent in reversed(path.parents):
            if parent in requested:
                ordered[parent] = None
        ordered[path] = None
    for path in ordered:
        if time.monotonic() > progress.deadline:
            break
        progress.current = path
        _move_one(path, recursive, failures, progress, moved_dirs, capacity, used)
        progress.finished.add(path)
    progress.current = None


def _move_one(
    path: Path,
    recursive: bool,
    failures: dict[str, str],
    progress: _Progress,
    moved_dirs: set[Path],
    capacity: dict[str, int | None],
    used: dict[str, int],
) -> None:
    if any(parent in moved_dirs for parent in path.parents):
        progress.included += 1
        return
    try:
        info = path.lstat()
        is_dir = _is_directory(info)
        if is_dir and not recursive and next(path.iterdir(), None) is not None:
            failures[str(path)] = "Directory is not empty. Set recursive=True to recycle it."
            return
        parent = path.parent.resolve(strict=True)
        if any(part.casefold() == "$recycle.bin" for part in parent.parts[1:]):
            failures[str(path)] = "Use a specific file or directory outside the Recycle Bin."
            return
        root = win32file.GetVolumePathName(str(parent)).casefold()
        if root not in capacity:
            capacity[root] = _capacity(root)
        limit = capacity[root]
        if limit is None:
            failures[str(path)] = _NO_BIN
            return
        remaining = limit - used.get(root, 0)
        size = _size(path, info, limit, progress)
        if size > remaining:
            failures[str(path)] = (
                _TOO_LARGE if size > limit
                else "Item exceeds the remaining Recycle Bin capacity for this request."
            )
            return
        # Counting a very big folder can outlast the call. Never move an item after that.
        if time.monotonic() > progress.deadline:
            failures[str(path)] = _NOT_ATTEMPTED
            return
        error = _recycle_item(path)
    except pywintypes.error as exc:
        error = _shell_error(0x80070000 | exc.winerror)
    except OSError as exc:
        error = _path_error(exc)
    if error is not None:
        failures[str(path)] = error
        return
    progress.moved += 1
    used[root] = used.get(root, 0) + size
    if is_dir:
        moved_dirs.add(path)


def _fail_rest(
    paths: list[Path], failures: dict[str, str], progress: _Progress, reason: str
) -> None:
    for path in paths:
        if path not in progress.finished:
            failures[str(path)] = reason
            progress.finished.add(path)


def _run_worker(
    paths: list[Path], recursive: bool, failures: dict[str, str], progress: _Progress
) -> None:
    """Run the Shell work on its own thread and return within the time limit.

    If Windows does not finish an item, the call still returns and releases _BATCH_LOCK, so later
    calls are not queued behind it. The worker starts no further item after the deadline. Its
    threads are daemons, so a hung Shell call cannot keep the server process from exiting.
    """
    if not _BATCH_LOCK.acquire(timeout=_TIME_LIMIT + _GRACE):
        _fail_rest(paths, failures, progress, _BUSY)
        return
    future: Future[None] = Future()

    def work() -> None:
        try:
            future.set_result(_perform(paths, recursive, failures, progress))
        except Exception as exc:
            future.set_exception(exc)

    try:
        Thread(target=work, name="recycle-bin", daemon=True).start()
        future.result(timeout=max(0.0, progress.deadline - time.monotonic()) + _GRACE)
    except TimeoutError:  # Before OSError, which it subclasses.
        progress.deadline = 0.0  # The worker starts nothing more.
    except (OSError, pywintypes.error):
        _fail_rest(paths, failures, progress, "Could not isolate Recycle Bin confirmations.")
    except pythoncom.com_error as exc:
        _fail_rest(paths, failures, progress, _shell_error(exc.hresult))
    finally:
        _BATCH_LOCK.release()


def recycle_paths(paths: list[str], *, recursive: bool = False) -> str:
    """Recycle independent items and summarize successful moves and failed paths."""
    if len(paths) > _MAX_RECYCLE_PATHS:
        return (
            f"Error: Recycle accepts at most {_MAX_RECYCLE_PATHS} paths per call "
            f"(received {len(paths)}). All items were left in place."
        )
    if not paths or any(not raw.strip() for raw in paths):
        return "Error: Supply at least one non-empty path."
    failures: dict[str, str] = {}
    targets: dict[Path, None] = {}
    for raw in paths:
        path, error = _normalize(raw)
        if error is not None:
            failures[raw] = error
        elif path is not None:
            targets[path] = None

    progress = _Progress(_TIME_LIMIT)
    if targets:
        _run_worker(list(targets), recursive, failures, progress)
        # Whatever the worker did not reach is reported, never silently dropped.
        for path in targets:
            if path not in progress.finished and str(path) not in failures:
                failures[str(path)] = _UNFINISHED if path == progress.current else _NOT_ATTEMPTED

    moved, included = progress.moved, progress.included
    summary = f"Moved {moved} item{'s' if moved != 1 else ''} to the Recycle Bin."
    if included:
        summary += f" Included in a moved folder: {included}."
    if failures:
        summary += f" Failed: {len(failures)}."
        details = [
            f"{path[:512]}: {reason}" for path, reason in islice(failures.items(), _MAX_FAILURES)
        ]
        if len(failures) > _MAX_FAILURES:
            details.append(f"... and {len(failures) - _MAX_FAILURES} more.")
        return "\n".join([summary, *details])
    return summary
