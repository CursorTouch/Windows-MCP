"""The walk of a Chromium window asks only for the off-screen elements that it uses.

The page here is a fake UI Automation provider that applies the filter like the real one: the
children of an element that is left out take its place.
"""

from __future__ import annotations

from _ctypes import COMError
from types import SimpleNamespace

import pytest

from windows_mcp.tree import cache_utils, service as tree_service
from windows_mcp.tree.budget import TreeElementBudget
from windows_mcp.tree.views import BoundingBox
from windows_mcp.uia import Control, ControlType, PropertyId

SCREEN = BoundingBox(left=0, top=0, right=1000, bottom=800, width=1000, height=800)
E_FAIL, ERROR_TIMEOUT, GONE = -2147467259, -2147023436, -2147220991
LINK, BUTTON, TEXT_FIELD, LIST_ITEM = 0x1E, 0x2B, 0x2A, 0x22  # MSAA roles


def com_error(code):
    return COMError(code, "", (None, None, None, 0, None))


class Element:
    """An IUIAutomationElement."""

    calls: list[Element] = []
    last_id = 0

    def __init__(self, kind, name="", box=(0, 0, 100, 20), *children, off=False, id="", role=0):
        Element.last_id += 1
        self.kind, self.name, self.off, self.id, self.children = kind, name, off, id, children
        self.properties = {
            PropertyId.RuntimeIdProperty: (42, Element.last_id),
            PropertyId.LegacyIAccessibleRoleProperty: role,
        }
        self.matched = {
            PropertyId.IsOffscreenProperty: off,
            PropertyId.ControlTypeProperty: kind,
            PropertyId.AutomationIdProperty: id,
        }
        self.CachedBoundingRectangle = self.CurrentBoundingRectangle = SimpleNamespace(
            left=box[0], top=box[1], right=box[2], bottom=box[3]
        )
        self.CachedControlType = self.CurrentControlType = kind
        self.CachedName = self.CurrentName = name
        self.CachedAutomationId, self.CachedIsOffscreen = id, off
        self.CachedLocalizedControlType = f"type {kind}"
        self.CachedIsControlElement = self.CachedIsEnabled = True
        self.CachedIsKeyboardFocusable = role != 0
        self.CachedHasKeyboardFocus = self.CachedIsPassword = False
        self.CachedAcceleratorKey = self.CachedHelpText = ""
        self.CurrentClassName = "Chrome_WidgetWin_1"
        self.error_with_filter = self.error = None

    def GetCachedPropertyValue(self, property_id):
        return self.properties.get(property_id)

    def GetCachedPattern(self, _pattern):
        return None

    GetCurrentPattern = GetCachedPattern

    def matching(self, condition):
        found = []
        for child in self.children:
            found += [child] if condition(child) else child.matching(condition)
        return found

    def BuildUpdatedCache(self, request):
        if request.TreeScope == cache_utils.TreeScope.TreeScope_Element:
            return self
        Element.calls.append(self)
        error = self.error or (request.TreeFilter is not every_child and self.error_with_filter)
        if error:
            raise error
        found = self.matching(request.TreeFilter)
        array = SimpleNamespace(Length=len(found), GetElement=found.__getitem__)
        return SimpleNamespace(GetCachedChildren=lambda: array)


def every_child(_element):
    return True


class Request:
    """A CacheRequest and the IUIAutomationCacheRequest in it."""

    def __init__(self):
        self.TreeScope, self.TreeFilter = None, every_child

    def Clone(self):
        clone = Request()
        clone.TreeScope, clone.TreeFilter = self.TreeScope, self.TreeFilter
        return clone

    @property
    def check_request(self):
        return self


@pytest.fixture(autouse=True)
def uia(monkeypatch):
    Element.calls = []
    for name, condition in (
        ("CreatePropertyCondition", lambda key, value: lambda e: e.matched[key] == value),
        ("CreateAndCondition", lambda a, b: lambda e: a(e) and b(e)),
        ("CreateOrCondition", lambda a, b: lambda e: a(e) or b(e)),
    ):
        monkeypatch.setattr(cache_utils, name, condition)
    factory = SimpleNamespace(create_tree_traversal_cache=Request)
    monkeypatch.setattr(tree_service, "CacheRequestFactory", factory)
    monkeypatch.setattr(
        tree_service.CachedControlHelper, "build_cached_control", staticmethod(lambda n, _r: n)
    )
    monkeypatch.setattr(tree_service.Tree, "element_has_child_element", lambda *_args: False)


def walk(monkeypatch, window, *, browser=True, use_dom=False, leave_out=True, budget=None):
    """Return all that the walk of the window lists, and for how many elements it made a call."""
    Element.calls = []
    tree = object.__new__(tree_service.Tree)
    tree.desktop = SimpleNamespace(is_window_browser=lambda _node: browser)
    tree.dom = tree.dom_bounding_box = tree._dom_node = None
    tree.dom_is_ia2 = tree._has_uia_dom = False
    tree.screen_box = SCREEN
    tree.element_budget = budget or TreeElementBudget(500)
    control = Control.CreateControlFromElement(window)
    monkeypatch.setattr(tree_service, "ControlFromHandle", lambda _handle: control)
    with monkeypatch.context() as patch:
        if not leave_out:
            patch.setattr(tree_service, "leave_out_offscreen", lambda *_args: None)
        interactive, scrollable, texts, semantic = tree.get_nodes(1, browser, use_dom=use_dom)

    def outline(node):
        return (
            node.control_type,
            node.element_type,
            node.name,
            node.bounding_box,
            node.metadata,
            [outline(child) for child in node.children],
        )

    listed = (
        interactive,
        scrollable,
        texts,
        outline(semantic),
        tree.dom_bounding_box,
        tree._has_uia_dom,
        tree.element_budget.count,
    )
    return listed, len(Element.calls)


