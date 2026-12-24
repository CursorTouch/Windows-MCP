"""The text of a page in an Electron app is taken from the elements of the page.

An Electron app is not a browser for the tree walk, so its page used to be read like a text field,
word by word. A long page blocked the program for many seconds that way, and a line ended at its
first emoji. All of the text was then listed, also what is already listed as the name of a button,
a link or a list item (#495).

The windows below go through the real Tree.get_state(). Their UI Automation elements are mocks in
the structure that Chromium gives a page: every piece of text is a TextControl without children,
and the text of a plain button is not in the tree. A letter is 10 pixels wide.
"""

from _ctypes import COMError
from collections.abc import Callable
from types import SimpleNamespace
from unittest import mock
from unittest.mock import MagicMock

import pytest
import win32gui

from windows_mcp.tree import budget
from windows_mcp.tree import service as tree_service
from windows_mcp.tree.budget import TreeElementBudget
from windows_mcp.tree.views import BoundingBox, TreeState
from windows_mcp.uia import (
    ButtonControl,
    Control,
    DocumentControl,
    EditControl,
    GroupControl,
    HyperlinkControl,
    ImageControl,
    ListItemControl,
    PatternId,
    PropertyId,
    Rect,
    SpinnerControl,
    TextControl,
    TextUnit,
    ToolBarControl,
    TreeItemControl,
    WindowControl,
)

HANDLE = 0x3011E
SCREEN = BoundingBox(left=0, top=0, right=1920, bottom=1080, width=1920, height=1080)
WINDOW_REQUEST, PAGE_REQUEST = SimpleNamespace(), SimpleNamespace()
ROLES = {
    ButtonControl: 43,
    DocumentControl: 15,
    EditControl: 42,
    HyperlinkControl: 30,
    ListItemControl: 34,
    SpinnerControl: 52,
    TreeItemControl: 36,
}
ROLE_NAMES = {
    15: "Document",
    30: "Link",
    34: "ListItem",
    36: "OutlineItem",
    42: "Text",
    43: "PushButton",
    52: "SpinButton",
}
UIA_E_ELEMENTNOTAVAILABLE = -2147220991
UIA_E_TIMEOUT = -2146233083


def _range(text: str, *rects: Rect) -> SimpleNamespace:
    """A text range, for example a line."""
    return SimpleNamespace(
        GetText=lambda max_length: text,
        GetBoundingRectangles=lambda: list(rects),
        CompareEndpoints=lambda *ends: 0,  # it doesn't go on into the next one
    )


class _Lines:
    """A text range over some lines of a longer text, like an IUIAutomationTextRange."""

    def __init__(self, text: list[tuple[str, list[Rect]]], start: int, end: int) -> None:
        self.text = text  # each line with its boxes
        self.ends = [start, end]

    def Clone(self) -> "_Lines":
        return _Lines(self.text, *self.ends)

    def GetText(self, max_length: int) -> str:
        return "".join(line for line, _ in self.text[slice(*self.ends)])

    def GetBoundingRectangles(self) -> list[Rect]:
        return [box for _, boxes in self.text[slice(*self.ends)] for box in boxes]

    def CompareEndpoints(self, end: int, other: "_Lines", other_end: int) -> int:
        return self.ends[end] - other.ends[other_end]

    def MoveEndpointByRange(self, end: int, other: "_Lines", other_end: int, waitTime: int) -> None:
        self.ends[end] = other.ends[other_end]

    def MoveEndpointByUnit(self, end: int, unit: int, count: int, waitTime: int) -> int:
        assert (unit, waitTime) == (TextUnit.Line, 0)  # by default it waits for half a second
        moved = min(count, len(self.text) - self.ends[end])
        self.ends[end] += moved
        return moved


