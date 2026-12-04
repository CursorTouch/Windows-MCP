"""Screenshot names the open windows, and never claims there are none when it did not look.

Its fast path (use_ui_tree=False) must not use UI Automation, which can hang on an unresponsive
app. Its answer used to print "No active window found" and "No windows found" with Visma and
Server Manager open on screen, which reads as a fact about the desktop. Snapshot with
use_ui_tree=False likewise printed "No elements" for a UI tree it never walked (#638). The
windows now come from Win32.
"""

from unittest.mock import MagicMock, call

import pytest
from PIL import Image

from windows_mcp.desktop import service
from windows_mcp.desktop.service import Desktop
from windows_mcp.desktop.views import Status
from windows_mcp.desktop.window_list import WindowInfo
from windows_mcp.tools import _snapshot_helpers as helpers
from windows_mcp.tree.views import BoundingBox
from windows_mcp.uia import DisplayInfo, Rect


def _box(left: int, top: int, right: int, bottom: int) -> BoundingBox:
    return BoundingBox(
        left=left, top=top, right=right, bottom=bottom, width=right - left, height=bottom - top
    )


def _window(handle: int, title: str, left: int, is_foreground: bool = False) -> WindowInfo:
    return WindowInfo(
        handle=handle,
        title=title,
        class_name="AppClass",
        process_id=handle,
        process_name="app.exe",
        status=Status.NORMAL,
        bounding_box=_box(left, 0, left + 400, 400),
        is_foreground=is_foreground,
    )


PLAYER = _window(1, "Player", 0, is_foreground=True)
EDITOR = _window(2, "Editor", 1000)


def _desktop(window_list: list[WindowInfo] | None) -> MagicMock:
    state = MagicMock()
    state.windows_to_string.return_value = "No windows found"
    state.active_window_to_string.return_value = "No active window found"
    state.tree_state.semantic_tree_to_string.return_value = "No elements"
    state.screenshot = None
    state.window_list = window_list
    desktop = MagicMock()
    desktop.get_state.return_value = state
    return desktop


def _capture(use_ui_tree: bool, window_list: list[WindowInfo] | None = None) -> dict[str, object]:
    return helpers.capture_desktop_state(
        _desktop(window_list),
        use_vision=False,
        use_dom=False,
        use_annotation=False,
        use_ui_tree=use_ui_tree,
        width_reference_line=None,
        height_reference_line=None,
        display=None,
        region=None,
        tool_name="test",
    )


def test_screenshot_path_lists_the_windows() -> None:
    result = _capture(use_ui_tree=False, window_list=[PLAYER, EDITOR])

    assert "Player" in result["active_window"]
    assert "Editor" not in result["active_window"]
    assert "Editor" in result["windows"]
    assert "Player" not in result["windows"]
    assert result["semantic_tree"] == helpers.UI_TREE_NOT_LISTED


def test_screenshot_path_without_a_focused_window() -> None:
    result = _capture(use_ui_tree=False, window_list=[EDITOR])

    assert result["active_window"] == "No active window found"


def test_screenshot_path_says_when_the_windows_could_not_be_read() -> None:
    result = _capture(use_ui_tree=False, window_list=None)

    assert result["windows"] == helpers.WINDOWS_NOT_LISTED
    assert result["active_window"] == helpers.WINDOWS_NOT_LISTED
    assert result["semantic_tree"] == helpers.UI_TREE_NOT_LISTED
    assert result["desktop_state"].tree_state.mock_calls == []


def test_snapshot_path_keeps_the_real_window_list() -> None:
    result = _capture(use_ui_tree=True)

    assert result["windows"] == "No windows found"
    assert result["active_window"] == "No active window found"
    assert result["semantic_tree"] == "No elements"
    assert result["desktop_state"].tree_state.mock_calls == [call.semantic_tree_to_string()]


@pytest.fixture
def desktop(monkeypatch: pytest.MonkeyPatch) -> Desktop:
    """A Desktop whose UI Automation calls fail the test, as they could hang in real life."""
    desktop = Desktop.__new__(Desktop)
    desktop.desktop_state = None
    desktop.tree = MagicMock()
    desktop.tree.screen_box = _box(0, 0, 1920, 1080)
    desktop.tree.get_state.side_effect = AssertionError("walks the UI tree")
    for name in ("get_controls_handles", "get_windows", "get_active_window"):
        setattr(desktop, name, MagicMock(side_effect=AssertionError(f"{name} uses UIA")))
    desktop.get_displays = lambda: [DisplayInfo(0, "DISPLAY1", Rect(0, 0, 1920, 1080), True)]
    desktop.get_screen_box = lambda: _box(0, 0, 1920, 1080)
    desktop.get_cursor_location = lambda: (10, 10)
    desktop.get_screenshot = MagicMock(return_value=Image.new("RGB", (1920, 1080)))
    monkeypatch.setattr(service, "get_current_desktop", lambda: {"name": "Desktop 1"})
    monkeypatch.setattr(service, "get_all_desktops", lambda: [{"name": "Desktop 1"}])
    return desktop


def _get_state(desktop: Desktop, region: list[int] | None = None):
    return desktop.get_state(
        use_vision=True, use_annotation=False, use_ui_tree=False, region=region
    )


def test_get_state_reads_the_windows_without_ui_automation(desktop, monkeypatch) -> None:
    monkeypatch.setattr(service.win32_windows, "list_windows", lambda: [PLAYER, EDITOR])

    assert _get_state(desktop).window_list == [PLAYER, EDITOR]


def test_get_state_lists_the_windows_of_a_region_only(desktop, monkeypatch) -> None:
    monkeypatch.setattr(service.win32_windows, "list_windows", lambda: [PLAYER, EDITOR])

    assert _get_state(desktop, region=[900, 0, 1500, 500]).window_list == [EDITOR]


def test_get_state_returns_the_picture_when_the_windows_cannot_be_read(
    desktop, monkeypatch
) -> None:
    monkeypatch.setattr(
        service.win32_windows, "list_windows", MagicMock(side_effect=OSError("access denied"))
    )

    state = _get_state(desktop)

    assert state.window_list is None
    assert state.screenshot is not None
