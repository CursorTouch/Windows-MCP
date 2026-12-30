"""WaitFor has to answer when its time is up, also if one look at the UI takes longer (#716).

It looked at the clock only between two captures, and nothing ended a capture that takes long.

The tool, Desktop.get_state(), Tree, the cache helper and the UI Automation wrapper are the real
ones here. Only the elements of the other programs are fakes. Each call into them moves a fake
clock on, so no test sleeps. Reading what is cached is free, as in UI Automation.
"""

from __future__ import annotations

import asyncio
import math
from collections.abc import Callable
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest
import win32gui
from _ctypes import COMError

from windows_mcp.desktop import service as desktop_service
from windows_mcp.desktop.service import Desktop
from windows_mcp.desktop.views import Size, Status, Window
from windows_mcp.tools import input as input_tools
from windows_mcp.tree import budget, ia2
from windows_mcp.tree import service as tree_service
from windows_mcp.tree.service import Tree
from windows_mcp.tree.views import BoundingBox
from windows_mcp.uia import (
    Control,
    ControlType,
    PatternId,
    PropertyId,
    Rect,
    TextPatternRangeEndpoint,
    UIAError,
)

SCREEN = BoundingBox(left=0, top=0, right=1920, bottom=1080, width=1920, height=1080)
ROLE_PUSHBUTTON, ROLE_TEXT = 0x2B, 0x2A
SLOW = 0.025  # seconds for one call into a program on a slow PC: 400 elements take 10 seconds


class Clock:
    """Stands in for time.monotonic() and time.sleep()."""

    def __init__(self) -> None:
        self.now = 1000.0

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


class FakeWindow:
    """A top-level window. Each call into it takes `call_seconds`, and fails if it has an `error`."""

    def __init__(self, name: str, call_seconds: float = SLOW, error: int | None = None) -> None:
        self.name = name
        self.call_seconds = call_seconds
        self.child_seconds = 0.0  # for each child that one call brings
        self.error = error
        self.root = Element(self, ControlType.WindowControl, name)
        self.page: Accessible | None = None  # only for Firefox
        self.sleep: Callable[[float], None] = lambda seconds: None

    def call(self, value: object = None) -> object:
        self.sleep(self.call_seconds)
        if self.error is not None:
            raise COMError(self.error, "simulated", (None, None, None, 0, None))
        return value


class Element:
    """An IUIAutomationElement."""

    CachedIsOffscreen = CachedHasKeyboardFocus = CachedIsPassword = False
    CachedIsControlElement = CachedIsEnabled = CachedIsKeyboardFocusable = True
    CachedAutomationId = CachedAcceleratorKey = CachedHelpText = CachedFrameworkId = ""
    CachedLocalizedControlType = "element"
    CachedBoundingRectangle = Rect(100, 100, 300, 140)

    def __init__(self, window: FakeWindow, control_type: int, name: str, role: int = 0) -> None:
        self.window = window
        self.CachedControlType = control_type
        self.CachedName = name
        self.role = role
        self.children: list[Element] = []
        self.words = 0
        self.blanks = 0  # so many words at the end are only spaces

    CurrentControlType = property(lambda self: self.window.call(self.CachedControlType))
    CurrentName = property(lambda self: self.window.call(self.CachedName))
    CurrentClassName = property(lambda self: self.window.call("FakeWindow"))
    CurrentBoundingRectangle = property(lambda self: self.window.call(self.CachedBoundingRectangle))

    def BuildUpdatedCache(self, request: object) -> object:
        return self.window.call(self)

    def GetCachedChildren(self) -> SimpleNamespace:
        self.window.sleep(self.window.child_seconds * len(self.children))
        return SimpleNamespace(Length=len(self.children), GetElement=self.children.__getitem__)

    def GetCachedPropertyValue(self, property_id: int) -> int | None:
        return self.role if property_id == PropertyId.LegacyIAccessibleRoleProperty else None


class WordRange:
    """A TextRange that goes through the words of a text field."""

    def __init__(self, field: Element, position: int = 0) -> None:
        self.field = field
        self.position = position

    def Clone(self) -> WordRange:
        return WordRange(self.field, self.position)

    def ExpandToEnclosingUnit(self, unit: int, waitTime: float) -> None:
        pass

    def CompareEndpoints(self, endpoint: int, other: WordRange, other_endpoint: int) -> int:
        at_end = other_endpoint == TextPatternRangeEndpoint.End
        return self.position - (self.field.words if at_end else other.position)

    def GetText(self, length: int) -> object:
        word = (
            f"word{self.position}" if self.position < self.field.words - self.field.blanks else ""
        )
        return self.field.window.call(word)

    def GetBoundingRectangles(self) -> object:
        return self.field.window.call([Rect(100, 100, 140, 120)])

    def GetAttributeValue(self, attribute: int) -> None:
        return None

    def Move(self, unit: int, count: int, waitTime: float) -> object:
        self.position += count
        return self.field.window.call(count)


