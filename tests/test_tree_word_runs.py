"""Issue #495: merging of per-glyph Word leaves into line runs.

Chromium and Electron windows merge by default (issue #623). Other apps do
not, and an explicit WINDOWS_MCP_MERGE_WORD_NODES value overrides either way.
"""

from dataclasses import dataclass
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from windows_mcp.desktop.views import Size
from windows_mcp.tree.service import Tree
from windows_mcp.tree.views import BoundingBox
from windows_mcp.tree.word_runs import (
    ControlName,
    is_chromium_window,
    is_chromium_window_class,
    merge_word_nodes_enabled,
    merge_word_runs,
)
from windows_mcp.uia import EditControl, PropertyId, Rect


@dataclass
class R:
    left: int
    top: int
    right: int
    bottom: int


def test_cjk_glyphs_on_one_line_merge_without_spaces():
    words = [("微", R(100, 10, 116, 30)), ("信", R(116, 10, 132, 30)), ("号", R(133, 10, 149, 30))]
    assert merge_word_runs(words) == [("微信号", R(100, 10, 149, 30))]


def test_latin_words_merge_with_a_space():
    words = [("Hello", R(0, 0, 40, 16)), ("world", R(45, 0, 85, 16))]
    assert merge_word_runs(words) == [("Hello world", R(0, 0, 85, 16))]


def test_separate_lines_stay_separate():
    words = [("one", R(0, 0, 30, 16)), ("two", R(0, 20, 30, 36))]
    assert merge_word_runs(words) == words


def test_large_gap_on_same_line_stays_separate():
    words = [("left", R(0, 0, 30, 16)), ("right", R(300, 0, 340, 16))]
    assert merge_word_runs(words) == words


def test_out_of_order_word_starts_new_run():
    words = [("b", R(50, 0, 60, 16)), ("a", R(0, 0, 10, 16))]
    assert merge_word_runs(words) == words


def test_empty_input():
    assert merge_word_runs([]) == []


@pytest.mark.parametrize(
    ("text", "name", "expected"),
    [
        ("Save", "Save", True),
        ("OUTLINE", "Outline Section", True),  # text-transform: uppercase
        ("The pump  is\nready ", "Mia 10:24The pump is ready", True),
        ("10:24", "Mia 10:24The pump is ready", True),  # a list item's name has no spaces between
        ("设置", "打开设置面板", True),
        ("M", "README.md", False),
        ("3", "Berth 13", False),
        ("on", "The station is on fire", True),  # not the one in "station"
        ("on", "The station is closed", False),
        ("Print", "Close", False),
        ("Print", "", False),
    ],
)
def test_text_in_the_name_of_its_control(text, name, expected):
    assert ControlName(name).take(text) is expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [("1", True), ("true", True), (" ON ", True), ("0", False), ("", False), ("no", False)],
)
def test_env_flag(value, expected):
    assert merge_word_nodes_enabled({"WINDOWS_MCP_MERGE_WORD_NODES": value}) is expected


def test_env_flag_unset():
    assert merge_word_nodes_enabled({}) is False


@pytest.mark.parametrize(
    ("value", "is_chromium", "expected"),
    [
        (None, True, True),
        ("", True, True),
        ("maybe", True, True),
        ("0", True, False),
        ("false", True, False),
        ("no", True, False),
        ("off", True, False),
        (" FALSE ", True, False),
        ("1", False, True),
        ("true", False, True),
        ("yes", False, True),
        ("on", False, True),
        (" YES ", False, True),
        ("", False, False),
        ("maybe", False, False),
    ],
)
def test_default_follows_chromium_unless_overridden(value, is_chromium, expected):
    env = {} if value is None else {"WINDOWS_MCP_MERGE_WORD_NODES": value}
    assert merge_word_nodes_enabled(env, is_chromium=is_chromium) is expected


