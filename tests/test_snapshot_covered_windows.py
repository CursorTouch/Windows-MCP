"""With display= or region=, some windows are listed but not read.

These are a window that others hide completely, and a browser that is not in front (#660).
"""

from dataclasses import replace
from unittest.mock import MagicMock, patch

import pytest

from windows_mcp.desktop.service import Desktop
from windows_mcp.desktop.views import Status, Window
from windows_mcp.tree.views import BoundingBox, TreeState
from windows_mcp.uia import DisplayInfo, Rect

EDITOR, MAIL, CHAT, HOST, OVERLAY, TASKBAR, BROWSER, WEB_APP = range(1, 9)


def window(handle: int, name: str, box: tuple[int, int, int, int]) -> Window:
    left, top, right, bottom = box
    return Window(
        name=name,
        is_browser=handle in (BROWSER, WEB_APP),
        depth=0,
        status=Status.NORMAL,
        bounding_box=BoundingBox(left, top, right, bottom, right - left, bottom - top),
        handle=handle,
        process_id=handle,
    )


class Screen:
    """Two displays, 1000 pixels wide each, and windows given front to back."""

    def __init__(self, monkeypatch):
        self.stack: list[tuple[int, tuple[int, int, int, int]]] = []
        self.click_through: set[int] = set()
        self.desktop = Desktop.__new__(Desktop)
        self.desktop.tree = MagicMock()
        self.desktop.tree.get_state.side_effect = lambda *args, **kwargs: TreeState()
        self.desktop.get_displays = lambda: [
            DisplayInfo(index=0, device_name="1", rect=Rect(0, 0, 1000, 800), primary=True),
            DisplayInfo(index=1, device_name="2", rect=Rect(1000, 0, 2000, 800), primary=False),
        ]
        self.desktop.get_screen_box = lambda: BoundingBox(0, 0, 2000, 800, 2000, 800)
        self.desktop.get_cursor_location = lambda: (0, 0)
        self.desktop.get_foreground_host_window = lambda: None
        service = "windows_mcp.desktop.service."
        monkeypatch.setattr(service + "get_current_desktop", lambda: {"name": "Desktop 1"})
        monkeypatch.setattr(service + "get_all_desktops", lambda: [{"name": "Desktop 1"}])
        monkeypatch.setattr(service + "is_host_window", lambda handle: handle == HOST)
        monkeypatch.setattr(service + "win32gui.GetWindowRect", lambda h: dict(self.stack)[h])
        monkeypatch.setattr(service + "win32gui.WindowFromPoint", self.window_from_point)
        monkeypatch.setattr(service + "win32gui.GetAncestor", lambda handle, _flag: handle)

    def window_from_point(self, point: tuple[int, int]) -> int:
        x, y = point
        for handle, (left, top, right, bottom) in self.stack:
            if handle not in self.click_through and left <= x < right and top <= y < bottom:
                return handle
        return 0

    def snapshot(self, *stack, active=None, **kwargs) -> tuple[set[int], TreeState]:
        """Return the handles whose tree is read, and the tree state."""
        self.stack = [(handle, box) for handle, _name, box in stack]
        apps = [
            replace(window(*entry), depth=depth)
            for depth, entry in enumerate(stack)
            if entry[0] in (EDITOR, MAIL, CHAT, BROWSER, WEB_APP)
        ]
        self.desktop.get_controls_handles = lambda: [handle for handle, _box in self.stack]
        self.desktop.get_windows = lambda controls_handles: (apps, {app.handle for app in apps})
        self.desktop.get_active_window = lambda windows: next(
            (app for app in apps if app.handle == active),
            # Like the real one for a window that isn't in the list, such as the taskbar.
            next((window(*entry) for entry in stack if entry[0] == active), None),
        )
        state = self.desktop.get_state(use_annotation=False, **({"display_indices": [0]} | kwargs))
        front, others = self.desktop.tree.get_state.call_args.args[:2]
        return {front, *others} - {None}, state.tree_state


