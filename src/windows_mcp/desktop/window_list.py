"""Top-level windows read with Win32 and DWM only, never with UI Automation.

UI Automation asks the window's own process for every property, so a program that is busy,
hung or still starting can hold the caller for seconds. Everything used here is answered by
the window manager itself: no message is sent to the window, so a hung program is listed like
any other.
"""

import ctypes
import logging
import os
import re
from collections.abc import Iterable
from ctypes import wintypes
from dataclasses import dataclass

import psutil
import win32con
import win32gui
import win32process
from rapidfuzz import fuzz
from tabulate import tabulate

import windows_mcp.uia as uia
from windows_mcp.desktop.views import Status
from windows_mcp.tree.service import _excluded_process_names
from windows_mcp.tree.views import BoundingBox

logger = logging.getLogger(__name__)

__all__ = [
    "WindowInfo",
    "find_windows",
    "is_system_window",
    "list_windows",
    "top_level_handles",
    "window_at",
    "windows_in_region",
    "windows_to_string",
]

_DWMWA_EXTENDED_FRAME_BOUNDS = 9
_DWMWA_CLOAKED = 14

#: Smaller windows are helpers such as a 16x16 pin button, not something to look at.
_MIN_WINDOW_SIZE = 20
#: Lowest similarity (0-100) at which a misspelled name still counts as a match.
_FUZZY_CUTOFF = 75
#: Points per axis at which the visible share of a window is sampled.
_VISIBILITY_GRID = 16

#: The wallpaper and menu shadows: neither listed nor able to hide a window.
#: The last two are transparent and cover the whole screen while Windows shows something of its own.
_IGNORED_CLASSES = frozenset(
    {"Progman", "WorkerW", "SysShadow", "Shell_SystemDim", "Shell_LightDismissOverlay"}
)
#: Window classes of the desktop control overlay. A client can run several servers at once, so
#: the windows on screen may belong to another one.
_OVERLAY_CLASS_PREFIX = "WindowsMCP"
#: Not listed, but a window behind them is hidden there.
_TASKBAR_CLASSES = frozenset({"Shell_TrayWnd", "Shell_SecondaryTrayWnd"})
#: Open Win32 menus and the open list of a combo box are top-level windows of these classes.
_MENU_CLASSES = frozenset({"#32768", "ComboLBox"})

#: A Store app is drawn in a frame that belongs to ApplicationFrameHost.exe. The app's own window
#: is a child of that frame, or a hidden top-level window with the same title while minimized.
_STORE_FRAME_CLASS = "ApplicationFrameWindow"
_STORE_CORE_CLASS = "Windows.UI.Core.CoreWindow"

_dwmapi = ctypes.WinDLL("dwmapi")
_dwmapi.DwmGetWindowAttribute.argtypes = [
    wintypes.HWND,
    wintypes.DWORD,
    ctypes.c_void_p,
    wintypes.DWORD,
]


@dataclass
class WindowInfo:
    """One top-level window.

    Attributes:
        handle: The window handle (HWND).
        title: Window title, may be empty.
        class_name: Win32 window class.
        process_id: Process of the program. For a Store app this is the app itself, not
            ApplicationFrameHost.exe.
        process_name: Executable name, or an empty string if it cannot be read.
        status: Normal, maximized or minimized.
        bounding_box: The visible frame in virtual-desktop pixels, without the invisible resize
            border of Windows 10 and 11. Windows parks minimized windows far outside the screen,
            so the box of a minimized window has no meaning.
        z_order: 0 is the window in front.
        owner: Handle of the owner window (dialogs, menus, tool windows), 0 if there is none.
        is_foreground: True for the window with the keyboard focus.
        is_menu: True for an open menu.
        is_system: True for a window of Windows itself, see :func:`is_system_window`.
        display: Zero-based index of the display that shows most of the window, None if no
            display does.
        visible_percent: Estimated share of the window that is on a display and not covered by
            windows in front of it.
    """

    handle: int
    title: str
    class_name: str
    process_id: int
    process_name: str
    status: Status
    bounding_box: BoundingBox
    z_order: int = 0
    owner: int = 0
    is_foreground: bool = False
    is_menu: bool = False
    is_system: bool = False
    display: int | None = None
    visible_percent: int = 100

    def to_row(self) -> list[object]:
        """Return the window's row for :func:`windows_to_string`."""
        if self.status == Status.MINIMIZED:
            position = ["", "", "", ""]
        else:
            box = self.bounding_box
            position = [box.left, box.top, box.width, box.height]
        return [
            self.title or ("(menu)" if self.is_menu else "(no title)"),
            self.process_name,
            self.process_id,
            self.status.value,
            *position,
            f"{self.visible_percent}%",
            self.owner or "",
            self.handle,
        ]


