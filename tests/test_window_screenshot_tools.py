"""window= on Screenshot and Snapshot: one window instead of the desktop."""

from unittest.mock import MagicMock

import pytest
from PIL import Image

from windows_mcp.desktop import service
from windows_mcp.desktop.service import Desktop
from windows_mcp.desktop.views import Size, Status
from windows_mcp.desktop.window_capture import WindowCapture
from windows_mcp.desktop.window_list import WindowInfo
from windows_mcp.tools import _snapshot_helpers as helpers
from windows_mcp.tree.views import (
    BoundingBox,
    ScrollElementNode,
    SemanticNode,
    TreeElementNode,
    TreeState,
)


def box(left: int, top: int, right: int, bottom: int) -> BoundingBox:
    return BoundingBox(
        left=left, top=top, right=right, bottom=bottom, width=right - left, height=bottom - top
    )


def window(handle: int, title: str, bounds: BoundingBox, **changes) -> WindowInfo:
    values = {
        "handle": handle,
        "title": title,
        "class_name": "AppClass",
        "process_id": handle,
        "process_name": f"{title.lower()}.exe",
        "status": Status.NORMAL,
        "bounding_box": bounds,
        "visible_percent": 100,
    }
    return WindowInfo(**values | changes)


def node(name: str, bounds: BoundingBox, kind: type = TreeElementNode):
    return kind(
        name=name,
        control_type="Button",
        window_name="Player",
        bounding_box=bounds,
        center=bounds.get_center(),
        metadata={},
    )


def tree_of(*elements) -> TreeState:
    """A UI tree with one window that holds the elements."""

    def semantic(element, kind: str) -> SemanticNode:
        return SemanticNode(
            control_type=element.control_type,
            element_type=kind,
            name=element.name,
            window_name=element.window_name,
            center=element.center,
            bounding_box=element.bounding_box,
            metadata={},
            element=element,
        )

    root = SemanticNode(control_type="Desktop", element_type="desktop", name="Desktop")
    root.children = [
        semantic(e, "scrollable" if isinstance(e, ScrollElementNode) else "interactive")
        for e in elements
    ]
    return TreeState(
        interactive_nodes=[e for e in elements if isinstance(e, TreeElementNode)],
        scrollable_nodes=[e for e in elements if isinstance(e, ScrollElementNode)],
        semantic_tree_root=root,
    )


PLAYER_BOX = box(-900, -300, -100, 300)
MENU_BOX = box(-890, -270, -700, 400)


@pytest.fixture
def desktop(monkeypatch: pytest.MonkeyPatch) -> Desktop:
    """A desktop with a player on a display left of the primary one, and an editor."""
    desktop = Desktop.__new__(Desktop)
    desktop.desktop_state = None
    desktop.player = window(1, "Player", PLAYER_BOX, z_order=1)
    desktop.windows = [window(2, "Editor", box(0, 0, 800, 600)), desktop.player]
    desktop.tree = MagicMock()
    desktop.tree.get_state.return_value = tree_of()
    desktop.get_cursor_location = lambda: (500, 500)
    desktop.get_screenshot = MagicMock()
    desktop.captured = []
    desktop.flash = MagicMock()
    monkeypatch.setattr(service.flash_overlay, "show_capture_flash", desktop.flash)
    desktop.on_top = {}

    def capture_window(target, windows, grab_screen) -> WindowCapture:
        menus = [w for w in windows if w.is_menu]
        desktop.captured.append(target.handle)
        bounds = service.window_capture.union_box([w.bounding_box for w in [target, *menus]])
        if target.status == Status.MINIMIZED:
            bounds = PLAYER_BOX
        image = Image.new("RGB", (bounds.width, bounds.height), "blue")
        return WindowCapture(image, target, bounds, menus)

    monkeypatch.setattr(service.window_capture, "capture_window", capture_window)
    monkeypatch.setattr(service.win32_windows, "list_windows", lambda: desktop.windows)
    monkeypatch.setattr(
        service.win32_windows, "window_at", lambda x, y: desktop.on_top.get((x, y), 1)
    )
    return desktop