def _element(
    control_type: type[Control],
    name: str = "",
    left: int = 0,
    top: int = 0,
    children: list[MagicMock] | None = None,
    text: str = "\ufffc",  # what a page says at an image, or at a control without text
    action: str = "",
    value: str = "",
) -> MagicMock:
    element = MagicMock(spec=control_type)
    element.CachedIsOffscreen = False
    element.CachedIsControlElement = True
    element.CachedIsEnabled = True
    element.CachedIsKeyboardFocusable = control_type in ROLES
    element.CachedHasKeyboardFocus = False
    element.CachedIsPassword = False
    element.CachedControlTypeName = control_type.__name__
    element.CachedLocalizedControlType = control_type.__name__.removesuffix("Control").lower()
    element.CachedName = element.Name = name
    element.CachedAutomationId = ""
    element.CachedBoundingRectangle = Rect(left, top, left + 10 * len(name or text), top + 20)
    element.CachedAcceleratorKey = ""
    element.CachedHelpText = ""
    element.GetCachedPattern.return_value = None  # nothing here scrolls
    element.GetPattern.return_value = None
    cached = {
        PropertyId.LegacyIAccessibleRoleProperty: ROLES.get(control_type),
        PropertyId.LegacyIAccessibleDefaultActionProperty: action,
        PropertyId.LegacyIAccessibleValueProperty: value,
    }
    element.GetCachedPropertyValue.side_effect = cached.get
    element.children = children or []
    element.range = _range(text, Rect(left, top, left + 10 * len(text), top + 20))
    return element


def _text(
    text: str, left: int, top: int, *lines: SimpleNamespace | _Lines | Exception
) -> MagicMock:
    """A piece of text, on one line unless ``lines`` are given."""
    element = _element(TextControl, text, left, top, text=text)
    element.CachedIsControlElement = False  # as in a link or a heading
    return _with_lines(element, *(lines or [element.range]))


def _with_lines(element: MagicMock, *lines: SimpleNamespace | _Lines | Exception) -> MagicMock:
    """Give an element a TextPattern of its own."""
    pattern = MagicMock()
    pattern.GetSelection.return_value = []
    pattern.GetVisibleRanges.return_value = list(lines)
    if isinstance(lines[0], Exception):
        pattern.GetVisibleRanges.side_effect = lines[0]
    element.GetPattern.side_effect = {PatternId.TextPattern: pattern}.get
    return element


def _button(text: str, left: int, top: int, name: str | None = None) -> MagicMock:
    return _element(ButtonControl, name or text, left, top, text=text)


def _electron_window(*page: MagicMock) -> SimpleNamespace:
    document = _element(DocumentControl, "Crew", children=list(page))
    document.CachedAutomationId = "RootWebArea"
    document.CachedBoundingRectangle = Rect(0, 0, 1280, 800)
    pattern = SimpleNamespace(RangeFromChild=lambda element: element.range, GetSelection=lambda: [])
    document.GetPattern.side_effect = {PatternId.TextPattern: pattern}.get
    document.GetAllWordBoundingBoxes.return_value = [("words", [Rect(0, 0, 50, 20)])]
    window = _element(WindowControl, "Crew", children=[document])
    window.ClassName = "Chrome_WidgetWin_1"
    window.BoundingRectangle = Rect(0, 0, 1280, 800)
    return SimpleNamespace(root=window, document=document, requests={})


def _capture(
    monkeypatch: pytest.MonkeyPatch,
    window: SimpleNamespace,
    limit: int = 500,
    deadline: float | None = None,
) -> TreeState:
    monkeypatch.delenv("WINDOWS_MCP_EXCLUDE_PROCESSES", raising=False)
    monkeypatch.setenv("WINDOWS_MCP_MAX_TREE_ELEMENTS", str(limit))
    tree = object.__new__(tree_service.Tree)
    tree.desktop = SimpleNamespace(
        get_screen_box=lambda: SCREEN,
        is_window_browser=lambda node: False,
    )
    tree.element_budget = TreeElementBudget(limit)

    def cached_children(node: MagicMock, request: SimpleNamespace) -> list[MagicMock]:
        window.requests[id(node)] = request
        return node.children

    helper = tree_service.CachedControlHelper
    cache_requests = SimpleNamespace(
        create_tree_traversal_cache=lambda: WINDOW_REQUEST,
        create_page_traversal_cache=lambda: PAGE_REQUEST,
    )
    with (
        mock.patch.object(tree_service, "ControlFromHandle", lambda handle: window.root),
        mock.patch.object(win32gui, "IsWindow", lambda handle: True),
        mock.patch.object(tree_service, "CacheRequestFactory", cache_requests),
        mock.patch.object(helper, "build_cached_control", lambda node, request: node),
        mock.patch.object(helper, "get_cached_children", cached_children),
        mock.patch.object(tree_service, "AccessibleRoleNames", ROLE_NAMES),
    ):
        return tree.get_state(HANDLE, [], deadline=deadline)