@pytest.fixture
def screen(monkeypatch) -> Screen:
    return Screen(monkeypatch)


def test_window_behind_a_maximized_one_is_not_read(screen):
    read, tree = screen.snapshot(
        (EDITOR, "Editor", (-8, -8, 1008, 808)), (MAIL, "Mail", (100, 100, 900, 700)), active=EDITOR
    )
    assert read == {EDITOR}
    note = tree.semantic_tree_to_string()
    assert 'not read: "Mail" (handle 2)' in note and 'mode="switch"' in note


def test_two_windows_can_hide_a_third_one_together(screen):
    read, _ = screen.snapshot(
        (EDITOR, "Editor", (0, 0, 500, 800)),
        (CHAT, "Chat", (500, 0, 1000, 800)),
        (MAIL, "Mail", (100, 100, 900, 700)),
    )
    assert read == {EDITOR, CHAT}


@pytest.mark.parametrize(
    "front", [(120, 100, 900, 700), (100, 100, 900, 690), (300, 300, 500, 500)]
)
def test_window_of_which_a_part_can_be_seen_is_read(screen, front):
    read, tree = screen.snapshot(
        (EDITOR, "Editor", front), (MAIL, "Mail", (100, 100, 900, 700)), active=EDITOR
    )
    assert read == {EDITOR, MAIL}
    assert "not read" not in tree.semantic_tree_to_string()


def test_only_the_selected_area_counts(screen):
    """Mail reaches into the second display, where nothing is in front of it."""
    stack = ((EDITOR, "Editor", (0, 0, 1000, 800)), (MAIL, "Mail", (500, 100, 1500, 700)))
    assert screen.snapshot(*stack, active=EDITOR)[0] == {EDITOR}
    assert screen.snapshot(*stack, active=EDITOR, display_indices=[1])[0] == {MAIL}
    assert screen.snapshot(*stack, active=EDITOR, display_indices=[0, 1])[0] == {EDITOR, MAIL}


def test_window_behind_the_host_window_is_not_read(screen):
    read, tree = screen.snapshot(
        (HOST, "Host", (0, 0, 1000, 800)), (MAIL, "Mail", (100, 100, 900, 700))
    )
    assert MAIL not in read
    assert 'not read: "Mail"' in tree.semantic_tree_to_string()


def test_a_window_that_is_not_listed_hides_nothing(screen):
    """A full-screen overlay may be transparent, so the window behind it is still read."""
    read, _ = screen.snapshot(
        (OVERLAY, "Overlay", (0, 0, 1000, 800)), (MAIL, "Mail", (100, 100, 900, 700))
    )
    assert MAIL in read


def test_a_hidden_window_that_the_call_asks_for_is_read(screen):
    read, tree = screen.snapshot(
        (EDITOR, "Editor", (0, 0, 1000, 800)),
        (MAIL, "Mail", (100, 100, 900, 700)),
        active=EDITOR,
        tree_window_name="Mail",
    )
    assert read == {MAIL}
    assert "not read" not in tree.semantic_tree_to_string()


def test_window_is_read_when_the_check_fails(screen):
    stack = ((EDITOR, "Editor", (0, 0, 1000, 800)), (MAIL, "Mail", (100, 100, 900, 700)))
    with patch("windows_mcp.desktop.service.win32gui.WindowFromPoint", side_effect=OSError):
        assert screen.snapshot(*stack, active=EDITOR)[0] == {EDITOR, MAIL}


FULL = (0, 0, 1000, 800)  # The first display
SECOND = (1000, 0, 2000, 800)
LEFT, RIGHT = (0, 0, 500, 800), (500, 0, 1000, 800)


