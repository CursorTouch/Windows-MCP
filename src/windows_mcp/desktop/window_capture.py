"""Capture a window and its menus without activating or restoring it.

Probe the target before rendering. Run PrintWindow in a disposable process so a
window that stops responding during rendering cannot block the server.
"""

import ctypes
import subprocess
import sys
import time
from pathlib import Path
from collections.abc import Callable
from ctypes import wintypes
from dataclasses import dataclass, field

import win32api
import win32con
import win32gui
from PIL import Image

from windows_mcp.desktop.views import Status
from windows_mcp.desktop.window_list import WindowInfo, is_fully_visible
from windows_mcp.tree.views import BoundingBox

__all__ = ["ScreenCopyDisabled", "WindowCapture", "capture_window", "open_menus_of", "union_box"]

#: A program that does not answer a message for this long is treated as hung.
_ANSWER_TIMEOUT_MS = 2000
#: Longest time for one window or menu to draw itself.
_DRAW_TIMEOUT = 3.0
#: Longest time for a whole call: the window and every open menu, asked and drawn.
_CALL_TIMEOUT = 5.0
#: A submenu touches the menu it belongs to. Menus further away belong to something else.
_MENU_GAP = 4
_PER_MONITOR_AWARE = 2
_ERROR_ACCESS_DENIED = 5
_ERROR_INVALID_WINDOW_HANDLE = 1400
_STORE_TITLE_BAR_HEIGHT = 40


# Libraries of its own, so that the argument types do not change those of other modules.
_user32 = ctypes.WinDLL("user32", use_last_error=True)
_shcore = ctypes.WinDLL("shcore")
_user32.IsHungAppWindow.argtypes = [wintypes.HWND]
_user32.SendMessageTimeoutW.argtypes = [
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM,
    wintypes.UINT,
    wintypes.UINT,
    ctypes.POINTER(ctypes.c_size_t),
]
_user32.SendMessageTimeoutW.restype = wintypes.LPARAM
_user32.GetWindowDpiAwarenessContext.argtypes = [wintypes.HWND]
_user32.GetWindowDpiAwarenessContext.restype = ctypes.c_void_p
_user32.GetAwarenessFromDpiAwarenessContext.argtypes = [ctypes.c_void_p]
_user32.GetDpiForWindow.argtypes = [wintypes.HWND]
_user32.GetDpiForWindow.restype = wintypes.UINT
_shcore.GetDpiForMonitor.argtypes = [
    wintypes.HMONITOR,
    ctypes.c_int,
    ctypes.POINTER(wintypes.UINT),
    ctypes.POINTER(wintypes.UINT),
]
GrabScreen = Callable[[BoundingBox], Image.Image]


class ScreenCopyDisabled(ValueError):
    """The requested window needs a screen copy, which this session forbids."""


@dataclass
class WindowCapture:
    """The picture of a window and where it belongs on the screen.

    Attributes:
        image: The picture, one image pixel per screen pixel.
        window: The captured window.
        bounding_box: The part of the screen the picture shows: the window and its open menus.
        menus: Open menus of the window that are in the picture.
        from_screen: True if pixels of the screen were copied instead of letting the window
            draw itself.
        notes: What the caller has to know about this picture.
    """

    image: Image.Image
    window: WindowInfo
    bounding_box: BoundingBox
    menus: list[WindowInfo] = field(default_factory=list)
    from_screen: bool = False
    notes: list[str] = field(default_factory=list)

    @property
    def is_minimized(self) -> bool:
        """True if the window is minimized, so the picture shows no place on the screen."""
        return self.window.status == Status.MINIMIZED


def union_box(boxes: list[BoundingBox]) -> BoundingBox:
    """Return the smallest box around *boxes*."""
    left, top = min(box.left for box in boxes), min(box.top for box in boxes)
    right, bottom = max(box.right for box in boxes), max(box.bottom for box in boxes)
    return BoundingBox(
        left=left, top=top, right=right, bottom=bottom, width=right - left, height=bottom - top
    )


def is_hung(handle: int, deadline: float) -> bool:
    """True if the program of a window does not handle messages right now.

    Windows itself only says so after about 5 seconds (IsHungAppWindow), and PrintWindow would
    already block before that. A program that is fine answers within a millisecond. *deadline* is
    the end of the whole call (:func:`time.monotonic`); it shortens the wait, but not to zero.
    """
    if _user32.IsHungAppWindow(handle):
        return True
    remaining_ms = int(1000 * (deadline - time.monotonic()))
    ctypes.set_last_error(0)
    if _user32.SendMessageTimeoutW(
        handle,
        win32con.WM_NULL,
        0,
        0,
        win32con.SMTO_ABORTIFHUNG,
        max(1, min(_ANSWER_TIMEOUT_MS, remaining_ms)),
        ctypes.byref(ctypes.c_size_t()),
    ):
        return False
    # A window that may not be asked (higher rights) or has just closed is not hung.
    return ctypes.get_last_error() not in (_ERROR_ACCESS_DENIED, _ERROR_INVALID_WINDOW_HANDLE)