def _to_box(left: int, top: int, right: int, bottom: int) -> BoundingBox:
    return BoundingBox(
        left=left, top=top, right=right, bottom=bottom, width=right - left, height=bottom - top
    )


def get_frame_box(handle: int) -> BoundingBox:
    """Return the visible frame of a window in virtual-desktop pixels.

    GetWindowRect includes an invisible resize border (about 7 px left, right and below at
    100 % scaling); the frame bounds kept by DWM do not.
    """
    rect = wintypes.RECT()
    result = _dwmapi.DwmGetWindowAttribute(
        handle, _DWMWA_EXTENDED_FRAME_BOUNDS, ctypes.byref(rect), ctypes.sizeof(rect)
    )
    if result != 0:
        return _to_box(*win32gui.GetWindowRect(handle))
    return _to_box(rect.left, rect.top, rect.right, rect.bottom)


def _is_cloaked(handle: int) -> bool:
    """True for windows that count as visible but are not shown.

    These are windows on another virtual desktop and suspended Store apps.
    """
    value = ctypes.c_int(0)
    _dwmapi.DwmGetWindowAttribute(handle, _DWMWA_CLOAKED, ctypes.byref(value), ctypes.sizeof(value))
    return value.value != 0


def _is_menu(class_name: str, style: int, extended_style: int) -> bool:
    """True for an open menu or list: Win32, Qt popups and those a program draws itself.

    The last kind has no class of its own. It is a popup without a caption that is topmost or, like
    the open list of a <select> in Edge, never takes the focus.
    """
    if class_name in _MENU_CLASSES or "popup" in class_name.lower():
        return True
    return bool(
        style & win32con.WS_POPUP
        and style & win32con.WS_CAPTION != win32con.WS_CAPTION
        and extended_style & (win32con.WS_EX_TOPMOST | win32con.WS_EX_NOACTIVATE)
    )


def _enumerated_handles() -> list[int]:
    """Return the windows that EnumWindows knows, front to back: those of desktop programs."""
    handles: list[int] = []

    def callback(handle: int, _: object) -> bool:
        handles.append(handle)
        return True

    win32gui.EnumWindows(callback, None)
    return handles


def is_system_window(handle: int) -> bool:
    """True for a window of Windows itself, such as the start menu or "Open with".

    They can be read and clicked, but not changed: a minimized notification center, for example,
    stays invisible when it is opened the next time.
    """
    if not win32gui.IsWindow(handle):
        return False
    root = win32gui.GetAncestor(handle, win32con.GA_ROOT)  # UI Automation can name an inner window.
    return root not in _enumerated_handles()


