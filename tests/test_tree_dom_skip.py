"""Regression tests for skipping non-browser UIA walks in use_dom=True mode.

When use_dom=True and is_browser=False, Tree.get_nodes() must return
([], [], [], None) immediately without invoking UI Automation, sleeping,
traversing the window subtree, or consuming the shared element budget.
"""

from types import SimpleNamespace
from unittest import mock
from unittest.mock import MagicMock

import pytest
import win32gui

from windows_mcp.tree import service as tree_service
from windows_mcp.tree.budget import TreeElementBudget
from windows_mcp.tree.views import BoundingBox
from windows_mcp.uia import PropertyId, Rect

NON_BROWSER = 0x10100
BROWSER = 0x20200
SCREEN = BoundingBox(left=0, top=0, right=1920, bottom=1080, width=1920, height=1080)
ROLES = {43: "PushButton", 30: "Link", 15: "Document", 22: "ToolBar"}


def _make_element(
    kind: str,
    localized_type: str,
    name: str,
    rect: Rect,
    *,
    role: int | None = None,
    children: list[MagicMock] | None = None,
    automation_id: str = "",
) -> MagicMock:
    element = MagicMock()
    element.CachedIsOffscreen = False
    element.CachedIsControlElement = True
    element.CachedIsEnabled = True
    element.CachedIsKeyboardFocusable = True
    element.CachedHasKeyboardFocus = False
    element.CachedControlTypeName = kind
    element.CachedLocalizedControlType = localized_type
    element.CachedName = element.Name = name
    element.CachedAutomationId = automation_id
    element.CachedBoundingRectangle = rect
    element.BoundingRectangle = rect
    element.CachedAcceleratorKey = ""
    element.CachedHelpText = ""
    element.ClassName = "MockWindowClass"
    element.GetCachedPattern.return_value = None
    element.GetFirstChildControl.return_value = None
    cached = {PropertyId.LegacyIAccessibleRoleProperty: role}
    element.GetCachedPropertyValue.side_effect = cached.get
    element.children = list(children or [])
    return element


def _make_browser_window() -> MagicMock:
    back = _make_element("ButtonControl", "button", "Back", Rect(10, 45, 40, 75), role=43)
    toolbar = _make_element(
        "ToolBarControl", "tool bar", "App bar", Rect(0, 40, 1280, 80), role=22, children=[back]
    )
    text = _make_element("TextControl", "text", "Page text", Rect(100, 250, 700, 270))
    link = _make_element("HyperlinkControl", "link", "More info", Rect(100, 300, 300, 320), role=30)
    page = _make_element(
        "DocumentControl",
        "document",
        "Example",
        Rect(0, 90, 1280, 800),
        role=15,
        children=[text, link],
        automation_id="RootWebArea",
    )
    return _make_element(
        "WindowControl",
        "window",
        "Example - Google Chrome",
        Rect(0, 0, 1280, 800),
        children=[toolbar, page],
    )


def _make_non_browser_window(button_names: list[str]) -> MagicMock:
    buttons = [
        _make_element(
            "ButtonControl",
            "button",
            name,
            Rect(10, 40 + i * 40, 120, 70 + i * 40),
            role=43,
        )
        for i, name in enumerate(button_names)
    ]
    return _make_element(
        "WindowControl",
        "window",
        "Visual Studio Code",
        Rect(0, 0, 1280, 800),
        children=buttons,
    )


def _make_tree(browser_handles: set[int] | None = None) -> tree_service.Tree:
    browser_handles = browser_handles or set()
    tree = object.__new__(tree_service.Tree)
    tree.desktop = SimpleNamespace(
        get_screen_box=lambda: SCREEN,
        is_window_browser=lambda node: getattr(node, "_handle", None) in browser_handles,
    )
    tree.dom = None
    tree.dom_bounding_box = None
    tree.dom_is_ia2 = False
    tree._dom_node = None
    tree._has_uia_dom = False
    tree.screen_box = SCREEN
    tree.element_budget = TreeElementBudget(500)
    return tree


def _uia_patches(control_from_handle):
    helper = tree_service.CachedControlHelper
    cache_requests = SimpleNamespace(create_tree_traversal_cache=SimpleNamespace)
    return (
        mock.patch.object(tree_service, "ControlFromHandle", control_from_handle),
        mock.patch.object(win32gui, "IsWindow", lambda handle: True),
        mock.patch.object(tree_service, "CacheRequestFactory", cache_requests),
        mock.patch.object(helper, "build_cached_control", lambda node, request: node),
        mock.patch.object(helper, "get_cached_children", lambda node, request: node.children),
        mock.patch.object(tree_service, "AccessibleRoleNames", ROLES),
    )