class Accessible:
    """An IAccessible of a page in Firefox, which UI Automation doesn't show."""

    def __init__(self, window: FakeWindow, role: int, name: str = "") -> None:
        self.window = window
        self.role = role
        self.name = name
        self.children: list[Accessible] = []

    accChildCount = property(lambda self: self.window.call(len(self.children)))

    def accRole(self, child: int) -> object:
        return self.window.call(self.role)

    def accState(self, child: int) -> object:
        return self.window.call(0)

    def accLocation(self, child: int) -> object:
        return self.window.call((100, 100, 400, 20))

    def accName(self, child: int) -> object:
        return self.window.call(self.name)

    def accChild(self, index: int) -> object:
        return self.window.call(self.children[index - 1])

    def QueryInterface(self, interface: object) -> Accessible:
        return self


def _list(items: int, call_seconds: float = SLOW) -> FakeWindow:
    window = FakeWindow("Orders", call_seconds)
    window.root.children = [
        Element(window, ControlType.ButtonControl, f"Item {i}", ROLE_PUSHBUTTON)
        for i in range(items)
    ]
    return window


def _groups(groups: int) -> FakeWindow:
    """A window with groups of ten buttons. Each group has to be asked for its buttons."""
    window = _list(groups * 10)
    items = window.root.children
    window.root.children = [
        Element(window, ControlType.GroupControl, f"Group {i}") for i in range(groups)
    ]
    for i, group in enumerate(window.root.children):
        group.children = items[i * 10 : i * 10 + 10]
    return window


def _text_field(words: int, blanks: int = 0) -> FakeWindow:
    window = FakeWindow("Orders")
    field = Element(window, ControlType.EditControl, "Notes", ROLE_TEXT)
    field.words = words + blanks
    field.blanks = blanks
    window.root.children = [field]
    return window


def _firefox(paragraphs: int) -> FakeWindow:
    window = FakeWindow("Orders")
    window.page = Accessible(window, ia2.ROLE_DOCUMENT)
    window.page.children = [
        Accessible(window, ia2.ROLE_STATICTEXT, f"Paragraph {i}") for i in range(paragraphs)
    ]
    return window


def _hung() -> FakeWindow:
    # Looking up a window that doesn't answer fails after 2 seconds, the default of
    # WINDOWS_MCP_UIA_CONNECTION_TIMEOUT_MS.
    return FakeWindow("Hung", 2.0, UIAError.ERROR_TIMEOUT)


