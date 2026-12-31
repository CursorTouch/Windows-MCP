"""The Win32 window list: what is listed, where each window is and how much of it is visible.

Screenshot uses it to name the open windows without UI Automation, which a busy program can
hold for seconds. The Win32 calls are faked here, so the cases do not depend on the machine:
several displays, menus, dialogs, Store apps and windows that cover each other.
"""

from dataclasses import dataclass, field
from types import SimpleNamespace

import pytest
import win32con

from windows_mcp.desktop import window_list
from windows_mcp.desktop.views import Status
from windows_mcp.desktop.window_list import list_windows, windows_in_region, windows_to_string
from windows_mcp.tree.views import BoundingBox
from windows_mcp.uia import DisplayInfo, Rect

OWN_PID = 4242
OVERLAPPED = win32con.WS_OVERLAPPEDWINDOW
PRIMARY = DisplayInfo(
    index=0, device_name=r"\\.\DISPLAY1", rect=Rect(0, 0, 1920, 1080), primary=True
)


def box(left: int, top: int, right: int, bottom: int) -> BoundingBox:
    return BoundingBox(
        left=left, top=top, right=right, bottom=bottom, width=right - left, height=bottom - top
    )


@dataclass
class FakeWindow:
    """A window as Win32 would report it."""

    handle: int
    rect: tuple[int, int, int, int] = (100, 100, 900, 700)
    title: str = "Window"
    class_name: str = "AppClass"
    pid: int = 10
    visible: bool = True
    cloaked: bool = False
    minimized: bool = False
    maximized: bool = False
    owner: int = 0
    style: int = OVERLAPPED
    extended_style: int = 0
    closes: bool = False
    system: bool = False  # EnumWindows leaves it out, like the start menu or "Open with".
    children: dict[str, "FakeWindow"] = field(default_factory=dict)