def _own_size(handle: int, width: int, height: int) -> tuple[int, int]:
    """Return the size at which a window draws itself, for its size on the screen.

    Windows enlarges programs that do not support the scaling of their display. Such a program
    still draws at its own, smaller size: 900x600 for a window that covers 1350x900 at 150 %.
    """
    context = _user32.GetWindowDpiAwarenessContext(handle)
    if _user32.GetAwarenessFromDpiAwarenessContext(context) == _PER_MONITOR_AWARE:
        return width, height
    display = win32api.MonitorFromWindow(handle, win32con.MONITOR_DEFAULTTONEAREST)
    display_dpi = wintypes.UINT()
    if _shcore.GetDpiForMonitor(
        int(display), 0, ctypes.byref(display_dpi), ctypes.byref(wintypes.UINT())
    ):
        return width, height
    window_dpi = _user32.GetDpiForWindow(handle) or display_dpi.value
    factor = window_dpi / display_dpi.value
    return round(width * factor), round(height * factor)


def _print_window(handle: int, width: int, height: int, deadline: float) -> Image.Image | None:
    """Render in a disposable process because PrintWindow has no timeout."""
    if width <= 0 or height <= 0:
        return None
    worker = Path(__file__).with_name("_print_worker.py")
    timeout = min(_DRAW_TIMEOUT, deadline - time.monotonic())
    try:
        if timeout <= 0:
            raise subprocess.TimeoutExpired(worker.name, 0)
        result = subprocess.run(
            [sys._base_executable, "-I", "-S", str(worker), str(handle), str(width), str(height)],
            # Not the server's own stdin: over stdio a read can be pending on that pipe, and
            # Python then hangs while it starts.
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            timeout=timeout,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except subprocess.TimeoutExpired as error:
        raise ValueError("The window did not finish drawing in time.") from error
    if result.returncode or len(result.stdout) != width * height * 4:
        return None
    return Image.frombytes("RGB", (width, height), result.stdout, "raw", "BGRX")


def _draw_window(handle: int, frame: BoundingBox, deadline: float) -> Image.Image | None:
    """Return the visible frame of a window as it draws itself, in screen pixels."""
    left, top, right, bottom = win32gui.GetWindowRect(handle)
    image = _print_window(handle, *_own_size(handle, right - left, bottom - top), deadline)
    if image is None:
        return None
    if image.size != (right - left, bottom - top):
        image = image.resize((right - left, bottom - top), Image.Resampling.LANCZOS)
    # PrintWindow draws the invisible resize border too.
    return image.crop((frame.left - left, frame.top - top, frame.right - left, frame.bottom - top))


def _is_blank(image: Image.Image) -> bool:
    """True for a single color all over, which is what a window that cannot be drawn gives."""
    return all(low == high for low, high in image.resize((32, 32)).convert("RGB").getextrema())


def _capture_one(
    window: WindowInfo, grab_screen: GrabScreen | None, *, hung: bool, deadline: float
) -> tuple[Image.Image, bool]:
    """Prefer window pixels. Read the screen only when the target is unobstructed."""
    if not hung:
        image = _draw_window(window.handle, window.bounding_box, deadline)
        if image is not None and not _is_blank(image):
            return image, False
    if grab_screen is None:
        raise ScreenCopyDisabled(
            "The window did not draw itself, and copying it from the screen is not allowed "
            "while access is limited to certain applications."
        )
    if window.visible_percent < 100 or not is_fully_visible(window):
        raise ValueError("The window cannot be captured while it is covered or off screen.")
    image = grab_screen(window.bounding_box)
    if not is_fully_visible(window):
        raise ValueError("The target moved or became covered during capture.")
    return image, True


def open_menus_of(window: WindowInfo, windows: list[WindowInfo]) -> list[WindowInfo]:
    """Return the open menus of a window, front to back.

    An open menu is a top-level window of its own. It belongs to *window* if it is in front of it,
    has the same process or owner and touches it or another of its menus.
    """

    def touch(a: BoundingBox, b: BoundingBox) -> bool:
        return (
            a.left - _MENU_GAP < b.right
            and b.left - _MENU_GAP < a.right
            and a.top - _MENU_GAP < b.bottom
            and b.top - _MENU_GAP < a.bottom
        )

    candidates = [
        other
        for other in windows
        if other.is_menu
        and other.z_order < window.z_order
        and other.status != Status.MINIMIZED
        and (other.process_id == window.process_id or other.owner == window.handle)
    ]
    boxes = [window.bounding_box]
    menus: list[WindowInfo] = []
    while found := [
        menu
        for menu in candidates
        if menu not in menus and any(touch(menu.bounding_box, box) for box in boxes)
    ]:
        menus += found
        boxes += [menu.bounding_box for menu in found]
    return sorted(menus, key=lambda menu: menu.z_order)


def _describe(window: WindowInfo) -> str:
    return f'"{window.title or window.process_name}"'


def capture_window(
    window: WindowInfo, windows: list[WindowInfo], grab_screen: GrabScreen | None
) -> WindowCapture:
    """Take a picture of one window with its open menus, without changing the desktop.

    Try a minimized window at its normal size without showing or activating it. All waiting for
    the program together takes at most ``_CALL_TIMEOUT`` seconds, however many menus are open.

    Args:
        window: The window to capture, from :func:`list_windows`.
        windows: The whole list it comes from.
        grab_screen: Copies a part of the screen, for windows that do not draw themselves.
            Pass None to forbid copying from the screen, even for a fully visible window.

    Returns:
        The picture and its position.

    Raises:
        ValueError: If no picture of the window can be taken. The message says why.
    """
    deadline = time.monotonic() + _CALL_TIMEOUT
    minimized = window.status == Status.MINIMIZED
    hung = is_hung(window.handle, deadline)
    if hung and (minimized or window.visible_percent < 100):
        # The screen still shows the last state of a hung program, but only where nothing covers
        # it. A picture of other windows would mislead.
        raise ValueError(f"{_describe(window)} is not answering right now. Try again in a moment.")
    if not minimized:
        return _capture_shown(window, windows, grab_screen, hung=hung, deadline=deadline)

    left, top, right, bottom = win32gui.GetWindowPlacement(window.handle)[4]
    width, height = right - left, bottom - top
    image = _print_window(window.handle, width, height, deadline)
    if image is None or _is_blank(image) or _shows_only_a_title_bar(image):
        raise ValueError(_cannot_show(window))
    box = BoundingBox(left=0, top=0, right=width, bottom=height, width=width, height=height)
    capture = WindowCapture(image=image, window=window, bounding_box=box)
    capture.notes.append(
        "The window is minimized. This is how it looks right now, but it is not on the screen, so "
        'its pixels are no click coordinates. App mode="switch" brings it to the front.'
    )
    return capture


def _cannot_show(window: WindowInfo) -> str:
    return (
        f"{_describe(window)} does not show itself while it is minimized. "
        'Bring it to the front with App mode="switch" first.'
    )


def _shows_only_a_title_bar(image: Image.Image) -> bool:
    """Reject uniform client areas when a minimized app draws only its title bar."""
    if image.height <= 2 * _STORE_TITLE_BAR_HEIGHT:
        return False
    return _is_blank(image.crop((0, 2 * _STORE_TITLE_BAR_HEIGHT, image.width, image.height)))


def _capture_shown(
    window: WindowInfo,
    windows: list[WindowInfo],
    grab_screen: GrabScreen | None,
    *,
    hung: bool,
    deadline: float,
) -> WindowCapture:
    """Capture a window that is not minimized, with its open menus on top."""
    image, from_screen = _capture_one(window, grab_screen, hung=hung, deadline=deadline)
    if _is_blank(image):
        raise ValueError(f"{_describe(window)} shows nothing that can be captured right now.")
    notes = []
    if hung:
        notes.append("The program is not answering right now; the picture shows its last state.")
    elif from_screen:
        notes.append("The window did not draw itself. The picture was copied from the screen.")

    menus = open_menus_of(window, windows)
    box = union_box([window.bounding_box, *(menu.bounding_box for menu in menus)])
    if menus:
        canvas = Image.new("RGB", (box.width, box.height), (48, 48, 48))
        canvas.paste(
            image, (window.bounding_box.left - box.left, window.bounding_box.top - box.top)
        )
        for menu in reversed(menus):  # Back to front.
            menu_hung = hung or is_hung(menu.handle, deadline)
            menu_image, _ = _capture_one(menu, grab_screen, hung=menu_hung, deadline=deadline)
            canvas.paste(
                menu_image, (menu.bounding_box.left - box.left, menu.bounding_box.top - box.top)
            )
        image = canvas
        notes.append("Open menus are included.")
    return WindowCapture(
        image=image,
        window=window,
        bounding_box=box,
        menus=menus,
        from_screen=from_screen,
        notes=notes,
    )