def _listed(tree_state: TreeState) -> list[tuple[str, str]]:
    """Type and name of what the tree lists in the window, without the page itself."""
    [window] = tree_state.semantic_tree_root.children
    return [(node.control_type, node.name) for node in window.children if node.name != "Crew"]


def test_page_is_read_by_line_and_not_word_by_word(monkeypatch: pytest.MonkeyPatch) -> None:
    """The lines are where they are on the page, with its spaces and punctuation."""
    link = _element(HyperlinkControl, "ticket 7", 40, 40, [_text("ticket 7", 40, 40)])
    sentence = [_text("See ", 0, 40), link, _text(", then run ", 120, 40), _text("fix()", 230, 40)]
    window = _electron_window(
        _text("Night shift 🌙 at pier 2", 0, 0),
        _element(GroupControl, children=sentence),
        _button("Close", 0, 80),
        _text("Mia", 0, 120),
        _text("10:41", 31, 120),  # in the next column, without a space in the source
        _text("on deck", 600, 120),
    )

    tree_state = _capture(monkeypatch, window)

    assert _listed(tree_state) == [
        ("Word", "Night shift 🌙 at pier 2"),
        ("Word", "See ticket 7, then run fix()"),
        ("Hyperlink", "ticket 7"),
        ("Button", "Close"),
        ("Word", "Mia 10:41"),
        ("Word", "on deck"),
    ]
    boxes = {node.name: node.bounding_box for node in tree_state.interactive_nodes}
    assert boxes["See ticket 7, then run fix()"].xyxy_to_string() == "(0,40,280,60)"
    window.document.GetAllWordBoundingBoxes.assert_not_called()


def test_text_comes_with_the_children_of_the_page(monkeypatch: pytest.MonkeyPatch) -> None:
    """A piece of text has no children itself, so the walk doesn't ask for them."""
    group = _element(GroupControl, children=[_text("On deck", 0, 0)])
    window = _electron_window(group)

    _capture(monkeypatch, window)

    assert window.requests == {
        id(window.root): WINDOW_REQUEST,
        id(window.document): PAGE_REQUEST,
        id(group): PAGE_REQUEST,
    }


@pytest.mark.parametrize("works", [True, False])
def test_offscreen_elements_of_the_page_are_left_out(
    monkeypatch: pytest.MonkeyPatch, works: bool
) -> None:
    """The page has its own request. It isn't tried there if it already failed in the window."""
    asked = []

    def leave_out(request: SimpleNamespace, out_of_time: Callable[[], bool]) -> None:
        asked.append(request)
        monkeypatch.setattr(request, "leaves_out_offscreen", works, raising=False)

    monkeypatch.setattr(tree_service, "leave_out_offscreen", leave_out)

    _capture(monkeypatch, _electron_window(_text("On deck", 0, 0)))

    assert asked == ([WINDOW_REQUEST, PAGE_REQUEST] if works else [WINDOW_REQUEST])


def test_names_of_listed_controls_are_not_repeated(monkeypatch: pytest.MonkeyPatch) -> None:
    message = [
        _text("Mia", 0, 0),
        _text("10:24", 40, 0),
        _element(GroupControl, children=[_text("The pump is\nready", 0, 20)]),
    ]
    capitals = _text("LOG", 0, 80)  # text-transform: uppercase
    window = _electron_window(
        _element(ListItemControl, "Mia 10:24The pump is ready", children=message),
        _element(HyperlinkControl, "Log", 0, 80, [capitals]),
        _button("Send", 0, 120),
        _element(
            HyperlinkControl,
            "İletiler 12",
            0,
            160,
            [_text("İletiler", 0, 160), _text("12", 400, 160)],
        ),
    )

    assert _listed(_capture(monkeypatch, window)) == [
        ("Listitem", "Mia 10:24The pump is ready"),
        ("Hyperlink", "Log"),
        ("Button", "Send"),
        ("Hyperlink", "İletiler 12"),
    ]