@pytest.mark.parametrize(
    ("class_name", "expected"),
    [
        ("Chrome_WidgetWin_1", True),
        ("Chrome_WidgetWin_0", True),
        ("Chrome_RenderWidgetHostHWND", True),
        ("MozillaWindowClass", False),
        ("Notepad", False),
        ("", False),
        (None, False),
    ],
)
def test_chromium_window_class(class_name, expected):
    assert is_chromium_window_class(class_name) is expected


def test_chromium_window_reads_class_name_safely():
    assert is_chromium_window(SimpleNamespace(ClassName="Chrome_WidgetWin_1")) is True
    assert is_chromium_window(SimpleNamespace(ClassName="Chrome_RenderWidgetHostHWND")) is True
    assert is_chromium_window(SimpleNamespace(ClassName="MozillaWindowClass")) is False
    assert is_chromium_window(SimpleNamespace(ClassName="Notepad")) is False
    assert is_chromium_window(SimpleNamespace(ClassName="")) is False
    assert is_chromium_window(SimpleNamespace(ClassName=None)) is False
    assert is_chromium_window(SimpleNamespace()) is False

    class Broken:
        @property
        def ClassName(self):
            raise OSError("element gone")

    assert is_chromium_window(Broken()) is False


@pytest.fixture
def tree():
    desktop = MagicMock()
    desktop.get_screen_size.return_value = Size(width=1920, height=1080)
    desktop.get_screen_box.return_value = BoundingBox(
        left=0, top=0, right=1920, bottom=1080, width=1920, height=1080
    )
    # Tree has only a weak reference to the desktop, so it has to stay here during the test.
    yield Tree(desktop)


def _edit_with_glyphs():
    edit = MagicMock(spec=EditControl)
    edit.CachedIsOffscreen = False
    edit.CachedControlTypeName = "EditControl"
    edit.CachedIsControlElement = True
    edit.CachedBoundingRectangle = Rect(10, 10, 200, 40)
    edit.CachedIsEnabled = True
    edit.CachedHasKeyboardFocus = False
    edit.CachedName = "Message"
    edit.CachedLocalizedControlType = "edit"
    edit.CachedAcceleratorKey = ""
    edit.CachedHelpText = ""
    edit.CachedIsPassword = False
    edit.GetAllWordBoundingBoxes.return_value = [
        ("微", [Rect(20, 12, 36, 32)]),
        ("信", [Rect(36, 12, 52, 32)]),
    ]
    edit.GetPattern.return_value = None
    values = {
        PropertyId.LegacyIAccessibleRoleProperty: 42,
        PropertyId.LegacyIAccessibleValueProperty: "微信",
    }
    edit.GetCachedPropertyValue.side_effect = lambda prop: values.get(prop)
    return edit


def _word_names(nodes):
    return [node.name for node in nodes if node.control_type == "Word"]


