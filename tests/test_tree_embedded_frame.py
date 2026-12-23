"""A frame in a web page must not take the place of the page.

In Chromium every document has the AutomationId RootWebArea, also the one of an <iframe>. The walk
took each of them for the page. What came after a frame was clipped to the frame and left out of
the UI tree, and Scrape read the scroll position of the frame instead of the page.

The pages below have the structure of iframe-cross-process-expected-uia-win.txt in Chromium's
accessibility tests: the <iframe> is a Document that holds the frame's document, and the page goes
on after it. They go through the real Tree.get_state(). The UI Automation elements are mocks with
the cached properties that the walk reads.
"""

from types import SimpleNamespace
from unittest import mock
from unittest.mock import MagicMock

import pytest
import win32gui

from windows_mcp.tree import service as tree_service
from windows_mcp.tree.budget import TreeElementBudget
from windows_mcp.tree.views import BoundingBox, TreeState
from windows_mcp.uia import (
    ButtonControl,
    Control,
    DocumentControl,
    EditControl,
    HyperlinkControl,
    PropertyId,
    Rect,
    WindowControl,
)

BROWSER = 0x3011E
SCREEN = BoundingBox(left=0, top=0, right=1920, bottom=1080, width=1920, height=1080)
PAGE = Rect(0, 90, 1280, 800)  # below the tabs and the address bar
ROLES = {43: "PushButton", 42: "Text", 30: "Link", 15: "Document"}


def _element(
    control_type: type[Control],
    name: str,
    rect: Rect,
    role: int | None = None,
    children: list[MagicMock] | None = None,
    automation_id: str = "",
    scroll_percent: float | None = None,
) -> MagicMock:
    element = MagicMock(spec=control_type)
    element.CachedIsOffscreen = False
    element.CachedIsControlElement = True
    element.CachedIsEnabled = True
    element.CachedIsKeyboardFocusable = True
    element.CachedHasKeyboardFocus = False
    element.CachedIsPassword = False
    element.CachedControlTypeName = control_type.__name__
    element.CachedLocalizedControlType = control_type.__name__.removesuffix("Control").lower()
    element.CachedName = element.Name = name
    element.CachedAutomationId = automation_id
    element.CachedBoundingRectangle = element.BoundingRectangle = rect
    element.CachedAcceleratorKey = ""
    element.CachedHelpText = ""
    element.ClassName = "Chrome_WidgetWin_1"
    element.GetCachedPattern.return_value = SimpleNamespace(
        HorizontallyScrollable=False,
        HorizontalScrollPercent=0.0,
        VerticallyScrollable=scroll_percent is not None,
        VerticalScrollPercent=scroll_percent or 0.0,
    )
    element.GetPattern.return_value = None
    element.GetFirstChildControl.return_value = None
    cached = {PropertyId.LegacyIAccessibleRoleProperty: role}
    element.GetCachedPropertyValue.side_effect = cached.get
    element.children = children or []
    return element


def _link(name: str, top: int) -> MagicMock:
    return _element(HyperlinkControl, name, Rect(100, top, 300, top + 20), 30)


def _button(name: str, top: int) -> MagicMock:
    return _element(ButtonControl, name, Rect(100, top, 220, top + 30), 43)


def _field(name: str, top: int) -> MagicMock:
    return _element(EditControl, name, Rect(110, top, 500, top + 30), 42)


def _document(rect: Rect, children: list[MagicMock], scroll_percent: float | None) -> MagicMock:
    return _element(DocumentControl, "", rect, 15, children, "RootWebArea", scroll_percent)


def _frame(
    children: list[MagicMock],
    rect: Rect = Rect(100, 300, 700, 360),
    scroll_percent: float | None = None,
) -> MagicMock:
    document = _document(rect, children, scroll_percent)
    return _element(DocumentControl, "", rect, children=[document], automation_id="frame-1")


def _capture(
    monkeypatch: pytest.MonkeyPatch, page: list[MagicMock], scroll_percent: float | None = None
) -> TreeState:
    monkeypatch.delenv("WINDOWS_MCP_EXCLUDE_PROCESSES", raising=False)
    monkeypatch.delenv("WINDOWS_MCP_MAX_TREE_ELEMENTS", raising=False)
    document = _document(PAGE, page, scroll_percent)
    window = _element(WindowControl, "Checkout", Rect(0, 0, 1280, 800), children=[document])
    tree = object.__new__(tree_service.Tree)
    tree.desktop = SimpleNamespace(
        get_screen_box=lambda: SCREEN,
        is_window_browser=lambda node: True,
    )
    tree.element_budget = TreeElementBudget(500)
    helper = tree_service.CachedControlHelper
    cache_requests = SimpleNamespace(create_tree_traversal_cache=SimpleNamespace)
    with (
        mock.patch.object(tree_service, "ControlFromHandle", lambda handle: window),
        mock.patch.object(win32gui, "IsWindow", lambda handle: True),
        mock.patch.object(tree_service, "CacheRequestFactory", cache_requests),
        mock.patch.object(helper, "build_cached_control", lambda node, request: node),
        mock.patch.object(helper, "get_cached_children", lambda node, request: node.children),
        mock.patch.object(tree_service, "AccessibleRoleNames", ROLES),
    ):
        return tree.get_state(BROWSER, [])