def capture(desktop: Desktop, target: int | str = "player", **changes) -> tuple[str, list]:
    """Run the code behind both tools. Returns the text of the answer and its other parts."""
    options = {
        "use_vision": True,
        "use_dom": False,
        "use_annotation": False,
        "use_ui_tree": False,
        "width_reference_line": None,
        "height_reference_line": None,
        "display": None,
        "region": None,
    } | changes
    result = helpers.capture_desktop_state(desktop, tool_name="test", window=target, **options)
    text, *rest = helpers.build_snapshot_response(result, include_ui_details=options["use_ui_tree"])
    return text, rest


def test_the_answer_is_about_this_window_only(desktop: Desktop) -> None:
    text, images = capture(desktop)

    assert (desktop.captured, len(images)) == ([1], 1)
    flashed = desktop.flash.call_args.args[0]
    assert (flashed.left, flashed.top, flashed.right, flashed.bottom) == (-900, -300, -100, 300)
    assert "Screenshot Size: (800,600)" in text
    assert "Screenshot Region: (-900,-300,-100,300)" in text
    assert "image pixel (0, 0) is screen coordinate (-900,-300)" in text
    assert "Screenshot Backend: printwindow" in text
    assert "player.exe" in text
    for other in ("Editor", "Active Desktop", "Other Matches", "Visible Displays"):
        assert other not in text


def test_other_windows_of_the_program_are_named(desktop: Desktop) -> None:
    desktop.windows.append(
        window(7, "Equalizer", box(0, 0, 90, 90), process_name="player.exe", owner=1)
    )

    text, _ = capture(desktop)

    assert text.index("Captured Window:") < text.index("Other Matches:") < text.index("Equalizer")


def test_an_open_menu_belongs_to_the_picture(desktop: Desktop) -> None:
    desktop.windows.insert(0, window(3, "", MENU_BOX, process_id=1, is_menu=True, z_order=-1))

    text, _ = capture(desktop)

    assert "Screenshot Region: (-900,-300,-100,400)" in text


def test_a_big_window_is_scaled_and_the_factor_is_given(desktop: Desktop, monkeypatch) -> None:
    monkeypatch.setenv("WINDOWS_MCP_MAX_IMAGE_SIZE", "400x400")

    text, _ = capture(desktop)

    assert "Screenshot Original Size: (800,600)" in text
    assert "Screenshot Coordinate Scale: 2.0" in text
    assert "image pixel (200, 150) → screen coordinate (-500, 0)" in text


def test_a_minimized_window_has_no_position(desktop: Desktop) -> None:
    desktop.player.status = Status.MINIMIZED
    desktop.player.bounding_box = box(-32000, -32000, -31840, -31972)

    text, images = capture(desktop, use_ui_tree=True, use_annotation=True)

    assert len(images) == 1
    assert "Screenshot Region" not in text
    assert "screen coordinate" not in text
    assert "UI elements are not available while the window is minimized" in text
    desktop.tree.get_state.assert_not_called()
    desktop.flash.assert_not_called()


def test_a_covered_window_says_how_much_a_click_reaches(desktop: Desktop) -> None:
    desktop.player.visible_percent = 40

    assert "Only 40% of the window is visible" in capture(desktop)[0]


def test_a_completely_covered_window_may_be_out_of_date(desktop: Desktop) -> None:
    desktop.player.visible_percent = 50
    assert "out of date" not in capture(desktop)[0]
    desktop.player.visible_percent = 0
    assert "completely covered" in capture(desktop)[0]
    assert "out of date" not in capture(desktop, use_vision=False)[0]  # Nothing to be out of date.


def test_the_time_limit_of_the_call_is_used(desktop: Desktop) -> None:
    desktop.get_state(window="player", tree_deadline=12.5)

    assert desktop.tree.get_state.call_args.kwargs["deadline"] == 12.5


def test_unknown_window_names_the_open_ones(desktop: Desktop) -> None:
    with pytest.raises(ValueError, match=r"'photoshop'.*Editor \(editor.exe\), Player"):
        capture(desktop, "photoshop")


@pytest.mark.parametrize("area", [{"display": [0]}, {"region": [0, 0, 10, 10]}], ids=str)
def test_window_excludes_display_and_region(desktop: Desktop, area: dict) -> None:
    with pytest.raises(ValueError, match="cannot be combined"):
        capture(desktop, **area)