def test_traversal_merges_chromium_words_and_leaves_other_apps(tree, monkeypatch):
    """Electron merges per-glyph words by default; a browser that is not Chromium does not.

    is_browser stays independent of the merge decision: Firefox is a browser and
    must keep one node per word, while VS Code is not a browser and must merge.
    """
    monkeypatch.delenv("WINDOWS_MCP_MERGE_WORD_NODES", raising=False)
    monkeypatch.setattr(
        "windows_mcp.tree.service.CachedControlHelper.get_cached_children",
        lambda node, cache_request: [],
    )
    monkeypatch.setattr("windows_mcp.tree.service.AccessibleRoleNames", {42: "Text"})

    forwarded = []
    original = Tree._append_word_nodes

    def spy(
        self,
        word_elements,
        reference_box,
        window_name,
        target_nodes,
        current_semantic_node=None,
        is_chromium=False,
    ):
        forwarded.append((window_name, is_chromium, [text for text, _rect in word_elements]))
        return original(
            self,
            word_elements,
            reference_box,
            window_name,
            target_nodes,
            current_semantic_node,
            is_chromium=is_chromium,
        )

    monkeypatch.setattr(Tree, "_append_word_nodes", spy)
    window = Rect(0, 0, 400, 80)

    electron_nodes = []
    tree.tree_traversal(
        _edit_with_glyphs(),
        window,
        "Visual Studio Code",
        False,
        electron_nodes,
        [],
        [],
        [],
        is_chromium=True,
    )
    firefox_nodes = []
    tree.tree_traversal(
        _edit_with_glyphs(),
        window,
        "Mozilla Firefox",
        True,
        firefox_nodes,
        [],
        [],
        [],
        is_chromium=False,
    )

    # The DOM call site receives the same flag, even though a DOM edit does not
    # expose word boxes (those are collected only outside the DOM subtree).
    tree.dom_bounding_box = BoundingBox(left=0, top=0, right=400, bottom=80, width=400, height=80)
    dom_nodes = []
    tree.tree_traversal(
        _edit_with_glyphs(),
        window,
        "Google Chrome",
        True,
        [],
        [],
        dom_nodes,
        [],
        is_dom=True,
        is_chromium=True,
    )

    assert _word_names(electron_nodes) == ["微信"]
    assert _word_names(firefox_nodes) == ["微", "信"]
    assert forwarded == [
        ("Visual Studio Code", True, ["微", "信"]),
        ("Mozilla Firefox", False, ["微", "信"]),
        ("Google Chrome", True, []),
    ]


def test_explicit_off_keeps_chromium_words_separate(tree, monkeypatch):
    monkeypatch.setenv("WINDOWS_MCP_MERGE_WORD_NODES", "off")
    monkeypatch.setattr(
        "windows_mcp.tree.service.CachedControlHelper.get_cached_children",
        lambda node, cache_request: [],
    )
    monkeypatch.setattr("windows_mcp.tree.service.AccessibleRoleNames", {42: "Text"})

    nodes = []
    tree.tree_traversal(
        _edit_with_glyphs(),
        Rect(0, 0, 400, 80),
        "Cursor",
        False,
        nodes,
        [],
        [],
        [],
        is_chromium=True,
    )
    assert _word_names(nodes) == ["微", "信"]


def test_get_nodes_passes_chromium_from_the_top_level_class(tree, monkeypatch):
    class Window:
        Name = "Slack"
        BoundingRectangle = Rect(0, 0, 800, 600)

        def __init__(self, class_name):
            self._class_name = class_name
            self.reads = 0

        @property
        def ClassName(self):
            self.reads += 1
            if isinstance(self._class_name, BaseException):
                raise self._class_name
            return self._class_name

    seen = {}

    def fake_traversal(self, *args, **kwargs):
        seen["is_chromium"] = kwargs["is_chromium"]

    monkeypatch.setattr(Tree, "tree_traversal", fake_traversal)
    monkeypatch.setattr(
        "windows_mcp.tree.service.CacheRequestFactory.create_tree_traversal_cache",
        lambda: MagicMock(),
    )

    chromium = Window("Chrome_WidgetWin_1")
    monkeypatch.setattr("windows_mcp.tree.service.ControlFromHandle", lambda handle: chromium)
    tree.get_nodes(0x100)
    assert seen["is_chromium"] is True
    assert chromium.reads == 1

    firefox = Window("MozillaWindowClass")
    monkeypatch.setattr("windows_mcp.tree.service.ControlFromHandle", lambda handle: firefox)
    tree.get_nodes(0x200)
    assert seen["is_chromium"] is False
    assert firefox.reads == 1

    render_host = Window("Chrome_RenderWidgetHostHWND")
    monkeypatch.setattr("windows_mcp.tree.service.ControlFromHandle", lambda handle: render_host)
    tree.get_nodes(0x300)
    assert seen["is_chromium"] is True

    broken = Window(OSError("class name unavailable"))
    monkeypatch.setattr("windows_mcp.tree.service.ControlFromHandle", lambda handle: broken)
    tree.get_nodes(0x400)
    assert seen["is_chromium"] is False