class FakeUI:
    """A desktop with fake windows. Their handles count from 1, and the front window is first.

    Only the first one is an app window. The others are like popups, which every capture reads too.
    """

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.clock = Clock()
        self.windows: list[FakeWindow] = []
        self.switch_at = math.inf  # when the second window comes to the front
        clock = SimpleNamespace(monotonic=self.clock.monotonic, sleep=self.clock.sleep)
        monkeypatch.setattr(input_tools, "time", clock)
        monkeypatch.setattr(budget, "monotonic", self.clock.monotonic, raising=False)
        monkeypatch.setattr(tree_service, "sleep", self.clock.sleep)

        monkeypatch.setattr(tree_service, "ControlFromHandle", self._control_from_handle)
        monkeypatch.setattr(Control, "GetPattern", self._get_pattern)
        monkeypatch.setattr(
            tree_service.CacheRequestFactory, "create_tree_traversal_cache", MagicMock
        )
        monkeypatch.setattr(win32gui, "IsWindow", lambda handle: True)
        monkeypatch.setattr(ia2, "_iaccessible", lambda: None)
        monkeypatch.setattr(
            ia2, "_accessible_object_from_window", lambda handle: self._window(handle).page
        )
        monkeypatch.setattr(desktop_service, "get_current_desktop", lambda: {"name": "Desktop 1"})
        monkeypatch.setattr(desktop_service, "get_all_desktops", list)

    def _window(self, handle: int) -> FakeWindow:
        return self.windows[handle - 1]

    def _control_from_handle(self, handle: int) -> Control | None:
        window = self._window(handle)
        return Control.CreateControlFromElement(window.call(window.root))

    @staticmethod
    def _get_pattern(control: Control, pattern_id: int) -> object:
        field = control.Element
        if pattern_id != PatternId.TextPattern or not field.words:
            return field.window.call()
        return SimpleNamespace(
            DocumentRange=WordRange(field),
            GetVisibleRanges=lambda: [WordRange(field)],
            GetSelection=list,
        )

    def _listed(self, handle: int) -> Window:
        window = self._window(handle)
        return Window(
            name=window.name,
            is_browser=window.page is not None,
            depth=0,
            status=Status.NORMAL,
            bounding_box=SCREEN,
            handle=handle,
            process_id=4242,
        )

    def desktop(self, windows: list[FakeWindow]) -> Desktop:
        self.windows = windows
        for window in windows:
            window.sleep = self.clock.sleep
        desktop = object.__new__(Desktop)
        desktop.get_displays = list
        desktop.get_screen_size = lambda: Size(width=1920, height=1080)
        desktop.get_screen_box = lambda: SCREEN
        desktop.get_controls_handles = lambda: list(range(1, len(windows) + 1))
        desktop.get_windows = lambda controls_handles: ([self._listed(1)], {1})
        desktop.get_active_window = lambda windows: self._listed(
            2 if self.clock.now >= self.switch_at else 1
        )
        desktop.get_cursor_location = lambda: (0, 0)
        desktop.is_window_browser = lambda node: node.Element.window.page is not None
        desktop.tree = Tree(desktop)
        return desktop

    def wait_for(self, windows: list[FakeWindow], **arguments: object) -> tuple[float, str]:
        """Call WaitFor. Return how many seconds it took, and its answer or error."""
        tools: dict[str, Callable] = {}
        mcp = SimpleNamespace(tool=lambda *, name, **_: lambda func: tools.setdefault(name, func))
        desktop = self.desktop(windows)
        input_tools.register(mcp, get_desktop=lambda: desktop, get_analytics=lambda: None)
        started = self.clock.now
        try:
            answer = asyncio.run(tools["WaitFor"](**arguments))
        except TimeoutError as error:
            answer = str(error)
        return self.clock.now - started, answer


@pytest.fixture
def ui(monkeypatch: pytest.MonkeyPatch) -> FakeUI:
    monkeypatch.delenv("WINDOWS_MCP_EXCLUDE_PROCESSES", raising=False)
    monkeypatch.delenv("WINDOWS_MCP_MAX_TREE_ELEMENTS", raising=False)
    return FakeUI(monkeypatch)


# Reading one of these to the end takes 10 seconds or more. A native window is read from its last
# element to its first, a text and a page from the start.
@pytest.mark.parametrize(
    ("make_window", "read_first", "read_last"),
    [
        (lambda: _groups(40), "Item 399", "Item 0"),
        (lambda: _text_field(150), "word0", "word149"),
        (lambda: _text_field(10, blanks=400), "word0", "word10"),
        (lambda: _firefox(100), "Paragraph 0", "Paragraph 99"),
    ],
    ids=["groups", "text-field", "blank-text", "firefox-page"],
)
def test_a_slow_capture_ends_when_the_time_is_up(
    ui: FakeUI, make_window: Callable[[], FakeWindow], read_first: str, read_last: str
) -> None:
    window = make_window()
    arguments = {"condition": "text_exists", "timeout": 3, "use_dom": window.page is not None}

    seconds, answer = ui.wait_for([window], text=read_last, **arguments)

    assert seconds == pytest.approx(3, abs=0.5)
    assert answer == (
        f"Timed out after 3.00s waiting for 'text_exists': text '{read_last}' was absent in the "
        "part of the UI that the last capture could read before time ran out in window 'Orders'; "
        "try a longer timeout."
    )

    # What was read in time still counts.
    seconds, answer = ui.wait_for([window], text=read_first, **arguments)

    assert seconds == pytest.approx(3, abs=0.5)
    assert answer.endswith(f"1 attempt(s): text '{read_first}' appeared.")