def top_level_handles() -> list[int]:
    """Return every top-level window, front to back, including those Windows itself shows.

    ``EnumWindows`` leaves out the start menu, search, "Open with" and the question of the
    firewall, even while they have the focus. ``FindWindowEx`` returns them, too. While they are
    closed, they still exist, hidden (cloaked) by DWM, and are left out here.
    """
    known = dict.fromkeys(_enumerated_handles())
    walked: dict[int, None] = {}
    handle = win32gui.FindWindowEx(0, 0, None, None)
    while handle and handle not in walked:
        walked[handle] = None
        try:
            handle = win32gui.FindWindowEx(0, handle, None, None)
        except win32gui.error:
            break  # This window closed meanwhile. EnumWindows knows the rest.
    shown = [handle for handle in walked if handle in known or not _is_cloaked(handle)]
    return list(dict.fromkeys([*shown, *known]))


def _process_name(process_id: int, cache: dict[int, str]) -> str:
    if process_id not in cache:
        try:
            cache[process_id] = psutil.Process(process_id).name()
        except Exception:
            # Not only psutil.Error: if the window has just closed, the process ID can be random,
            # and psutil raises ValueError for a negative one. That must not cost the whole list.
            cache[process_id] = ""
    return cache[process_id]


def _store_app_window(frame: int, title: str, handles: Iterable[int]) -> int:
    """Return the app's own window behind a Store app frame, or the frame if there is none."""
    core = win32gui.FindWindowEx(frame, 0, _STORE_CORE_CLASS, None)
    if core:
        return core
    for handle in handles:
        try:
            if (
                win32gui.GetClassName(handle) == _STORE_CORE_CLASS
                and win32gui.GetWindowText(handle) == title
            ):
                return handle
        except win32gui.error:
            continue  # Closed meanwhile.
    return frame


def _overlap_area(a: BoundingBox, b: BoundingBox) -> int:
    width = min(a.right, b.right) - max(a.left, b.left)
    height = min(a.bottom, b.bottom) - max(a.top, b.top)
    return max(0, width) * max(0, height)


def _display_of(box: BoundingBox, displays: list[tuple[int, BoundingBox]]) -> int | None:
    """Return the index of the display that shows the biggest part of *box*."""
    index, area = max(
        ((index, _overlap_area(box, display)) for index, display in displays),
        key=lambda item: item[1],
        default=(None, 0),
    )
    return index if area > 0 else None


def _visible_percent(
    box: BoundingBox, covers: list[BoundingBox], displays: list[BoundingBox]
) -> int:
    """Estimate how much of *box* is on a display and not behind one of *covers*.

    Displays at different heights leave gaps in the bounding box of the virtual screen, so a
    point has to lie on one of the displays. Window shapes and transparency are not considered.
    """

    def contains(outer: BoundingBox, x: float, y: float) -> bool:
        return outer.left <= x < outer.right and outer.top <= y < outer.bottom

    covers = [cover for cover in covers if _overlap_area(box, cover) > 0]
    visible = 0
    for row in range(_VISIBILITY_GRID):
        y = box.top + (row + 0.5) * box.height / _VISIBILITY_GRID
        for column in range(_VISIBILITY_GRID):
            x = box.left + (column + 0.5) * box.width / _VISIBILITY_GRID
            if any(contains(display, x, y) for display in displays) and not any(
                contains(cover, x, y) for cover in covers
            ):
                visible += 1
    return round(100 * visible / _VISIBILITY_GRID**2)