def test_get_nodes_skips_non_browser_window_when_use_dom_true(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tree = _make_tree()

    def forbidden(*args, **kwargs):
        raise AssertionError("UIA/traversal/sleep must not run for non-browser use_dom=True")

    monkeypatch.setattr(tree_service, "ControlFromHandle", forbidden)
    monkeypatch.setattr(tree_service.CacheRequestFactory, "create_tree_traversal_cache", forbidden)
    monkeypatch.setattr(tree_service, "sleep", forbidden)
    monkeypatch.setattr(tree_service.Tree, "tree_traversal", forbidden)
    monkeypatch.setattr(tree_service.ia2_traversal, "traverse_window", forbidden)

    result = tree.get_nodes(NON_BROWSER, is_browser=False, wait_time=1.0, use_dom=True)

    assert result == ([], [], [], None)
    assert tree.element_budget.count == 0
    assert tree.element_budget.truncated is False
    assert tree.dom is None
    assert tree._dom_node is None
    assert tree._has_uia_dom is False
    assert tree.dom_bounding_box is None
    assert tree.dom_is_ia2 is False


def test_get_nodes_traverses_browser_window_when_use_dom_true() -> None:
    tree = _make_tree(browser_handles={BROWSER})
    window = _make_browser_window()
    called_handles: list[int] = []

    def control_from_handle(handle: int) -> MagicMock:
        called_handles.append(handle)
        return window

    patches = _uia_patches(control_from_handle)
    with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
        interactive, scrollable, informative, sem_node = tree.get_nodes(
            BROWSER, is_browser=True, use_dom=True
        )

    assert called_handles == [BROWSER]
    assert [node.name for node in interactive] == ["More info"]
    assert scrollable == []
    assert [node.text for node in informative] == ["Page text"]
    assert sem_node is not None
    assert [child.name for child in sem_node.children] == ["More info", "Page text"]
    assert tree._has_uia_dom is True


def test_get_nodes_traverses_non_browser_window_when_use_dom_false() -> None:
    tree = _make_tree()
    window = _make_non_browser_window(["Save", "Cancel"])
    called_handles: list[int] = []

    def control_from_handle(handle: int) -> MagicMock:
        called_handles.append(handle)
        return window

    patches = _uia_patches(control_from_handle)
    with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
        interactive, scrollable, informative, sem_node = tree.get_nodes(
            NON_BROWSER, is_browser=False, use_dom=False
        )

    assert called_handles == [NON_BROWSER]
    assert {node.name for node in interactive} == {"Save", "Cancel"}
    assert scrollable == []
    assert informative == []
    assert sem_node is not None
    assert {child.name for child in sem_node.children} == {"Save", "Cancel"}


def test_get_state_use_dom_skips_non_browser_traversal_and_preserves_budget(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("WINDOWS_MCP_EXCLUDE_PROCESSES", raising=False)
    monkeypatch.setenv("WINDOWS_MCP_MAX_TREE_ELEMENTS", "5")

    tree = _make_tree(browser_handles={BROWSER})
    non_browser_window = _make_non_browser_window(["One", "Two", "Three", "Four", "Five", "Six"])
    non_browser_window._handle = NON_BROWSER
    browser_window = _make_browser_window()
    browser_window._handle = BROWSER

    windows = {NON_BROWSER: non_browser_window, BROWSER: browser_window}
    control_calls: list[int] = []
    traversed_windows: list[str] = []

    def control_from_handle(handle: int) -> MagicMock:
        control_calls.append(handle)
        return windows[handle]

    real_traversal = tree_service.Tree.tree_traversal

    def spy_traversal(self, node, window_bounding_box, window_name, *args, **kwargs):
        if node in (non_browser_window, browser_window):
            traversed_windows.append(window_name)
        return real_traversal(self, node, window_bounding_box, window_name, *args, **kwargs)

    patches = _uia_patches(control_from_handle)
    with (
        patches[0],
        patches[1],
        patches[2],
        patches[3],
        patches[4],
        patches[5],
        mock.patch.object(tree_service.Tree, "tree_traversal", spy_traversal),
    ):
        state = tree.get_state(NON_BROWSER, [BROWSER], use_dom=True)

    # Non-browser window is inspected once in get_window_wise_nodes() to classify
    # is_browser, then skipped in get_nodes() without walking its tree or consuming budget.
    assert control_calls.count(NON_BROWSER) == 1
    assert control_calls.count(BROWSER) == 2
    assert traversed_windows == ["Example - Google Chrome"]
    assert [node.name for node in state.interactive_nodes] == ["More info"]
    assert [node.text for node in state.dom_informative_nodes] == ["Page text"]
    assert state.dom_node is not None
    assert state.truncated is False
    assert state.failed_handles == []
    assert state.status is True