class FakeDesktop:
    """Answers the Win32 calls of window_list for a list of fake windows, front to back."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.windows: list[FakeWindow] = []
        self.displays = [PRIMARY]
        self.foreground = 0
        self.walk_ends_at = -1
        self.process_names: dict[int, str] = {}
        real = window_list.win32gui

        def enum_windows(callback, extra) -> None:
            for window in self.windows:
                if not window.system:
                    callback(window.handle, extra)

        def find_child(parent, after, class_name, title) -> int:
            if not parent:  # The top-level windows, one after the other.
                handles = [window.handle for window in self.windows]
                if after == self.walk_ends_at:
                    raise real.error(1400, "FindWindowEx", "Invalid window handle")
                index = handles.index(after) + 1 if after else 0
                return handles[index] if index < len(handles) else 0
            child = self[parent].children.get(class_name)
            return child.handle if child else 0

        win32gui = SimpleNamespace(
            error=real.error,
            EnumWindows=enum_windows,
            IsWindow=lambda handle: any(window.handle == handle for window in self.windows),
            GetAncestor=lambda handle, _: handle,
            GetForegroundWindow=lambda: self.foreground,
            IsWindowVisible=lambda handle: self[handle].visible,
            IsIconic=lambda handle: self[handle].minimized,
            GetClassName=lambda handle: self.alive(handle).class_name,
            GetWindowText=lambda handle: self.alive(handle).title,
            GetWindow=lambda handle, _: self[handle].owner,
            GetWindowLong=lambda handle, index: (
                self[handle].style if index == win32con.GWL_STYLE else self[handle].extended_style
            ),
            FindWindowEx=find_child,
        )
        monkeypatch.setattr(window_list, "win32gui", win32gui)
        monkeypatch.setattr(
            window_list,
            "win32process",
            SimpleNamespace(GetWindowThreadProcessId=lambda handle: (1, self[handle].pid)),
        )
        monkeypatch.setattr(window_list, "_is_cloaked", lambda handle: self[handle].cloaked)
        monkeypatch.setattr(window_list, "get_frame_box", lambda handle: box(*self[handle].rect))
        monkeypatch.setattr(window_list.uia, "IsZoomed", lambda handle: self[handle].maximized)
        monkeypatch.setattr(window_list.uia, "GetDisplays", lambda: self.displays)
        monkeypatch.setattr(window_list.os, "getpid", lambda: OWN_PID)
        monkeypatch.setattr(
            window_list, "_process_name", lambda pid, _: self.process_names.get(pid, "app.exe")
        )
        monkeypatch.delenv("WINDOWS_MCP_EXCLUDE_PROCESSES", raising=False)

    def __getitem__(self, handle: int) -> FakeWindow:
        everything = [*self.windows, *(c for w in self.windows for c in w.children.values())]
        return next(window for window in everything if window.handle == handle)

    def alive(self, handle: int) -> FakeWindow:
        if self[handle].closes:
            raise window_list.win32gui.error(1400, "GetClassName", "Invalid window handle.")
        return self[handle]


@pytest.fixture
def desktop(monkeypatch: pytest.MonkeyPatch) -> FakeDesktop:
    return FakeDesktop(monkeypatch)


def handles() -> list[int]:
    return [window.handle for window in list_windows()]


def visible() -> dict[int, int]:
    return {window.handle: window.visible_percent for window in list_windows()}


def test_windows_are_listed_front_to_back(desktop: FakeDesktop) -> None:
    desktop.windows = [FakeWindow(3, title="Front"), FakeWindow(1, pid=7), FakeWindow(2)]
    desktop.foreground = 1
    desktop.process_names = {7: "vlc.exe"}

    windows = list_windows()

    assert [(w.handle, w.z_order) for w in windows] == [(3, 0), (1, 1), (2, 2)]
    assert [w.is_foreground for w in windows] == [False, True, False]
    assert (windows[0].title, windows[0].bounding_box) == ("Front", box(100, 100, 900, 700))
    assert (windows[1].process_id, windows[1].process_name) == (7, "vlc.exe")


@pytest.mark.parametrize(
    "window",
    [
        pytest.param(FakeWindow(1, visible=False), id="hidden"),
        pytest.param(FakeWindow(1, cloaked=True), id="other-virtual-desktop-or-suspended"),
        pytest.param(FakeWindow(1, pid=OWN_PID), id="overlay-of-this-server"),
        pytest.param(
            FakeWindow(1, class_name="WindowsMCPControl_0_top_1bf"), id="overlay-of-another-server"
        ),
        pytest.param(FakeWindow(1, rect=(0, 0, 16, 16)), id="tiny-helper"),
        pytest.param(FakeWindow(1, class_name="Progman"), id="wallpaper"),
        pytest.param(FakeWindow(1, class_name="SysShadow"), id="menu-shadow"),
        pytest.param(FakeWindow(1, class_name="Shell_TrayWnd"), id="taskbar"),
        pytest.param(FakeWindow(1, closes=True), id="closes-while-listing"),
    ],
)
def test_windows_nobody_works_with_are_left_out(desktop: FakeDesktop, window: FakeWindow) -> None:
    desktop.windows = [window, FakeWindow(2)]

    assert handles() == [2]


def test_status(desktop: FakeDesktop) -> None:
    desktop.windows = [
        FakeWindow(1),
        FakeWindow(2, maximized=True),
        # Windows parks minimized windows there, whatever their real position is.
        FakeWindow(3, minimized=True, rect=(-32000, -32000, -31840, -31972)),
    ]

    windows = list_windows()

    assert [w.status for w in windows] == [Status.NORMAL, Status.MAXIMIZED, Status.MINIMIZED]
    assert (windows[2].display, windows[2].visible_percent) == (None, 0)


@pytest.mark.parametrize(
    ("rect", "display"),
    [
        pytest.param((100, 100, 900, 700), 0, id="primary"),
        pytest.param((-1800, -300, -1000, 300), 1, id="left-of-primary"),
        pytest.param((100, -1300, 900, -700), 2, id="above-primary"),
        pytest.param((-300, 100, 900, 700), 0, id="spans-two-mostly-on-primary"),
        pytest.param((5000, 5000, 5800, 5600), None, id="off-screen"),
    ],
)
def test_display_with_negative_coordinates(
    desktop: FakeDesktop, rect: tuple[int, int, int, int], display: int | None
) -> None:
    desktop.displays = [
        PRIMARY,
        DisplayInfo(1, r"\\.\DISPLAY2", Rect(-1920, -400, 0, 680), False, scale=1.5),
        DisplayInfo(2, r"\\.\DISPLAY3", Rect(0, -1440, 2560, 0), False),
    ]
    desktop.windows = [FakeWindow(1, rect=rect)]

    assert list_windows()[0].display == display


def test_visible_share_of_covered_windows(desktop: FakeDesktop) -> None:
    desktop.windows = [
        FakeWindow(1, rect=(0, 0, 800, 800)),
        FakeWindow(2, rect=(400, 0, 1200, 800)),
        FakeWindow(3, rect=(100, 100, 700, 700)),
    ]

    assert visible() == {1: 100, 2: 50, 3: 0}


def test_visible_share_counts_only_what_is_on_a_display(desktop: FakeDesktop) -> None:
    # The second display starts 540 px lower: above it, the virtual screen has a gap.
    desktop.displays = [
        PRIMARY,
        DisplayInfo(1, r"\\.\DISPLAY2", Rect(1920, 540, 3840, 1620), False),
    ]
    desktop.windows = [
        FakeWindow(1, rect=(-400, 100, 400, 500)),
        FakeWindow(2, rect=(2000, 440, 2800, 640)),
    ]

    assert visible() == {1: 50, 2: 50}


@pytest.mark.parametrize(
    ("front", "share"),
    [
        pytest.param(FakeWindow(1), 0, id="normal-window"),
        pytest.param(FakeWindow(1, minimized=True), 100, id="minimized"),
        pytest.param(FakeWindow(1, cloaked=True), 100, id="other-virtual-desktop"),
        pytest.param(
            FakeWindow(1, extended_style=win32con.WS_EX_TRANSPARENT), 100, id="click-through"
        ),
        pytest.param(FakeWindow(1, class_name="Shell_TrayWnd"), 0, id="taskbar"),
    ],
)
def test_what_hides_a_window(desktop: FakeDesktop, front: FakeWindow, share: int) -> None:
    desktop.windows = [front, FakeWindow(2)]

    assert visible()[2] == share


def test_excluded_process_is_not_listed_but_still_covers(
    desktop: FakeDesktop, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("WINDOWS_MCP_EXCLUDE_PROCESSES", "Code.exe")
    desktop.process_names = {7: "code.exe"}
    desktop.windows = [FakeWindow(1, pid=7, title="secret.env"), FakeWindow(2)]

    assert visible() == {2: 0}


@pytest.mark.parametrize(
    ("window", "is_menu"),
    [
        pytest.param(
            FakeWindow(1, class_name="#32768", style=win32con.WS_POPUP), True, id="win32-menu"
        ),
        pytest.param(
            FakeWindow(1, class_name="Qt683QWindowPopupDropShadowSaveBits"), True, id="qt-menu"
        ),
        pytest.param(FakeWindow(1, class_name="ComboLBox"), True, id="combo-box-list"),
        pytest.param(
            FakeWindow(
                1, style=win32con.WS_POPUP, extended_style=win32con.WS_EX_NOACTIVATE, owner=9
            ),
            True,
            id="select-list-in-edge",
        ),
        pytest.param(
            FakeWindow(1, style=win32con.WS_POPUP, extended_style=win32con.WS_EX_TOPMOST, owner=2),
            True,
            id="menu-drawn-by-the-program",
        ),
        pytest.param(
            FakeWindow(1, style=win32con.WS_POPUP, owner=2), False, id="borderless-tool-window"
        ),
        pytest.param(
            FakeWindow(
                1,
                style=win32con.WS_POPUP | win32con.WS_CAPTION,
                extended_style=win32con.WS_EX_TOPMOST,
                owner=2,
            ),
            False,
            id="topmost-dialog",
        ),
    ],
)
def test_menus_and_owned_windows(desktop: FakeDesktop, window: FakeWindow, is_menu: bool) -> None:
    desktop.windows = [window, FakeWindow(2)]

    listed = list_windows()[0]

    assert (listed.is_menu, listed.owner) == (is_menu, window.owner)


@pytest.mark.parametrize("minimized", [False, True])
def test_store_app_is_listed_with_its_own_process(desktop: FakeDesktop, minimized: bool) -> None:
    desktop.process_names = {5: "ApplicationFrameHost.exe", 6: "CalculatorApp.exe"}
    core = FakeWindow(
        9, title="Calculator", class_name="Windows.UI.Core.CoreWindow", pid=6, visible=False
    )
    frame = FakeWindow(
        1, title="Calculator", class_name="ApplicationFrameWindow", pid=5, minimized=minimized
    )
    if minimized:
        # The app's window leaves its frame. A window closing meanwhile must not end the search.
        desktop.windows = [frame, FakeWindow(8, visible=False, closes=True), core]
    else:
        frame.children = {core.class_name: core}
        desktop.windows = [frame]

    windows = list_windows()

    assert [(w.handle, w.process_id, w.process_name) for w in windows] == [
        (1, 6, "CalculatorApp.exe")
    ]


@pytest.mark.parametrize("excluded", ["applicationframehost.exe", "CalculatorApp.exe"])
def test_store_app_is_left_out_if_its_frame_or_the_app_is_excluded(
    desktop: FakeDesktop, monkeypatch: pytest.MonkeyPatch, excluded: str
) -> None:
    monkeypatch.setenv("WINDOWS_MCP_EXCLUDE_PROCESSES", excluded)
    core = FakeWindow(2, title="Calculator", class_name="Windows.UI.Core.CoreWindow", pid=20)
    frame = FakeWindow(1, title="Calculator", class_name="ApplicationFrameWindow", pid=10)
    frame.children = {core.class_name: core}
    desktop.windows = [frame, FakeWindow(3, pid=30)]
    desktop.process_names = {10: "ApplicationFrameHost.exe", 20: "CalculatorApp.exe"}

    assert visible() == {3: 0}


@pytest.mark.parametrize("error", [ValueError("pid must be a positive integer"), OSError()])
def test_unreadable_process_does_not_cost_the_list(
    monkeypatch: pytest.MonkeyPatch, error: Exception
) -> None:
    def fail(process_id: int) -> None:
        raise error

    monkeypatch.setattr(window_list.psutil, "Process", fail)
    cache: dict[int, str] = {}

    assert window_list._process_name(-1, cache) == ""
    assert cache == {-1: ""}


def test_store_frame_without_an_app_keeps_its_own_process(desktop: FakeDesktop) -> None:
    desktop.windows = [FakeWindow(1, class_name="ApplicationFrameWindow", pid=5)]

    assert list_windows()[0].process_id == 5


def test_frame_box_falls_back_to_the_window_rect(monkeypatch: pytest.MonkeyPatch) -> None:
    failing_dwm = SimpleNamespace(DwmGetWindowAttribute=lambda *_: -2147024890)
    monkeypatch.setattr(window_list, "_dwmapi", failing_dwm)
    monkeypatch.setattr(window_list.win32gui, "GetWindowRect", lambda _: (-7, 0, 807, 607))

    assert window_list.get_frame_box(1) == box(-7, 0, 807, 607)


def test_windows_in_region_keep_their_full_position(desktop: FakeDesktop) -> None:
    desktop.windows = [
        FakeWindow(1, rect=(0, 0, 400, 400)),
        FakeWindow(2, rect=(500, 500, 900, 900)),
        FakeWindow(3, rect=(0, 0, 160, 28), minimized=True),
    ]

    inside = windows_in_region(list_windows(), box(300, 300, 450, 450))

    assert [(w.handle, w.bounding_box) for w in inside] == [(1, box(0, 0, 400, 400))]


def test_table_shows_no_position_for_minimized_windows(desktop: FakeDesktop) -> None:
    desktop.windows = [
        FakeWindow(11, title="", class_name="#32768", style=win32con.WS_POPUP, owner=12),
        FakeWindow(12, title="Player", rect=(-50, 100, 950, 700)),
        FakeWindow(13, title="Parked", minimized=True, rect=(-32000, -32000, -31840, -31972)),
    ]

    header, _, menu, player, parked = windows_to_string(list_windows()).splitlines()

    assert header.split() == (
        "Name Process PID Status Left Top Width Height Visible Owner Handle".split()
    )
    assert menu.split() == "(menu) app.exe 10 Normal 100 100 800 600 100% 12 11".split()
    assert player.split()[:8] == "Player app.exe 10 Normal -50 100 1000 600".split()
    assert parked.split() == "Parked app.exe 10 Minimized 0% 13".split()


def test_empty_table() -> None:
    assert windows_to_string([]) == "No windows found"


def test_thin_overlap_prevents_screen_copy(desktop: FakeDesktop) -> None:
    desktop.windows = [FakeWindow(9, rect=(0, 0, 30, 900)), FakeWindow(10, rect=(0, 0, 1600, 900))]
    target = next(window for window in list_windows() if window.handle == 10)
    assert target.visible_percent == 100
    assert not window_list.is_fully_visible(target)


def test_the_overlay_of_the_server_does_not_prevent_screen_copy(desktop: FakeDesktop) -> None:
    desktop.windows = [
        FakeWindow(9, rect=(0, 0, 1920, 30), class_name="WindowsMCPControl_top_1a2b"),
        FakeWindow(10, rect=(0, 0, 1600, 900)),
    ]
    target = next(window for window in list_windows() if window.handle == 10)

    assert window_list.is_fully_visible(target)


def test_windows_of_windows_itself_are_listed_in_z_order(desktop) -> None:
    desktop.windows = [
        FakeWindow(1, title="Front"),
        FakeWindow(2, title="", class_name="Open With", system=True),
        FakeWindow(3, title="Back"),
    ]
    windows = window_list.list_windows()
    assert [(window.handle, window.is_system) for window in windows] == [
        (1, False),
        (2, True),
        (3, False),
    ]
    assert [window_list.is_system_window(handle) for handle in (1, 2, 99)] == [False, True, False]


@pytest.mark.parametrize("class_name", ["Shell_SystemDim", "Shell_LightDismissOverlay"])
def test_the_dimming_of_windows_is_not_listed_and_hides_nothing(desktop, class_name) -> None:
    dim = FakeWindow(1, rect=(0, 0, 1920, 1080), class_name=class_name, system=True)
    desktop.windows = [dim, FakeWindow(2)]
    (window,) = window_list.list_windows()
    assert (window.handle, window.visible_percent) == (2, 100)


def test_a_window_that_closes_during_the_walk_does_not_shorten_the_list(desktop) -> None:
    desktop.windows = [FakeWindow(1), FakeWindow(2), FakeWindow(3)]
    desktop.walk_ends_at = 1
    assert [window.handle for window in window_list.list_windows()] == [1, 2, 3]


def test_a_closed_window_of_windows_itself_is_left_out_everywhere(desktop) -> None:
    start_menu = FakeWindow(1, title="Start", cloaked=True, system=True)
    store_app = FakeWindow(2, title="Settings", cloaked=True)  # As before: the callers decide.
    desktop.windows = [start_menu, store_app, FakeWindow(3)]
    assert window_list.top_level_handles() == [2, 3]