def list_windows() -> list[WindowInfo]:
    """List the visible top-level windows, front to back.

    Windows on other virtual desktops, the windows of this server and those of the processes in
    ``WINDOWS_MCP_EXCLUDE_PROCESSES`` are left out. A Store app is left out if either the app or
    the process of its frame is excluded. An excluded window still hides what is behind it.

    Returns:
        The windows in Z-order. A window that closes meanwhile is skipped.
    """
    handles = top_level_handles()
    known = set(_enumerated_handles())  # Read last: a window opened meanwhile is no system window.
    displays = [
        (
            display.index,
            _to_box(display.rect.left, display.rect.top, display.rect.right, display.rect.bottom),
        )
        for display in uia.GetDisplays()
    ]
    foreground = win32gui.GetForegroundWindow()
    excluded_processes = _excluded_process_names()
    process_names: dict[int, str] = {}
    windows: list[WindowInfo] = []
    covers: list[BoundingBox] = []
    for handle in handles:
        try:
            if not win32gui.IsWindowVisible(handle) or _is_cloaked(handle):
                continue
            class_name = win32gui.GetClassName(handle)
            if class_name in _IGNORED_CLASSES or class_name.startswith(_OVERLAY_CLASS_PREFIX):
                continue
            extended_style = win32gui.GetWindowLong(handle, win32con.GWL_EXSTYLE)
            minimized = bool(win32gui.IsIconic(handle))
            box = get_frame_box(handle)
            if not minimized and min(box.width, box.height) < _MIN_WINDOW_SIZE:
                continue
            process_id = win32process.GetWindowThreadProcessId(handle)[1]
            if process_id == os.getpid():
                continue

            title = win32gui.GetWindowText(handle)
            process_name = _process_name(process_id, process_names)
            excluded = process_name.casefold() in excluded_processes
            if class_name == _STORE_FRAME_CLASS:
                core = _store_app_window(handle, title, handles)
                process_id = win32process.GetWindowThreadProcessId(core)[1]
                process_name = _process_name(process_id, process_names)
                excluded = excluded or process_name.casefold() in excluded_processes

            if class_name not in _TASKBAR_CLASSES and not excluded:
                status = Status.NORMAL
                if minimized:
                    status = Status.MINIMIZED
                elif uia.IsZoomed(handle):
                    status = Status.MAXIMIZED
                display = None if minimized else _display_of(box, displays)
                windows.append(
                    WindowInfo(
                        handle=handle,
                        title=title,
                        class_name=class_name,
                        process_id=process_id,
                        process_name=process_name,
                        status=status,
                        bounding_box=box,
                        z_order=len(windows),
                        owner=win32gui.GetWindow(handle, win32con.GW_OWNER) or 0,
                        is_foreground=handle == foreground,
                        is_menu=_is_menu(
                            class_name,
                            win32gui.GetWindowLong(handle, win32con.GWL_STYLE),
                            extended_style,
                        ),
                        is_system=handle not in known,
                        display=display,
                        visible_percent=0
                        if display is None
                        else _visible_percent(box, covers, [item for _, item in displays]),
                    )
                )
            # Click-through overlays (WS_EX_TRANSPARENT) are normally see-through too.
            if not minimized and not extended_style & win32con.WS_EX_TRANSPARENT:
                covers.append(box)
        except win32gui.error as error:
            logger.debug("Skipping window %s, it closed meanwhile: %s", handle, error)
    return windows


def _normalize(text: str) -> str:
    """Lower case, without ".exe", spaces and punctuation, so "VLC.exe" is "vlc"."""
    return re.sub(r"[\W_]+", "", text.strip().casefold().removesuffix(".exe"))


def _preference(window: WindowInfo) -> tuple[bool, bool, bool, bool, int]:
    """Sort key that puts the main window of a program before its dialogs and tool windows."""
    box = window.bounding_box
    return (
        window.status != Status.MINIMIZED,
        not window.is_menu,
        not window.owner,
        window.is_foreground,
        box.width * box.height,
    )


def is_window_id(target: int | str) -> bool:
    """True if *target* has the form of a window handle or process ID, such as 12345 or 0x3039."""
    return re.fullmatch(r"\d+|0[xX][0-9a-fA-F]+", str(target).strip()) is not None


def windows_of_process(name: str, windows: list[WindowInfo]) -> list[WindowInfo]:
    """Return the windows of the program *name*, with or without ".exe", the main window first."""
    wanted = name.strip().casefold().removesuffix(".exe")
    found = [w for w in windows if w.process_name.casefold().removesuffix(".exe") == wanted]
    return sorted(found, key=_preference, reverse=True) if wanted else []