@pytest.mark.parametrize("target", [None, ""])
def test_without_a_window_the_desktop_is_captured(desktop: Desktop, target) -> None:
    desktop.get_displays = MagicMock(side_effect=RuntimeError("desktop capture"))

    with pytest.raises(RuntimeError, match="desktop capture"):
        capture(desktop, target)


class TestSnapshotElements:
    PLAY = node("Play", box(-800, 200, -760, 240))
    STOP = node("Stop", box(-750, 200, -710, 240))
    OUTSIDE = node("Outside", box(500, 500, 540, 540))
    PLAYLIST = node("Playlist", box(-600, -200, -200, 200), ScrollElementNode)

    @pytest.fixture(autouse=True)
    def _elements(self, desktop: Desktop) -> None:
        desktop.tree.get_state.return_value = tree_of(
            self.PLAY, self.STOP, self.OUTSIDE, self.PLAYLIST
        )

    def test_only_this_window_and_its_menus_are_walked(self, desktop: Desktop) -> None:
        desktop.windows.insert(0, window(3, "", MENU_BOX, process_id=1, is_menu=True, z_order=-1))

        capture(desktop, use_ui_tree=True, use_vision=False)

        assert desktop.tree.get_state.call_args.args == (1, [3])
        assert desktop.captured == []

    def test_the_element_limit_of_the_call_is_used(self, desktop: Desktop) -> None:
        capture(desktop, use_ui_tree=True, max_tree_elements=7)

        assert desktop.tree.get_state.call_args.kwargs["max_tree_elements"] == 7

    def test_covered_elements_are_left_out_and_labels_stay_right(self, desktop: Desktop) -> None:
        center = self.PLAY.center
        desktop.on_top[(center.x, center.y)] = 2  # The editor covers the Play button.

        text, _ = capture(desktop, use_ui_tree=True, use_vision=False)

        assert "Play" not in text.replace("Playlist", "").replace("Player", "")
        assert "Outside" not in text
        assert "1 UI elements are left out because other windows cover them" in text
        assert desktop.get_coordinates_from_label(0) == (self.STOP.center.x, self.STOP.center.y)
        assert desktop.get_coordinates_from_label(1) == (
            self.PLAYLIST.center.x,
            self.PLAYLIST.center.y,
        )

    def test_a_click_reaches_elements_of_an_open_menu(self, desktop: Desktop) -> None:
        desktop.windows.insert(0, window(3, "", MENU_BOX, process_id=1, is_menu=True, z_order=-1))
        center = self.PLAY.center
        desktop.on_top[(center.x, center.y)] = 3

        assert '"Play"' in capture(desktop, use_ui_tree=True, use_vision=False)[0]

    def test_annotations_are_drawn_on_the_window_picture(self, desktop: Desktop) -> None:
        desktop.get_annotated_screenshot = MagicMock(side_effect=lambda screenshot, **_: screenshot)

        capture(desktop, use_ui_tree=True, use_annotation=True)

        options = desktop.get_annotated_screenshot.call_args.kwargs
        assert [n.name for n in options["nodes"]] == ["Play", "Stop"]
        assert (options["capture_rect"].left, options["capture_rect"].top) == (-900, -300)
        assert options["screenshot"].size == (800, 600)
        desktop.get_screenshot.assert_not_called()


@pytest.mark.parametrize(
    ("size", "scale", "cap", "expected"),
    [
        ((800, 600), 1.0, None, (800, 600)),
        ((800, 600), 1.0, Size(1920, 1080), (800, 600)),
        ((800, 600), 0.5, Size(1920, 1080), (400, 300)),
        ((3840, 1080), 1.0, Size(1920, 1080), (1920, 540)),
        ((800, 2160), 0.8, Size(1920, 1080), (400, 1080)),
    ],
)
def test_scale_screenshot(size, scale, cap, expected) -> None:
    image, applied = Desktop._scale_screenshot(Image.new("RGB", size), scale, cap)

    assert image.size == expected
    assert applied == expected[0] / size[0]
