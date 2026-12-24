"""Tree captures must release browser RootWebArea COM references after walking (#660).

Holding the RootWebArea Control on Tree.dom across idle periods keeps a live UIA
client reference pinned on Chromium browsers, preventing the browser from seeing
the client disconnect even when Windows-MCP is idle.
"""

from __future__ import annotations

import gc
import weakref
from types import SimpleNamespace
from unittest import mock

import pytest
import win32gui

from windows_mcp.tree import service as tree_service
from windows_mcp.tree.budget import TreeElementBudget
from windows_mcp.tree.views import BoundingBox
from windows_mcp.uia import PatternId, PropertyId, Rect

BROWSER = 0x3011E
SCREEN = BoundingBox(left=0, top=0, right=1920, bottom=1080, width=1920, height=1080)
ROLES = {43: "PushButton", 42: "Text", 30: "Link", 15: "Document", 22: "ToolBar"}


class _FakeScrollPattern:
    def __init__(
        self,
        *,
        h_scrollable: bool = False,
        h_percent: float = 0.0,
        v_scrollable: bool = True,
        v_percent: float = 42.346,
    ) -> None:
        self.HorizontallyScrollable = h_scrollable
        self.HorizontalScrollPercent = h_percent
        self.VerticallyScrollable = v_scrollable
        self.VerticalScrollPercent = v_percent


class _FakeElement:
    """Minimal weak-referenceable UIA Control stand-in."""

    def __init__(
        self,
        kind: str,
        localized_type: str,
        name: str,
        rect: Rect,
        *,
        role: int | None = None,
        children: list[_FakeElement] | None = None,
        automation_id: str = "",
        has_focus: bool = False,
        scroll_pattern: object = None,
        scroll_error: Exception | None = None,
    ) -> None:
        self.CachedIsOffscreen = False
        self.CachedIsControlElement = True
        self.CachedIsEnabled = True
        self.CachedIsKeyboardFocusable = True
        self.CachedHasKeyboardFocus = has_focus
        self.CachedControlTypeName = kind
        self.CachedLocalizedControlType = localized_type
        self.CachedName = name
        self.Name = name
        self.CachedAutomationId = automation_id
        self.CachedBoundingRectangle = rect
        self.BoundingRectangle = rect
        self.CachedAcceleratorKey = ""
        self.CachedHelpText = ""
        self.ClassName = "Chrome_WidgetWin_1"
        self._role = role
        self._scroll_pattern = scroll_pattern
        self._scroll_error = scroll_error
        self.children = list(children or ())

    def GetCachedPattern(self, pattern_id: int, cache: bool = True):
        if pattern_id == PatternId.ScrollPattern:
            if self._scroll_error is not None:
                raise self._scroll_error
            return self._scroll_pattern
        return None

    def GetFirstChildControl(self):
        return None

    def GetCachedPropertyValue(self, prop_id: int):
        if prop_id == PropertyId.LegacyIAccessibleRoleProperty:
            return self._role
        return None


def _make_tree() -> tree_service.Tree:
    tree = object.__new__(tree_service.Tree)
    tree.desktop = SimpleNamespace(
        get_screen_box=lambda: SCREEN,
        is_window_browser=lambda node: True,
    )
    tree.dom = None
    tree.dom_bounding_box = None
    tree.dom_is_ia2 = False
    tree._dom_node = None
    tree._has_uia_dom = False
    tree.screen_box = SCREEN
    tree.element_budget = TreeElementBudget(500)
    return tree


def _build_browser_window(
    *,
    scroll_pattern: object = None,
    scroll_error: Exception | None = None,
) -> tuple[_FakeElement, weakref.ref[_FakeElement]]:
    link = _FakeElement("HyperlinkControl", "link", "Docs", Rect(100, 200, 300, 220), role=30)
    page = _FakeElement(
        "DocumentControl",
        "document",
        "Example",
        Rect(0, 90, 1280, 800),
        role=15,
        children=[link],
        automation_id="RootWebArea",
        has_focus=True,
        scroll_pattern=scroll_pattern,
        scroll_error=scroll_error,
    )
    window = _FakeElement(
        "WindowControl",
        "window",
        "Example - Google Chrome",
        Rect(0, 0, 1280, 800),
        children=[page],
    )
    return window, weakref.ref(page)


def _patch_uia(window_lookup):
    helper = tree_service.CachedControlHelper
    cache_requests = SimpleNamespace(create_tree_traversal_cache=SimpleNamespace)
    return (
        mock.patch.object(tree_service, "ControlFromHandle", window_lookup),
        mock.patch.object(win32gui, "IsWindow", lambda handle: True),
        mock.patch.object(tree_service, "CacheRequestFactory", cache_requests),
        mock.patch.object(helper, "build_cached_control", lambda node, request: node),
        mock.patch.object(helper, "get_cached_children", lambda node, request: node.children),
        mock.patch.object(tree_service, "AccessibleRoleNames", ROLES),
    )