def _names(tree_state: TreeState) -> list[str]:
    return [node.name for node in tree_state.interactive_nodes]


def test_page_goes_on_after_a_frame(monkeypatch: pytest.MonkeyPatch) -> None:
    page = [_link("Back to cart", 150), _frame([_field("Card number", 310)]), _button("Pay", 420)]

    assert _names(_capture(monkeypatch, page)) == ["Back to cart", "Card number", "Pay"]


def test_frame_goes_on_after_a_frame_in_it(monkeypatch: pytest.MonkeyPatch) -> None:
    inner = _frame([_field("Card number", 310)])
    outer = _frame([inner, _button("Save card", 400)], Rect(100, 300, 700, 450))

    names = _names(_capture(monkeypatch, [outer, _button("Pay", 500)]))

    assert names == ["Card number", "Save card", "Pay"]


def test_small_dialog_after_a_frame_keeps_the_page(monkeypatch: pytest.MonkeyPatch) -> None:
    """Only a dialog that is about as wide as the page takes what is before it off the list."""
    accept = _button("Accept", 640)
    cookies = _element(WindowControl, "Cookies", Rect(100, 600, 700, 700), children=[accept])

    names = _names(_capture(monkeypatch, [_button("Pay", 200), _frame([]), cookies]))

    assert names == ["Pay", "Accept"]


@pytest.mark.parametrize(
    ("frame", "dialog"),
    [
        (Rect(100, 300, 700, 360), Rect(100, 300, 700, 360)),
        # The page shows 600 px of the frame, and the dialog takes half of the frame.
        (Rect(680, 300, 1680, 360), Rect(680, 300, 1180, 360)),
        # The frame is below the edge of the page, so the page shows nothing of it.
        (Rect(100, 1200, 700, 1500), Rect(100, 1200, 300, 1300)),
    ],
    ids=["fills the frame", "frame cut off", "frame out of view"],
)
def test_dialog_in_a_small_frame_keeps_the_page(
    monkeypatch: pytest.MonkeyPatch, frame: Rect, dialog: Rect
) -> None:
    chat = _element(WindowControl, "Chat", dialog)

    names = _names(_capture(monkeypatch, [_button("Pay", 200), _frame([chat], frame)]))

    assert names == ["Pay"]


def test_dialog_in_a_full_page_frame_takes_the_page_off_the_list(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    consent = _element(WindowControl, "Consent", PAGE, children=[_button("Agree", 310)])

    names = _names(_capture(monkeypatch, [_button("Pay", 200), _frame([consent], PAGE)]))

    assert names == ["Agree"]


@pytest.mark.parametrize(
    ("frame", "top"),
    [
        # Scrolled up in the frame, above the part of it that is visible.
        (Rect(100, 300, 700, 360), 200),
        # The page is scrolled down, so the top of the frame is behind the address bar.
        (Rect(100, 20, 700, 360), 40),
    ],
    ids=["frame scrolled", "page scrolled"],
)
def test_hidden_field_of_a_frame_is_left_out(
    monkeypatch: pytest.MonkeyPatch, frame: Rect, top: int
) -> None:
    """The walk keeps edit fields that UIA reports off-screen, so clipping has to drop this one."""
    hidden = _field("Name", top)
    hidden.CachedIsOffscreen = True

    names = _names(_capture(monkeypatch, [_frame([hidden, _field("Card number", 310)], frame)]))

    assert names == ["Card number"]


def test_page_keeps_its_own_scroll_position(monkeypatch: pytest.MonkeyPatch) -> None:
    frames = [_frame([], scroll_percent=0.0), _frame([])]

    dom_node = _capture(monkeypatch, frames, scroll_percent=40.0).dom_node

    assert dom_node.bounding_box == BoundingBox.from_bounding_rectangle(PAGE)
    assert dom_node.metadata["vertical_scrollable"] is True
    assert dom_node.metadata["vertical_scroll_percent"] == 40.0


def test_page_that_fits_takes_the_scroll_position_of_its_app(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With a web app in a full-page frame, only the frame scrolls. There is still more to see."""
    app = _frame([], PAGE, scroll_percent=25.0)
    chat = _frame([], scroll_percent=0.0)

    dom_node = _capture(monkeypatch, [chat, app, chat]).dom_node

    assert dom_node.metadata["vertical_scrollable"] is True
    assert dom_node.metadata["vertical_scroll_percent"] == 25.0


@pytest.mark.parametrize(
    "frame",
    [Rect(0, 780, 0, 780), Rect(0, 780, 1, 781), Rect(100, 300, 400, 550)],
    ids=["hidden", "tracking pixel", "ad"],
)
def test_page_that_fits_ignores_a_small_frame_that_scrolls(
    monkeypatch: pytest.MonkeyPatch, frame: Rect
) -> None:
    """Chromium calls a frame scrollable if its content is larger, and "scroll down" is no help."""
    dom_node = _capture(monkeypatch, [_frame([], frame, scroll_percent=0.0), _frame([])]).dom_node

    assert dom_node.bounding_box == BoundingBox.from_bounding_rectangle(PAGE)
    assert dom_node.metadata["vertical_scrollable"] is False
