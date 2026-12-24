"""A browser that answers UI Automation too slowly isn't read by accident (#660)."""

import os
import sys
from unittest.mock import MagicMock

import pytest
import win32con
import win32gui

from windows_mcp.desktop.service import Desktop
from windows_mcp.desktop.views import Status, Window
from windows_mcp.tree.views import BoundingBox, TreeState
from windows_mcp.uia import DisplayInfo, Rect

SERVICE = "windows_mcp.desktop.service."
EDITOR, BROWSER, OTHER = 1, 2, 3
LEFT, RIGHT = (0, 0, 500, 800), (500, 0, 1000, 800)
WS_EX_TOOLWINDOW = 0x80


class Screen:
    """An editor and a browser, given front to back. The browser gets no WindowPattern in time."""

    def __init__(self, monkeypatch):
        self.stack = [EDITOR, BROWSER]
        self.boxes = {EDITOR: LEFT, BROWSER: RIGHT, OTHER: (600, 100, 800, 300)}
        self.titles = {EDITOR: "Editor", BROWSER: "News - Google Chrome", OTHER: ""}
        self.processes = {EDITOR: "notepad.exe", BROWSER: "chrome.exe", OTHER: "chrome.exe"}
        self.classes = {}
        self.owners = {}
        self.styles = {}
        self.cloaked = {}
        self.minimized = set()
        self.read_error = None
        self.focus = EDITOR
        desktop = self.desktop = Desktop.__new__(Desktop)
        desktop.tree = MagicMock()
        desktop.tree.get_state.side_effect = lambda *args, **kwargs: TreeState()
        desktop.get_displays = lambda: [
            DisplayInfo(index=0, device_name="1", rect=Rect(0, 0, 1000, 800), primary=True)
        ]
        desktop.get_screen_box = lambda: BoundingBox(0, 0, 1000, 800, 1000, 800)
        desktop.get_cursor_location = lambda: (0, 0)
        desktop.get_controls_handles = lambda: list(self.stack)
        desktop.get_foreground_host_window = lambda: None
        desktop.get_foreground_window = self.foreground
        desktop._read_window = self.read_window
        fakes = {
            "get_current_desktop": lambda: {"name": "Desktop 1"},
            "get_all_desktops": lambda: [{"name": "Desktop 1"}],
            "is_host_window": lambda handle: False,
            "_window_process_name": self.processes.get,
            "win32gui.GetWindow": lambda handle, _command: self.owners.get(handle, 0),
            "win32gui.GetClassName": lambda handle: self.classes.get(handle, "Chrome_WidgetWin_1"),
            "win32gui.GetWindowLong": lambda handle, _index: self.styles.get(handle, 0),
            "win32gui.GetWindowRect": self.boxes.__getitem__,
            "win32gui.WindowFromPoint": self.window_from_point,
            "win32gui.GetAncestor": lambda handle, _flag: handle,
            "win32process.GetWindowThreadProcessId": lambda handle: (1, 4000 + handle),
            "uia.IsIconic": lambda handle: handle in self.minimized,
            "uia.IsZoomed": lambda handle: False,
            "uia.GetForegroundWindow": lambda: self.focus,
            "uia.is_timeout_exception": lambda error: isinstance(error, TimeoutError),
        }
        for name, fake in fakes.items():
            monkeypatch.setattr(SERVICE + name, fake)
        monkeypatch.setattr(Desktop, "_whole_window_title", staticmethod(self.titles.get))
        monkeypatch.setattr(Desktop, "_is_cloaked", staticmethod(lambda h: h in self.cloaked))

    def window_from_point(self, point):
        x, y = point
        for handle in self.stack:
            left, top, right, bottom = self.boxes[handle]
            if left <= x < right and top <= y < bottom:
                return handle
        return 0

    def read_window(self, handle, depth):
        if handle != EDITOR:
            if self.read_error:
                raise self.read_error
            return None
        box = BoundingBox(*LEFT, 500, 800)
        return Window(
            name="Editor",
            is_browser=False,
            depth=depth,
            status=Status.NORMAL,
            bounding_box=box,
            handle=handle,
            process_id=1,
        )

    def foreground(self):
        if self.focus != EDITOR:
            raise TimeoutError
        return MagicMock(NativeWindowHandle=EDITOR, ClassName="Notepad")

    def snapshot(self, **kwargs):
        """Return the handles whose tree is read, and the state."""
        state = self.desktop.get_state(use_annotation=False, use_vision=False, **kwargs)
        front, others = self.desktop.tree.get_state.call_args.args[:2]
        return {front, *others} - {None}, state


@pytest.fixture
def screen(monkeypatch) -> Screen:
    return Screen(monkeypatch)


