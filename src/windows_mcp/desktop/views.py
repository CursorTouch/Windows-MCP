from windows_mcp.tree.host_process import FOCUSED_HOST_WINDOW_NOTE, host_windows_note
from windows_mcp.tree.views import TreeState, BoundingBox
from dataclasses import dataclass, field
from tabulate import tabulate
from PIL.Image import Image
from typing import TYPE_CHECKING
from enum import Enum

if TYPE_CHECKING:
    from windows_mcp.desktop.window_list import WindowInfo


class Browser(Enum):
    CHROME = "chrome"
    EDGE = "msedge"
    FIREFOX = "firefox"
    BRAVE = "brave"
    COMET = "comet"
    OPERA = "opera"
    VIVALDI = "vivaldi"

    @classmethod
    def has_process(cls, process_name: str) -> bool:
        if not hasattr(cls, "_process_names"):
            cls._process_names = {f"{b.value}.exe" for b in cls}
        return process_name.lower() in cls._process_names


class Status(Enum):
    MAXIMIZED = "Maximized"
    MINIMIZED = "Minimized"
    NORMAL = "Normal"
    HIDDEN = "Hidden"


@dataclass
class Window:
    name: str
    is_browser: bool
    depth: int
    status: Status
    bounding_box: BoundingBox
    handle: int
    process_id: int

    def to_row(self):
        return [
            self.name,
            self.depth,
            self.status.value,
            self.bounding_box.width,
            self.bounding_box.height,
            self.handle,
        ]


@dataclass
class Size:
    width: int
    height: int

    def to_string(self):
        return f"({self.width},{self.height})"


@dataclass
class Display:
    index: int
    device_name: str
    bounding_box: BoundingBox
    primary: bool


@dataclass
class DesktopState:
    active_desktop: dict
    all_desktops: list[dict]
    active_window: Window | None
    windows: list[Window]
    screenshot: Image | None = None
    cursor_position: tuple[int, int] | None = None
    screenshot_original_size: Size | None = None
    screenshot_scale: float | None = None
    screenshot_region: BoundingBox | None = None
    screenshot_displays: list[int] | None = None
    available_displays: list[Display] | None = None
    screenshot_backend: str | None = None
    tree_state: TreeState | None = None
    capture_sec: float = 0.0
    # Windows of the program that launched the server, left out of `windows` on purpose.
    # The one in front is not counted here: `active_window_is_host` stands for it.
    host_windows_not_listed: int = 0
    active_window_is_host: bool = False
    #: Windows read with Win32, for captures without the UI tree. None if they were not read.
    window_list: "list[WindowInfo] | None" = None
    #: Set when one window was captured (window=...). window_list then holds the matches.
    captured_window: "WindowInfo | None" = None
    #: What the caller has to know about a window capture, one line each.
    capture_notes: list[str] = field(default_factory=list)

    def active_desktop_to_string(self):
        desktop_name = self.active_desktop.get("name")
        headers = ["Name"]
        return tabulate([[desktop_name]], headers=headers, tablefmt="simple")

    def desktops_to_string(self):
        headers = ["Name"]
        rows = [[desktop.get("name")] for desktop in self.all_desktops]
        return tabulate(rows, headers=headers, tablefmt="simple")

    def active_window_to_string(self):
        if not self.active_window:
            if self.active_window_is_host:
                return FOCUSED_HOST_WINDOW_NOTE
            return "No active window found"
        headers = ["Name", "Depth", "Status", "Width", "Height", "Handle"]
        return tabulate([self.active_window.to_row()], headers=headers, tablefmt="simple")

    def windows_to_string(self):
        note = host_windows_note(self.host_windows_not_listed)
        if not self.windows:
            return note or "No windows found"
        headers = ["Name", "Depth", "Status", "Width", "Height", "Handle"]
        rows = [window.to_row() for window in self.windows]
        table = tabulate(rows, headers=headers, tablefmt="simple")
        return f"{table}\n{note}" if note else table