@pytest.mark.parametrize("use_dom", [False, True])
def test_get_state_releases_root_web_area_reference_and_preserves_dom_node(
    monkeypatch: pytest.MonkeyPatch, use_dom: bool
) -> None:
    monkeypatch.delenv("WINDOWS_MCP_EXCLUDE_PROCESSES", raising=False)
    monkeypatch.delenv("WINDOWS_MCP_MAX_TREE_ELEMENTS", raising=False)
    tree = _make_tree()

    def run_capture():
        window, page_ref = _build_browser_window(scroll_pattern=_FakeScrollPattern())
        patches = _patch_uia(lambda handle: window)
        with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
            state = tree.get_state(BROWSER, [], use_dom=use_dom)
        return state, page_ref

    tree_state, page_ref = run_capture()
    gc.collect()

    assert tree.dom is None
    assert tree._dom_node is None
    assert tree._has_uia_dom is False
    assert page_ref() is None
    assert tree_state.dom_node is not None
    assert tree_state.dom_node.bounding_box == BoundingBox(
        left=0, top=90, right=1280, bottom=800, width=1280, height=710
    )
    assert tree_state.dom_node.metadata == {
        "has_focused": True,
        "horizontal_scrollable": False,
        "horizontal_scroll_percent": 0,
        "vertical_scrollable": True,
        "vertical_scroll_percent": 42.35,
    }


def test_direct_get_nodes_does_not_retain_root_web_area_reference(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("WINDOWS_MCP_EXCLUDE_PROCESSES", raising=False)
    monkeypatch.delenv("WINDOWS_MCP_MAX_TREE_ELEMENTS", raising=False)
    tree = _make_tree()

    def run_direct_walk():
        window, page_ref = _build_browser_window(scroll_pattern=_FakeScrollPattern())
        patches = _patch_uia(lambda handle: window)
        with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
            result = tree.get_nodes(BROWSER, is_browser=True, use_dom=False)
        return result, page_ref

    (interactive_nodes, _, _, _), page_ref = run_direct_walk()
    gc.collect()

    assert [n.name for n in interactive_nodes] == ["Docs"]
    assert tree.dom is None
    assert page_ref() is None


def test_get_state_clears_dom_reference_when_walk_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("WINDOWS_MCP_EXCLUDE_PROCESSES", raising=False)
    tree = _make_tree()

    def run_failing_capture():
        _, page_ref = _build_browser_window(scroll_pattern=_FakeScrollPattern())
        page = page_ref()
        assert page is not None

        def exploding_walk(windows_handles, active_window_flag, use_dom=False):
            tree.dom = page
            tree.dom_bounding_box = BoundingBox(
                left=0, top=90, right=1280, bottom=800, width=1280, height=710
            )
            raise RuntimeError("boom mid-walk")

        with (
            mock.patch.object(tree, "get_window_wise_nodes", exploding_walk),
            pytest.raises(RuntimeError, match="boom mid-walk"),
        ):
            tree.get_state(BROWSER, [], use_dom=False)
        return page_ref

    page_ref = run_failing_capture()
    gc.collect()

    assert tree.dom is None
    assert tree._dom_node is None
    assert tree._has_uia_dom is False
    assert page_ref() is None


def test_root_web_area_scroll_pattern_failure_skips_ia2_and_releases_ref(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("WINDOWS_MCP_EXCLUDE_PROCESSES", raising=False)
    monkeypatch.delenv("WINDOWS_MCP_MAX_TREE_ELEMENTS", raising=False)
    tree = _make_tree()
    ia2_called = False

    def fake_ia2(*args, **kwargs):
        nonlocal ia2_called
        ia2_called = True
        return None

    monkeypatch.setattr(tree_service.ia2_traversal, "traverse_window", fake_ia2)

    def run_capture():
        window, page_ref = _build_browser_window(scroll_error=RuntimeError("pattern unavailable"))
        patches = _patch_uia(lambda handle: window)
        with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
            state = tree.get_state(BROWSER, [], use_dom=True)
        return state, page_ref

    tree_state, page_ref = run_capture()
    gc.collect()

    assert tree_state.dom_node is None
    assert ia2_called is False
    assert tree.dom is None
    assert page_ref() is None


def test_get_state_reads_legacy_self_dom_override_and_clears_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("WINDOWS_MCP_EXCLUDE_PROCESSES", raising=False)
    tree = _make_tree()

    def run_override():
        page = _FakeElement(
            "DocumentControl",
            "document",
            "Override",
            Rect(0, 100, 800, 600),
            automation_id="RootWebArea",
            has_focus=False,
            scroll_pattern=_FakeScrollPattern(v_scrollable=True, v_percent=12.5),
        )
        page_ref = weakref.ref(page)

        def fake_walk(windows_handles, active_window_flag, use_dom=False):
            tree.dom = page
            tree.dom_bounding_box = BoundingBox(
                left=0, top=100, right=800, bottom=600, width=800, height=500
            )
            return [], [], [], [], []

        with mock.patch.object(tree, "get_window_wise_nodes", fake_walk):
            state = tree.get_state(BROWSER, [], use_dom=True)
        return state, page_ref

    tree_state, page_ref = run_override()
    gc.collect()

    assert tree_state.dom_node is not None
    assert tree_state.dom_node.metadata["vertical_scroll_percent"] == 12.5
    assert tree.dom is None
    assert page_ref() is None