def names(listed):
    return [node.name for node in listed[0]]


def link(name, top=100, off=False):
    text = Element(ControlType.TextControl, name, (10, top, 90, top + 20), off=off)
    return Element(
        ControlType.HyperlinkControl, name, (10, top, 90, top + 20), text, off=off, role=LINK
    )


def page_window(*rest, page_off=False):
    group = ControlType.GroupControl
    page = Element(
        ControlType.DocumentControl,
        "Page",
        (0, 100, 1000, 800),
        link("first"),
        Element(group, "Not on screen", (0, -900, 100, -800), link("fixed", 200), off=True),
        Element(
            group,
            "",
            (0, 900, 1000, 9000),
            *(link(f"below {i}", 900 + 20 * i, off=True) for i in range(50)),
            Element(group, "", (0, 0, 0, 0), link("sticky", 700), off=True),
            off=True,
        ),
        # UI Automation says that they are off-screen, but their boxes are not.
        Element(ControlType.EditControl, "field", (10, 300, 90, 320), off=True, role=TEXT_FIELD),
        Element(ControlType.ListItemControl, "item", (10, 340, 90, 360), off=True, role=LIST_ITEM),
        *rest,
        off=page_off,
        id="RootWebArea",
        role=0x0F,
    )
    bar = Element(
        ControlType.ToolBarControl,
        "Bar",
        (0, 0, 1000, 100),
        Element(ControlType.ButtonControl, "Back", (0, 0, 50, 50), role=BUTTON),
        Element(
            group,
            "Hidden group",
            (0, 0, 0, 0),
            Element(ControlType.ButtonControl, "Reload", (50, 0, 99, 50), role=BUTTON),
            Element(ControlType.ButtonControl, "Home", (100, 0, 150, 50), role=BUTTON),
            off=True,
        ),
        Element(ControlType.ButtonControl, "Menu", (900, 0, 950, 50), role=BUTTON),
    )
    return Element(ControlType.WindowControl, "Page - Browser", (0, 0, 1000, 800), bar, page)


@pytest.mark.parametrize("page_off", [False, True])
@pytest.mark.parametrize(("browser", "use_dom"), [(True, False), (True, True), (False, False)])
def test_walk_lists_the_same_with_fewer_calls(monkeypatch, browser, use_dom, page_off):
    """browser=False is an Electron app. page_off: the walk also enters a page that is off-screen."""
    window = page_window(page_off=page_off)
    how = {"browser": browser, "use_dom": use_dom}
    before, calls_before = walk(monkeypatch, window, leave_out=False, **how)
    after, calls = walk(monkeypatch, window, **how)
    assert after == before
    assert {"first", "fixed", "sticky", "field"} <= set(names(after))
    assert ("item" in names(after)) == browser
    assert calls_before - calls > 100


def test_order_of_the_elements_that_take_the_place_of_their_parent(monkeypatch):
    listed, _ = walk(monkeypatch, page_window())
    assert names(listed)[:4] == ["Menu", "Home", "Reload", "Back"]
    assert [child[2] for child in listed[3][5][0][5]] == ["Back", "Reload", "Home", "Menu"]


def test_other_windows_are_read_as_before(monkeypatch):
    window = page_window()
    window.CurrentClassName = "MozillaWindowClass"
    assert walk(monkeypatch, window) == walk(monkeypatch, window, leave_out=False)


@pytest.mark.parametrize("code", [E_FAIL, ERROR_TIMEOUT])
def test_walk_goes_on_without_the_filter_when_it_fails(monkeypatch, code):
    window = page_window()
    before, calls_before = walk(monkeypatch, window, leave_out=False)
    page = window.children[1]
    page.error_with_filter = com_error(code)
    for element in page.children:  # Each would cost one more timeout.
        element.error_with_filter = com_error(code)
    after, calls = walk(monkeypatch, window)
    assert after == before
    assert Element.calls.count(page) == 2
    assert max(map(Element.calls.count, page.children)) == 1
    # The filter isn't tried again: all that is below the page is read the slow way.
    assert calls_before - 10 < calls <= calls_before + 1


def test_element_that_disappears_during_the_call_hides_nothing(monkeypatch):
    window = page_window()
    before, calls_before = walk(monkeypatch, window, leave_out=False)
    window.children[1].error_with_filter = com_error(GONE)
    window.children[0].error_with_filter = com_error(GONE)
    after, calls = walk(monkeypatch, window)
    assert after == before
    assert calls < calls_before  # Other elements are still read with the filter.


@pytest.mark.parametrize(("time_left", "calls"), [(True, 2), (False, 1)])
def test_window_that_does_not_answer_is_given_up(monkeypatch, time_left, calls):
    """It is asked once more without the filter, but not when the time of WaitFor is up."""
    window = page_window()
    page = window.children[1]
    page.error = com_error(ERROR_TIMEOUT)
    budget = TreeElementBudget(500)
    monkeypatch.setattr(budget, "out_of_time", lambda: not time_left and page in Element.calls)
    with pytest.raises(Exception) as caught:
        walk(monkeypatch, window, budget=budget)
    assert tree_service.is_timeout_exception(caught.value)
    assert Element.calls.count(page) == calls
    assert Element.calls[-1] is page


def test_walk_works_when_ui_automation_does_not_take_the_filter(monkeypatch):
    def refuse(*_args):
        raise com_error(E_FAIL)

    monkeypatch.setattr(cache_utils, "CreateAndCondition", refuse)
    window = page_window()
    assert walk(monkeypatch, window) == walk(monkeypatch, window, leave_out=False)