@pytest.mark.parametrize("error", [None, TimeoutError()])
def test_plain_snapshot_lists_the_slow_browser_like_any_other_window(screen, error):
    screen.read_error = error
    read, state = screen.snapshot()
    assert read == {EDITOR}
    listed = [(w.name, w.depth, w.status, w.handle, w.process_id) for w in state.windows]
    assert listed == [("News - Google Chrome", 1, Status.NORMAL, BROWSER, 4000 + BROWSER)]


def test_slow_browser_beside_the_window_in_front_gets_the_note(screen):
    read, state = screen.snapshot(display_indices=[0])
    assert read == {EDITOR}
    assert 'not read: "News - Google Chrome"' in state.tree_state.semantic_tree_to_string()


def test_slow_browser_in_front_is_read(screen):
    screen.stack = [BROWSER, EDITOR]
    assert BROWSER in screen.snapshot(display_indices=[0])[0]


def test_call_that_asks_for_the_slow_browser_reads_it(screen):
    assert BROWSER in screen.snapshot(display_indices=[0], use_dom=True)[0]
    assert BROWSER in screen.snapshot(region=[500, 0, 1000, 800])[0]
    assert BROWSER in screen.snapshot(tree_window_name="News")[0]


def test_slow_browser_with_the_focus_is_read(screen):
    """Also if the question which window has the focus runs into the time limit."""
    screen.stack = [BROWSER, EDITOR]
    screen.focus = BROWSER
    read, state = screen.snapshot()
    assert read == {BROWSER}
    assert state.active_window.name == "News - Google Chrome"


def test_browser_that_is_left_out_on_purpose_is_not_listed(screen, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(SERVICE + "is_host_window", lambda handle: handle == BROWSER)
        assert screen.snapshot()[1].windows == []
    monkeypatch.setenv("WINDOWS_MCP_EXCLUDE_PROCESSES", "Chrome.exe")
    assert screen.snapshot()[1].windows == []


def test_app_tool_does_not_wait_for_a_browser_that_does_not_answer(screen):
    screen.desktop.bring_window_to_top = MagicMock()
    screen.desktop.desktop_state = None
    message, status = screen.desktop.switch_app("News")
    assert status == 1
    assert "not found" in message
    screen.desktop.bring_window_to_top.assert_not_called()


def test_minimized_slow_browser_is_listed(screen):
    screen.minimized = {BROWSER}
    screen.boxes[BROWSER] = (-32000, -32000, -31840, -31972)
    read, state = screen.snapshot()
    assert read == {EDITOR}
    assert [window.status for window in state.windows] == [Status.MINIMIZED]


@pytest.mark.parametrize(
    "change",
    [
        {},  # A menu has no title.
        {"titles": "Extension", "owners": BROWSER},
        {"titles": "Profile error", "classes": "#32770"},
        {"titles": "Tooltip", "styles": WS_EX_TOOLWINDOW},
        {"titles": "Suspended", "cloaked": True},
        {"titles": "Empty", "boxes": (0, 0, 0, 0)},
        {"titles": "Widget", "processes": "widgets.exe"},
    ],
)
def test_other_unlisted_windows_are_still_read(screen, change):
    """Menus, popups and dialogs of a browser, and windows of other programs."""
    screen.stack = [OTHER, EDITOR, BROWSER]
    for name, value in change.items():
        getattr(screen, name)[OTHER] = value
    for area in ({}, {"display_indices": [0]}):
        read, state = screen.snapshot(**area)
        assert read == {OTHER, EDITOR}
        assert [window.handle for window in state.windows] == [BROWSER]


@pytest.mark.skipif(sys.platform != "win32", reason="Win32 windows")
def test_window_is_read_with_win32(monkeypatch):
    """The Win32 calls, with real windows of this process that are never shown."""
    monkeypatch.setattr(SERVICE + "_window_process_name", lambda handle: "msedge.exe")
    created = []

    def create(title, style=win32con.WS_OVERLAPPEDWINDOW, ex_style=0, owner=0):
        handle = win32gui.CreateWindowEx(
            ex_style, "Static", title, style, 10, 20, 300, 200, owner, 0, 0, None
        )
        created.append(handle)
        return handle

    read = Desktop.__new__(Desktop)._slow_browser_window
    try:
        main = create("News - Microsoft Edge")
        assert read(main, 3) == Window(
            name="News - Microsoft Edge",
            is_browser=True,
            depth=3,
            status=Status.NORMAL,
            bounding_box=BoundingBox(10, 20, 310, 220, 300, 200),
            handle=main,
            process_id=os.getpid(),
        )
        minimized = create("Mail", win32con.WS_OVERLAPPEDWINDOW | win32con.WS_MINIMIZE)
        assert read(minimized, 0).status == Status.MINIMIZED
        assert read(create(""), 0) is None
        assert read(create("Restore pages", win32con.WS_POPUP, owner=main), 0) is None
        assert read(create("Menu", win32con.WS_POPUP, win32con.WS_EX_TOOLWINDOW), 0) is None
    finally:
        for handle in reversed(created):
            if win32gui.IsWindow(handle):
                win32gui.DestroyWindow(handle)