def find_windows(target: int | str, windows: list[WindowInfo]) -> list[WindowInfo]:
    """Find the windows meant by *target*, the most likely one first.

    The first rule that matches decides: handle (12345 or 0x3039), process ID, process name with
    or without ".exe", title (equal, beginning, part of it), beginning of the process name, and
    finally a similar name, for typing errors. Case, spaces and punctuation do not matter. A plain
    number can be a whole title too ("2048"), but never a part of one.

    Args:
        target: Handle, process ID, process name or title.
        windows: The windows to search, from :func:`list_windows`.

    Returns:
        The matching windows, or an empty list.
    """
    text = str(target).strip()
    number = None
    if is_window_id(text):
        number = int(text, 0) if text[:2].lower() == "0x" else int(text)
    name = _normalize(text)
    if number is None and not name:
        return []
    rules = [
        lambda window: window.handle == number,
        lambda window: window.process_id == number,
        lambda window: _normalize(window.process_name) == name,
        lambda window: _normalize(window.title) == name,
        lambda window: _normalize(window.title).startswith(name),
        lambda window: name in _normalize(window.title),
        lambda window: _normalize(window.process_name).startswith(name),
    ]
    if number is not None and text[:2].lower() == "0x":
        rules = rules[:1]
    elif number is not None:
        rules = rules[:4]  # A numeric ID must never fall back to a partial title.
    for matches in rules:
        if found := [window for window in windows if matches(window)]:
            return sorted(found, key=_preference, reverse=True)
    if number is not None:
        return []

    def similarity(window: WindowInfo) -> int:
        return max(
            fuzz.ratio(name, _normalize(window.process_name)),
            fuzz.ratio(name, _normalize(window.title)),
        )

    similar = [window for window in windows if similarity(window) >= _FUZZY_CUTOFF]
    return sorted(similar, key=lambda w: (similarity(w), *_preference(w)), reverse=True)


def window_at(x: int, y: int) -> int:
    """Return the top-level window that gets a click at a screen position, 0 if there is none."""
    handle = win32gui.WindowFromPoint((x, y))
    return win32gui.GetAncestor(handle, win32con.GA_ROOT) if handle else 0


def is_fully_visible(window: WindowInfo) -> bool:
    """Conservatively check the screen bounds and every potentially covering window.

    Only the overlay of this server does not count: it is hidden while the screen is read.
    """
    box = window.bounding_box
    if not any(
        display.rect.left <= box.left
        and display.rect.top <= box.top
        and display.rect.right >= box.right
        and display.rect.bottom >= box.bottom
        for display in uia.GetDisplays()
    ):
        return False
    for handle in top_level_handles():
        if handle == window.handle:
            return get_frame_box(handle) == box and not win32gui.IsIconic(handle)
        try:
            if win32gui.IsWindowVisible(handle) and not win32gui.IsIconic(handle):
                if win32gui.GetClassName(handle).startswith(_OVERLAY_CLASS_PREFIX):
                    continue
                if not _is_cloaked(handle) and _overlap_area(get_frame_box(handle), box):
                    return False
        except win32gui.error:
            return False
    return False


def windows_in_region(windows: list[WindowInfo], region: BoundingBox) -> list[WindowInfo]:
    """Return the windows that reach into *region*, with their full size and position."""
    return [
        window
        for window in windows
        if window.status != Status.MINIMIZED and _overlap_area(window.bounding_box, region) > 0
    ]


def windows_to_string(windows: list[WindowInfo]) -> str:
    """Render windows as a table, in the order given."""
    if not windows:
        return "No windows found"
    headers = [
        "Name",
        "Process",
        "PID",
        "Status",
        "Left",
        "Top",
        "Width",
        "Height",
        "Visible",
        "Owner",
        "Handle",
    ]
    return tabulate(
        [window.to_row() for window in windows],
        headers=headers,
        tablefmt="simple",
        disable_numparse=True,
    )
