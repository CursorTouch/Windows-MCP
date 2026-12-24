"""With display= or region=, a window that others hide completely is listed but not read."""

from unittest.mock import MagicMock, patch

import pytest

from windows_mcp.desktop.service import Desktop
from windows_mcp.desktop.views import Status, Window
from windows_mcp.tree.views import BoundingBox, TreeState
from windows_mcp.uia import DisplayInfo, Rect

EDITOR, MAIL, CHAT, HOST, OVERLAY, TASKBAR = 1, 2, 3, 4, 5, 6


def window(handle: int, name: str, box: tuple[int, int, int, int]) -> Window:
    left, top, right, bottom = box
    return Window(
        name=name,
        is_browser=False,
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
        self.desktop = Desktop.__new__(Desktop)
        self.desktop.tree = MagicMock()
        self.desktop.tree.get_state.side_effect = lambda *args, **kwargs: TreeState()
        self.desktop.get_displays = lambda: [
            DisplayInfo(index=0, device_name="1", rect=Rect(0, 0, 1000, 800), primary=True),
            DisplayInfo(index=1, device_name="2", rect=Rect(1000, 0, 2000, 800), primary=False),
        ]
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
            if left <= x < right and top <= y < bottom:
                return handle
        return 0

    def snapshot(self, *stack, active=None, **kwargs) -> tuple[set[int], TreeState]:
        """Return the handles whose tree is read, and the tree state."""
        self.stack = [(handle, box) for handle, _name, box in stack]
        apps = [window(*entry) for entry in stack if entry[0] in (EDITOR, MAIL, CHAT)]
        self.desktop.get_controls_handles = lambda: [handle for handle, _box in self.stack]
        self.desktop.get_windows = lambda controls_handles: (apps, {app.handle for app in apps})
        self.desktop.get_active_window = lambda windows: next(
            (app for app in apps if app.handle == active), None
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