def test_a_slow_browser_is_not_read_again_like_firefox(
    ui: FakeUI, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Chrome's page is in the UI Automation tree, but the walk may not get that far in time.
    chrome = _list(400)
    chrome.page = Accessible(chrome, ia2.ROLE_DOCUMENT)
    walk_like_firefox = Mock()
    monkeypatch.setattr(ia2, "traverse_window", walk_like_firefox)

    ui.wait_for([chrome], condition="text_exists", text="Item 0", timeout=3, use_dom=True)

    walk_like_firefox.assert_not_called()


@pytest.mark.parametrize("is_page", [False, True], ids=["native", "page"])
def test_what_one_slow_call_brought_still_counts(
    ui: FakeUI, monkeypatch: pytest.MonkeyPatch, is_page: bool
) -> None:
    # A classic Win32 window answers many messages for each child, all in the one call that lists
    # them. That call can't be stopped, so its result should not be thrown away.
    correct_name = Mock()
    monkeypatch.setattr(Tree, "_dom_correction", correct_name)
    window = _list(250, call_seconds=0.01)
    window.child_seconds = 0.05
    notes = Element(window, ControlType.EditControl, "Notes", ROLE_TEXT)
    notes.words = 100
    window.root.children.append(notes)
    if is_page:
        page = Element(window, ControlType.DocumentControl, "Shop")
        page.CachedAutomationId = "RootWebArea"
        page.children, window.root.children = window.root.children, [page]
        window.page = Accessible(window, ia2.ROLE_DOCUMENT)

    seconds, answer = ui.wait_for(
        [window], condition="text_exists", text="Item 3", timeout=3, use_dom=is_page
    )

    assert answer.endswith("text 'Item 3' appeared.")
    # Only that call: nothing more is asked, not for the 251 children nor for the 100 words.
    assert seconds == pytest.approx(251 * 0.05, abs=0.3)
    assert correct_name.call_count == int(is_page)  # for the page itself, before that call

    _, answer = ui.wait_for(
        [window], condition="text_exists", text="Order 4711", timeout=3, use_dom=is_page
    )

    assert "absent in the part of the UI that the last capture could read" in answer


def test_windows_that_hang_do_not_use_up_the_time_of_the_one_in_front(ui: FakeUI) -> None:
    windows = [_list(20, call_seconds=0.01), _hung(), _hung(), _hung()]
    arguments = {"condition": "text_exists", "timeout": 1}

    seconds, answer = ui.wait_for(windows, text="Item 0", **arguments)

    assert answer.endswith("text 'Item 0' appeared.")
    assert seconds < 3  # the window in front and one that hangs

    _, answer = ui.wait_for(windows, text="Order 4711", **arguments)

    assert answer == (
        "Timed out after 1.00s waiting for 'text_exists': text 'Order 4711' was absent in the part "
        "of the UI that the last capture could read before time ran out; try a longer timeout "
        "(1 window failed UI Automation capture (handle 2))."
    )


def test_a_busy_window_is_not_retried_when_the_time_is_up(ui: FakeUI) -> None:
    busy = FakeWindow("Orders", 0.01, UIAError.RPC_E_SERVERCALL_RETRYLATER)

    seconds, answer = ui.wait_for([busy], condition="text_exists", text="Item 0", timeout=1)

    # There is time to wait 0.5 and then 1 second before a retry, but not another 2 seconds.
    assert 1.5 < seconds < 3
    assert "1 window failed UI Automation capture" in answer


def test_the_active_window_is_found_without_reading_a_slow_one(ui: FakeUI) -> None:
    ui.switch_at = ui.clock.now + 1

    seconds, answer = ui.wait_for(
        [_list(400), FakeWindow("Invoices")],
        condition="active_window",
        window_name="Invoices",
        timeout=3,
    )

    assert answer.endswith("active window matched 'Invoices'.")
    assert seconds == pytest.approx(1, abs=0.3)


def test_a_short_timeout_leaves_time_to_read_a_window(ui: FakeUI) -> None:
    seconds, answer = ui.wait_for(
        [_list(30)], condition="element_exists", text="Item 0", timeout=0.5
    )

    assert "satisfied" in answer
    assert seconds > 0.5


def test_the_last_look_at_a_fast_window_is_complete(ui: FakeUI) -> None:
    # The last capture starts when the time is up. It must not count as cut off.
    seconds, answer = ui.wait_for(
        [_list(20, call_seconds=0.01)], condition="element_exists", text="Order 4711", timeout=3
    )

    assert 3 < seconds < 4
    assert (
        answer == "Timed out after 3.00s waiting for 'element_exists': matching element was absent."
    )


def test_a_capture_without_a_deadline_reads_everything(ui: FakeUI) -> None:
    started = ui.clock.now

    tree_state = ui.desktop([_list(400)]).get_state(use_vision=False).tree_state

    assert len(tree_state.interactive_nodes) == 400
    assert ui.clock.now - started > 10


def test_a_window_that_hangs_is_reported_after_the_element_limit(
    ui: FakeUI, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("WINDOWS_MCP_MAX_TREE_ELEMENTS", "5")

    windows = [_list(20), _list(1), _hung()]
    tree_state = ui.desktop(windows).get_state(use_vision=False).tree_state

    assert len(tree_state.interactive_nodes) == 5
    assert tree_state.failed_handles == [3]