def test_browser_beside_the_window_in_front_is_only_listed(screen):
    read, tree = screen.snapshot(
        (EDITOR, "Editor", LEFT), (BROWSER, "News", RIGHT), (MAIL, "Mail", RIGHT), active=EDITOR
    )
    assert read == {EDITOR}
    notes = tree.semantic_tree_to_string()
    assert 'not read: "News" (handle 7) — a browser' in notes
    assert all(way in notes for way in ("use_dom=True", 'mode="switch"', "region="))


def test_only_browsers_have_to_be_in_front(screen):
    stack = ((EDITOR, "Editor", LEFT), (MAIL, "Mail", RIGHT))
    assert screen.snapshot(*stack, active=EDITOR)[0] == {EDITOR, MAIL}


def test_browser_in_front_is_read_without_the_focus(screen):
    """The window in front counts, also if the client or the taskbar is above it."""
    read, tree = screen.snapshot(
        (TASKBAR, "Taskbar", (0, 760, 1000, 800)),
        (HOST, "Host", (0, 0, 400, 800)),
        (BROWSER, "News", FULL),
        (WEB_APP, "Calendar", (-100, 0, 1000, 850)),
    )
    assert BROWSER in read and WEB_APP not in read
    # Host windows are never read (see test_host_process_exclusion.py), only passed on.
    assert '"Calendar"' in tree.semantic_tree_to_string()


def test_each_display_has_its_own_window_in_front(screen):
    stack = ((EDITOR, "Editor", FULL), (BROWSER, "News", SECOND), (WEB_APP, "Calendar", SECOND))
    assert screen.snapshot(*stack, active=EDITOR, display_indices=[1])[0] == {BROWSER}
    assert screen.snapshot(*stack, active=EDITOR, display_indices=[0, 1])[0] == {EDITOR, BROWSER}
    both = [0, 0, 2000, 800]
    assert screen.snapshot(*stack, active=EDITOR, region=both)[0] == {EDITOR, BROWSER}


def test_region_around_a_browser_reads_it(screen):
    stack = ((EDITOR, "Editor", LEFT), (BROWSER, "News", RIGHT))
    assert screen.snapshot(*stack, active=EDITOR, region=[500, 0, 1000, 800])[0] == {BROWSER}
    assert screen.snapshot(*stack, active=EDITOR, region=[400, 0, 1000, 800])[0] == {EDITOR}


def test_region_wins_over_display(screen):
    stack = ((EDITOR, "Editor", FULL), (BROWSER, "News", SECOND))
    read, _ = screen.snapshot(
        *stack, active=EDITOR, region=[1000, 0, 2000, 800], display_indices=[0]
    )
    assert read == {BROWSER}


def test_border_of_a_maximized_window_is_not_in_front_on_the_next_display(screen, monkeypatch):
    """A maximized window reaches 8 pixels into the next display, where it isn't drawn."""
    frames = {EDITOR: FULL, BROWSER: SECOND}
    monkeypatch.setattr(
        Desktop,
        "_visible_frame",
        staticmethod(lambda w: window(1, "", frames[w.handle]).bounding_box),
    )
    read, _ = screen.snapshot(
        (EDITOR, "Editor", (-8, -8, 1008, 808)),
        (BROWSER, "News", (992, -8, 2008, 808)),
        active=EDITOR,
        display_indices=[1],
    )
    assert BROWSER in read


@pytest.mark.parametrize(("cloaked", "style"), [(True, 0), (False, 0x20)])
def test_window_that_cannot_be_seen_is_not_in_front(screen, monkeypatch, cloaked, style):
    """Windows Input Experience is cloaked, and clicks go through a transparent overlay."""
    screen.click_through = {CHAT}
    monkeypatch.setattr(Desktop, "_is_cloaked", staticmethod(lambda h: cloaked and h == CHAT))
    monkeypatch.setattr(
        "windows_mcp.desktop.service.win32gui.GetWindowLong",
        lambda handle, _index: style if handle == CHAT else 0,
    )
    read, _ = screen.snapshot((CHAT, "Text Input", FULL), (BROWSER, "News", (0, 0, 900, 700)))
    assert BROWSER in read