def test_name_says_each_of_its_words_once(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each item has an unread badge at one end. Only the name of the third one says that."""
    link = _element(HyperlinkControl, "ticket 7", 40, 40, [_text("ticket 7", 40, 40)])
    window = _electron_window(
        _element(ListItemControl, "Team 1", 0, 0, [_text("Team 1", 0, 0), _text("1", 400, 0)]),
        _element(
            ListItemControl,
            "See ticket 7",
            0,
            40,
            [_text("See ", 0, 40), link, _text("7", 400, 40)],
        ),
        _element(
            ListItemControl, "Team 1, 1 new", 0, 80, [_text("Team 1", 0, 80), _text("1", 400, 80)]
        ),
        _element(ListItemControl, "Team 2", 0, 120, [_text("2", 0, 120), _text("Team 2", 40, 120)]),
    )

    assert _listed(_capture(monkeypatch, window)) == [
        ("Word", "1"),
        ("Listitem", "Team 1"),
        ("Hyperlink", "ticket 7"),
        ("Word", "7"),
        ("Listitem", "See ticket 7"),
        ("Listitem", "Team 1, 1 new"),
        ("Word", "2"),
        ("Listitem", "Team 2"),
    ]


def test_other_text_of_controls_is_listed(monkeypatch: pytest.MonkeyPatch) -> None:
    disabled = _button("Delete", 0, 40)
    disabled.CachedIsEnabled = False
    file = [_text("\ue04d", 0, 0), _text("README.md", 20, 0), _text("M", 400, 0)]
    window = _electron_window(
        _element(TreeItemControl, "README.md", children=file),  # the "M" says that it is modified
        disabled,
        _text("Berth", 0, 80),
        _element(SpinnerControl, "Berth", 60, 80, text="5"),
        _text(" of 12", 70, 80),
        _button("12", 0, 120, name="Unread messages"),
        _element(ImageControl, "Harbour", 0, 160),
        _element(ToolBarControl, "Chat actions", 0, 200, text="Chat actions"),  # an empty one
    )

    assert _listed(_capture(monkeypatch, window)) == [
        ("Word", "M"),
        ("Treeitem", "README.md"),
        ("Word", "Delete"),
        ("Word", "Berth"),
        ("Word", "5"),  # a click on it goes to the field
        ("Spinner", "Berth"),
        ("Word", "of 12"),
        ("Word", "12"),
        ("Button", "Unread messages"),
    ]


def test_clickable_parts_of_a_control_keep_their_position(monkeypatch: pytest.MonkeyPatch) -> None:
    """A click on the control goes to its center. That is enough for a part which is there."""

    def clickable(text: str, left: int, top: int, label: str = "") -> MagicMock:
        return _element(GroupControl, label, left, top, [_text(text, left, top)], text, "Press")

    pump = [_text("The pump is ready. ", 0, 0), clickable("Show more", 190, 0)]
    berth = [clickable("Book", 0, 40, label="Book"), _text(" Berth 7", 40, 40)]
    window = _electron_window(
        _element(ListItemControl, "The pump is ready. Show more", 0, 0, pump),
        _element(HyperlinkControl, "Book Berth 7", 0, 40, berth),
        _element(ListItemControl, "Mia 10:41", 0, 80, [clickable("Mia 10:41", 0, 80)]),
    )

    nodes = _capture(monkeypatch, window).interactive_nodes

    assert {(node.control_type, node.name): node.center.to_string() for node in nodes[1:]} == {
        ("Listitem", "The pump is ready. Show more"): "(140,10)",
        ("Word", "Show more"): "(235,10)",
        ("Hyperlink", "Book Berth 7"): "(60,50)",
        ("Word", "Book"): "(20,50)",
        ("Listitem", "Mia 10:41"): "(45,90)",
    }


def test_wrapped_text_has_a_node_for_each_visible_line(monkeypatch: pytest.MonkeyPatch) -> None:
    text = _text(
        "Tugs wait at the buoy until noon or later",
        0,
        0,
        _range("Tugs wait at the ", Rect(100, 0, 300, 20)),
        _range("buoy ", Rect(0, 20, 60, 40), Rect(60, 90, 61, 92)),  # the second is the line break
        _range("until noon ", Rect(0, 40, 110, 42)),  # only its edge is in view
        _range("or later"),  # out of view
    )

    tree_state = _capture(monkeypatch, _electron_window(_text("Tip: ", 50, 0), text))

    words = [node for node in tree_state.interactive_nodes if node.control_type == "Word"]
    assert {node.name: node.center.to_string() for node in words} == {
        "Tip: Tugs wait at the": "(175,10)",
        "buoy": "(30,30)",
    }


def test_highlighted_code_is_read_by_line(monkeypatch: pytest.MonkeyPatch) -> None:
    """The line break and the indentation are in the text before the next colored part."""
    lines = [
        ("\n", [Rect(150, 0, 151, 20)]),
        ("    size = ship[", [Rect(0, 20, 40, 40), Rect(40, 20, 160, 40)]),
    ]
    # From the end of the first line to the end of the second one, which has its own range
    between = _text("\n    size = ship[", 0, 20, _Lines(lines, 0, 2), _Lines(lines, 1, 2))
    window = _electron_window(
        _text("def fits(ship):", 0, 0),
        between,
        _text('"length"', 158, 20),  # boxes are rounded outwards, so neighbors can overlap
        _text("]", 236, 20),
    )

    tree_state = _capture(monkeypatch, window)

    words = [node for node in tree_state.interactive_nodes if node.control_type == "Word"]
    assert [(node.name, node.bounding_box.xyxy_to_string()) for node in words] == [
        ("def fits(ship):", "(0,0,150,20)"),
        ('size = ship["length"]', "(0,20,246,40)"),
    ]


def test_wrapped_line_is_listed_once(monkeypatch: pytest.MonkeyPatch) -> None:
    """The space after the command is at the end of its line, and its range goes on after that."""
    lines = [
        (" ", [Rect(110, 0, 120, 20)]),
        ("in the harbour ", [Rect(0, 20, 150, 40)]),
        ("folder", [Rect(0, 40, 60, 60)]),
    ]
    ranges = [_Lines(lines, 0, 2), _Lines(lines, 1, 2), _Lines(lines, 2, 3)]
    window = _electron_window(
        _text("npm install", 0, 0), _text(" in the harbour folder", 0, 0, *ranges)
    )

    assert _listed(_capture(monkeypatch, window)) == [
        ("Word", "npm install"),
        ("Word", "in the harbour"),
        ("Word", "folder"),
    ]


@pytest.mark.parametrize("first", [0, 400, 960])
@pytest.mark.parametrize("control_type", [TextControl, EditControl])
def test_long_text_is_read_around_its_visible_part(
    monkeypatch: pytest.MonkeyPatch, control_type: type[Control], first: int
) -> None:
    """Chromium takes several seconds to find the visible lines of a text like this one."""
    hidden = [Rect(0, 0, 1, 20)]  # only the line break has a box
    tops = range(-20 * first, 20 * (1000 - first), 20)
    lines = [
        (f"Job {i} is done\n", [Rect(0, top, 150, top + 20)] if 0 <= top < 800 else hidden)
        for i, top in enumerate(tops)
    ]
    text = "".join(line for line, _ in lines)
    name = text if control_type is TextControl else "Log"
    log = _with_lines(_element(control_type, name, value=text), _range("not asked for"))
    pattern = log.GetPattern(PatternId.TextPattern)
    page = [*lines, ("Close", [Rect(0, 780, 50, 800)])]  # it goes on after the text
    pattern.DocumentRange = _Lines(page, 0, 1000)
    boxes = _Lines.GetBoundingRectangles

    with mock.patch.object(_Lines, boxes.__name__, autospec=True, side_effect=boxes) as asked:
        listed = _listed(_capture(monkeypatch, _electron_window(log)))

    assert [name for kind, name in listed if kind == "Word"] == [
        f"Job {i} is done" for i in range(first, first + 40)
    ]
    pattern.GetVisibleRanges.assert_not_called()
    assert asked.call_count < 100  # not once for each of the 1,000 lines


def test_not_more_than_500_lines_of_a_text_are_read(monkeypatch: pytest.MonkeyPatch) -> None:
    boxes = [
        Rect(120 * column, top, 120 * column + 90, top + 10)
        for column in range(10)
        for top in range(0, 800, 10)
    ]
    lines = [(f"Job {i}\n", [box]) for i, box in enumerate(boxes)]
    text = _text("".join(line for line, _ in lines), 0, 0)
    text.GetPattern(PatternId.TextPattern).DocumentRange = _Lines(lines, 0, 800)

    listed = _listed(_capture(monkeypatch, _electron_window(text), limit=1000))

    assert listed == [("Word", f"Job {i}") for i in range(500)]


def test_line_that_goes_on_outside_its_box_is_cut(monkeypatch: pytest.MonkeyPatch) -> None:
    """Like a record in a log without line wrapping, here with 128 visible letters."""
    record = " ".join(f"job{i}" for i in range(150))
    window = _electron_window(_text(record, 0, 0, _range(record, Rect(0, 0, 1280, 20))))

    assert _listed(_capture(monkeypatch, window)) == [("Word", f"{record[:426]}...")]


def test_lines_with_text_in_two_directions_are_listed(monkeypatch: pytest.MonkeyPatch) -> None:
    """GetText() goes from left to right, so the line break at the end of a line comes first."""
    ranges = [
        _range("\n10:41 الساعة", Rect(0, 0, 1, 20), Rect(0, 0, 50, 20), Rect(50, 0, 120, 20)),
        _range("5 الرصيف", Rect(40, 20, 50, 40), Rect(50, 20, 120, 40)),
    ]
    window = _electron_window(_text("الساعة 10:41\nالرصيف 5", 0, 0, *ranges))

    assert _listed(_capture(monkeypatch, window)) == [
        ("Word", "10:41 الساعة"),
        ("Word", "5 الرصيف"),
    ]


def test_text_in_two_directions_keeps_its_order(monkeypatch: pytest.MonkeyPatch) -> None:
    arabic = "الإصدار 3.9 متاح"
    line = _range("متاح 3.9 الإصدار", Rect(0, 0, 50, 20), Rect(50, 0, 80, 20), Rect(80, 0, 160, 20))

    tree_state = _capture(monkeypatch, _electron_window(_text(arabic, 0, 0, line)))

    [word] = [node for node in tree_state.interactive_nodes if node.control_type == "Word"]
    assert (word.name, word.bounding_box.xyxy_to_string()) == (arabic, "(0,0,160,20)")


def test_text_in_fields_is_read_by_line(monkeypatch: pytest.MonkeyPatch) -> None:
    """A rich editor has elements for its text, like the page. A plain field has none."""
    editor = _element(EditControl, "Message", 0, 0, [_text("On my way, Mia", 0, 0)])
    note = _with_lines(
        _element(EditControl, "Note", 0, 40),
        _range("Berth 5, ", Rect(0, 40, 90, 60)),
        _range("not 6", Rect(0, 60, 50, 80)),
    )
    password = _element(EditControl, "Password", 0, 100, text="••••")
    password.CachedIsPassword = True

    assert _listed(_capture(monkeypatch, _electron_window(editor, note, password))) == [
        ("Word", "On my way, Mia"),
        ("Edit", "Message"),
        ("Word", "Berth 5,"),
        ("Word", "not 6"),
        ("Edit", "Note"),
        ("Edit", "Password"),
    ]
    for field in (editor, note, password):
        field.GetAllWordBoundingBoxes.assert_not_called()


def test_text_of_a_rich_field_stays_apart(monkeypatch: pytest.MonkeyPatch) -> None:
    """A click on it goes to the field, like for a plain one. A link in it doesn't split it."""
    link = _element(HyperlinkControl, "ticket 7", 80, 0, [_text("ticket 7", 80, 0)])
    window = _electron_window(
        _text("To:", 0, 0),
        _element(EditControl, "Message", 40, 0, [_text("See ", 40, 0), link, _text(".", 160, 0)]),
        _text("(1)", 175, 0),
    )

    assert _listed(_capture(monkeypatch, window)) == [
        ("Word", "To:"),
        ("Word", "See ticket 7."),
        ("Hyperlink", "ticket 7"),
        ("Edit", "Message"),
        ("Word", "(1)"),
    ]


def test_field_out_of_view_is_not_asked_for_its_text(monkeypatch: pytest.MonkeyPatch) -> None:
    field = _with_lines(_element(EditControl, "Note", 0, 2000), _range("Berth 5"))
    field.CachedIsOffscreen = True

    assert _listed(_capture(monkeypatch, _electron_window(field))) == []
    field.GetPattern.assert_not_called()


def test_controls_come_first_at_the_element_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    berths = [
        element
        for i in range(4)
        for element in (_text(f"Berth {i}", 0, 40 * i), _button(f"Free {i}", 600, 40 * i))
    ]

    # The page, its four buttons, and as much text as still fits
    tree_state = _capture(monkeypatch, _electron_window(*berths), limit=7)

    assert _listed(tree_state) == [
        ("Word", "Berth 0"),
        ("Button", "Free 0"),
        ("Word", "Berth 1"),
        ("Button", "Free 1"),
        ("Button", "Free 2"),
        ("Button", "Free 3"),
    ]
    assert tree_state.truncated is True


def test_text_that_is_gone_is_left_out(monkeypatch: pytest.MonkeyPatch) -> None:
    gone = COMError(UIA_E_ELEMENTNOTAVAILABLE, "", (None, None, None, 0, None))
    window = _electron_window(_text("One", 0, 0), _text("Two", 0, 40, gone), _text("Three", 0, 80))

    assert _listed(_capture(monkeypatch, window)) == [("Word", "One"), ("Word", "Three")]


def test_text_that_takes_too_long_costs_no_controls(monkeypatch: pytest.MonkeyPatch) -> None:
    """No other text is asked for then, because it could take as long."""
    timeout = COMError(UIA_E_TIMEOUT, "", (None, None, None, 0, None))
    first = _text("One", 0, 0)
    page = [first, _button("Send", 0, 40), _text("Two", 0, 80, timeout), _text("Three", 0, 120)]

    tree_state = _capture(monkeypatch, _electron_window(*page))

    assert _listed(tree_state) == [("Button", "Send"), ("Word", "Three")]
    assert tree_state.failed_handles == []
    first.GetPattern.assert_not_called()


def test_no_other_text_is_read_when_the_time_is_up(monkeypatch: pytest.MonkeyPatch) -> None:
    """A capture for WaitFor has a deadline. The controls are in the cache, so they are listed."""
    now = [0.0]
    monkeypatch.setattr(budget, "monotonic", lambda: now[0])
    first, second = _text("One", 0, 0), _text("Two", 0, 80)

    def slow() -> list[SimpleNamespace]:
        now[0] += 10
        return [second.range]

    second.GetPattern(PatternId.TextPattern).GetVisibleRanges.side_effect = slow
    page = [first, _button("Send", 0, 40), second, _text("Three", 0, 120)]

    tree_state = _capture(monkeypatch, _electron_window(*page), deadline=5)

    assert _listed(tree_state) == [("Button", "Send"), ("Word", "Two"), ("Word", "Three")]
    assert tree_state.timed_out
    first.GetPattern.assert_not_called()


def test_long_text_is_read_until_the_time_is_up(monkeypatch: pytest.MonkeyPatch) -> None:
    now = [0.0]
    monkeypatch.setattr(budget, "monotonic", lambda: now[0])
    lines = [(f"Job {i} is done\n", [Rect(0, 8 * i, 150, 8 * i + 6)]) for i in range(90)]
    log = _text("".join(line for line, _ in lines), 0, 0)
    log.GetPattern(PatternId.TextPattern).DocumentRange = _Lines(lines, 0, 90)
    boxes = _Lines.GetBoundingRectangles

    def slow(text: _Lines) -> list[Rect]:
        now[0] += 0.5
        return boxes(text)

    with mock.patch.object(_Lines, "GetBoundingRectangles", slow):
        tree_state = _capture(monkeypatch, _electron_window(log), deadline=5)

    assert _listed(tree_state) == [("Word", f"Job {i} is done") for i in range(10)]
    assert tree_state.timed_out


def test_window_that_stops_answering_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    """The walk ends there. Every other piece of text would wait for the timeout as well."""
    timeout = COMError(UIA_E_TIMEOUT, "", (None, None, None, 0, None))
    first, second = _text("One", 0, 0), _text("Two", 0, 40, timeout)
    type(second).Name = mock.PropertyMock(side_effect=timeout)

    tree_state = _capture(monkeypatch, _electron_window(first, second))

    assert tree_state.failed_handles == [HANDLE]
    first.GetPattern.assert_not_called()


@pytest.mark.parametrize("case", ["merging is off", "not a Chromium window"])
def test_other_windows_are_read_word_by_word(monkeypatch: pytest.MonkeyPatch, case: str) -> None:
    window = _electron_window(_text("On deck", 0, 0))
    if case == "merging is off":
        monkeypatch.setenv("WINDOWS_MCP_MERGE_WORD_NODES", "0")
    else:
        monkeypatch.delenv("WINDOWS_MCP_MERGE_WORD_NODES", raising=False)
        window.root.ClassName = "Notepad"

    assert _listed(_capture(monkeypatch, window)) == [("Word", "words")]
    assert all(request is WINDOW_REQUEST for request in window.requests.values())