def test_window_in_front_counts_and_not_the_focus(screen):
    """A small window that stays on top is in front of the browser that has the focus."""
    stack = ((CHAT, "Chat", (700, 500, 1000, 800)), (BROWSER, "News", FULL))
    read, tree = screen.snapshot(*stack, active=BROWSER)
    assert read == {CHAT}
    assert 'not read: "News"' in tree.semantic_tree_to_string()
    assert screen.snapshot(*stack, active=BROWSER, region=[0, 0, 700, 800])[0] == {BROWSER}


def test_focused_browser_on_another_display_is_not_read(screen, monkeypatch):
    """The border of the maximized browser reaches into the display that is asked for."""
    frames = {BROWSER: FULL, EDITOR: SECOND}
    monkeypatch.setattr(
        Desktop,
        "_visible_frame",
        staticmethod(lambda w: window(1, "", frames[w.handle]).bounding_box),
    )
    stack = ((BROWSER, "News", (-8, -8, 1008, 808)), (EDITOR, "Editor", (992, -8, 2008, 808)))
    assert screen.snapshot(*stack, active=BROWSER, display_indices=[1])[0] == {EDITOR}
    assert screen.snapshot(*stack, active=BROWSER, display_indices=[0])[0] >= {BROWSER}


def test_focused_taskbar_is_not_the_window_in_front(screen):
    stack = ((TASKBAR, "Taskbar", (0, 760, 1000, 800)), (BROWSER, "News", FULL))
    assert screen.snapshot(*stack, active=TASKBAR)[0] == {TASKBAR, BROWSER}


def test_focused_browser_behind_a_host_window_that_stays_on_top_is_read(screen):
    stack = ((HOST, "Host", FULL), (BROWSER, "News", FULL))
    assert BROWSER in screen.snapshot(*stack, active=BROWSER)[0]


def test_hidden_window_is_not_the_window_in_front(screen):
    """The client hides the editor, so the browser is the first window that can be seen."""
    stack = ((HOST, "Host", LEFT), (EDITOR, "Editor", LEFT), (BROWSER, "News", RIGHT))
    read, _ = screen.snapshot(*stack)
    assert BROWSER in read and EDITOR not in read


def test_call_that_asks_for_a_browser_reads_it(screen):
    stack = ((EDITOR, "Editor", LEFT), (BROWSER, "News", RIGHT))
    for asked in ({"use_dom": True}, {"tree_window_name": "News"}):
        read, tree = screen.snapshot(*stack, active=EDITOR, **asked)
        assert BROWSER in read
        assert "not read" not in tree.semantic_tree_to_string()


def test_hidden_browser_gets_only_the_note_for_hidden_windows(screen):
    read, tree = screen.snapshot((EDITOR, "Editor", FULL), (BROWSER, "News", LEFT), active=EDITOR)
    assert read == {EDITOR}
    notes = tree.semantic_tree_to_string()
    assert "completely hidden" in notes and "a browser that is not in front" not in notes


def test_minimized_browser_gets_no_note(screen):
    minimized = (-32000, -32000, -31840, -31972)
    read, tree = screen.snapshot((BROWSER, "News", minimized), (EDITOR, "Editor", FULL))
    assert read == {EDITOR}
    assert "not read" not in tree.semantic_tree_to_string()


def test_without_display_or_region_only_the_window_in_front_is_read(screen):
    stack = ((EDITOR, "Editor", LEFT), (BROWSER, "News", RIGHT), (TASKBAR, "Taskbar", FULL))
    read, tree = screen.snapshot(*stack, active=EDITOR, display_indices=None)
    assert read == {EDITOR, TASKBAR}
    assert "not read" not in tree.semantic_tree_to_string()


def test_no_app_window_at_all(screen):
    assert screen.snapshot((TASKBAR, "Taskbar", FULL))[0] == {TASKBAR}
