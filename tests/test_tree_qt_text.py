"""Text fields in Qt programs are read by line, and only as far as they are in view.

They used to be read word by word, like other fields. That ended at the first empty or indented
line. Without one, it went through all of the text, also far out of view: next to a log of 1,200
lines, Snapshot took half a minute or more and then listed hardly any of the buttons in the window.

The windows below go through the real Tree.get_state(). Their fields answer as those of Qt 6.11 do,
or as those of older versions where these are different.
A letter is 10 pixels wide, a W or a Chinese one 20, and a line is 20 pixels high. The view has room
for 10 lines with 60 letters.
"""

import re
import unicodedata
from _ctypes import COMError
from bisect import bisect_right
from collections import Counter
from ctypes.wintypes import POINT
from types import SimpleNamespace
from typing import NamedTuple
from unittest import mock
from unittest.mock import MagicMock

import pytest

from tests.test_tree_page_text import _button, _capture, _element, _listed
from windows_mcp.tree import budget, qt_text
from windows_mcp.tree.views import BoundingBox, TreeState
from windows_mcp.uia import (
    Control,
    EditControl,
    GroupControl,
    PatternId,
    Rect,
    ScrollBarControl,
    TextPattern,
    TextPatternRangeEndpoint,
    TextUnit,
    UIAError,
    WindowControl,
)

VIEW = Rect(100, 100, 700, 300)
VIEW_BOX = "(100,100,700,300)"
LOG = [f"{i:04d} job {i} is done" for i in range(1000)]
# 251 lines with 556 rows. Their length doesn't tell how many each of them has: the first ones are
# shorter than the last ones, but have more. In between, some rows are empty or end within a word.
WRAPPED = [
    *(" ".join(f"{i:03d}{letter * 28}" for letter in "abc") for i in range(80)),  # of 3 rows
    *(
        line
        for i in range(10)
        for line in (
            f"{i:03d} is empty:",
            "",
            "",
            f"{i:03d}/{'berth' * 40}",  # of 4 rows
            f"{chr(0x4E00 + i) * 60} has {i:03d} berths",  # of 3 rows
        )
    ),
    *(f"{i:03d} is short" for i in range(40)),
    " ".join(f"berth{i:03d}" for i in range(96)),  # of 16 rows
    *(" ".join(f"{i:03d}w{j:02d}" for j in range(16)) for i in range(80)),  # of 2 rows
]
LONG_LINE = " ".join(f"{i:06d}" for i in range(2000))  # of 250 rows


class _QtRange:
    """A text range of Qt, in the way that UI Automation hands it over."""

    def __init__(self, field: "_QtField", start: int, end: int) -> None:
        self.field, self.start, self.end = field, start, end

    def Clone(self) -> "_QtRange":
        return _QtRange(self.field, self.start, self.end)

    def GetText(self, max_length: int) -> str:
        units = self.field.text[self.start : self.end].encode("utf-16-le", "surrogatepass")
        return units.decode("utf-16-le")

    def GetAttributeValue(self, attribute: int) -> None:
        return None

    def CompareEndpoints(self, end: int, other: "_QtRange", other_end: int) -> int:
        last = TextPatternRangeEndpoint.End
        position = self.end if end == last else self.start
        return position - (other.end if other_end == last else other.start)

    def ExpandToEnclosingUnit(self, unit: int) -> int:
        if unit == TextUnit.Word:
            self.start = re.search(r"\S*$", self.field.text[: self.start]).start()
            self.end = self._end_of_word(self.start)
        else:
            self.end = min(self.start + 1, len(self.field.text))
        return 0

    def _end_of_word(self, position: int) -> int:
        space = re.compile(r"\s").search(self.field.text, position)
        return space.end() if space else len(self.field.text)

    def Move(self, unit: int, count: int) -> int:
        text, start = self.field.text, self.start
        if unit == TextUnit.Character:
            self.start = max(0, min(start + count, len(text)))
            self.ExpandToEnclosingUnit(unit)
            return self.start - start
        # Both ends move on their own: the end behind the next space, and the start to the next
        # letter after a space. After two spaces, the range stays empty for the rest of the text.
        assert (unit, count) == (TextUnit.Word, 1)
        self.end = self._end_of_word(self.end)
        following = re.compile(r"\s(?=\S)").search(text, start)
        if following is None:
            return 0
        self.start = following.end()
        self.end = max(self.start, self.end)
        return 1

    def MoveEndpointByUnit(self, end: int, unit: int, count: int) -> None:
        assert unit == TextUnit.Character
        if end == TextPatternRangeEndpoint.Start:
            self.start = max(0, min(self.start + count, len(self.field.text)))
            self.end = max(self.start, self.end)
        else:
            self.end = max(0, min(self.end + count, len(self.field.text)))
            self.start = min(self.start, self.end)

    def GetBoundingRectangles(self) -> list[float]:
        self.field.boxes_asked_for += 1
        boxes = self.field.boxes(self.start, self.end)
        return [n for box in boxes for n in (box.left, box.top, box.width(), box.height())]


class _Row(NamedTuple):
    """A row of text on the screen. Its place is counted in rows and letters."""

    letters: range
    top: int
    left: int
    line_top: int  # where its line starts
    cell_top: int  # where the cell of the table starts that it is in


class _QtField:
    """A text field of a Qt program.

    Args:
        kind: "rich" is a QTextEdit. In a "plain" one, a QPlainTextEdit, each line has the position
            of the first one. In "scintilla", all letters have the same position, and in "quick",
            Qt Quick, none has a box.
        first: How many rows are out of view at the top.
        beside: How many letters are out of view at the start of each line.
        wrap: Whether lines are wrapped after 60 letters.
        new: The lines that Qt hasn't laid out yet, so that they count as one row: those "above" the
            view if somebody has jumped there, or those "below" it if he has read up to there.
        rtl: Whether the text goes from right to left.
        folded: How many lines an editor has hidden.
        higher: How many pixels the letters in the last line are higher than the others.
        row_height: Pixels from one row of a "plain" field to the next one.
        in_cell: A line after a table that is in a cell of another table, as the line is.
        columns: How many cells of a table are next to each other. Each one is as wide as 30 letters
            and has a margin of 2 letters.
        qt: The version. It decides what happens if there is no letter at a point, and which rows
            have no box.
    """

    def __init__(
        self,
        text: str,
        kind: str = "rich",
        first: int = 0,
        beside: int = 0,
        wrap: bool = False,
        new: str = "",
        rtl: bool = False,
        folded: int = 0,
        higher: int = 0,
        row_height: int = 20,
        in_cell: str | None = None,
        columns: int = 1,
        qt: int = 6,
    ) -> None:
        # An emoji counts as two letters in Qt, but not in QScintilla
        units = "".join(map(chr, memoryview(text.encode("utf-16-le")).cast("H")))
        self.text = text if kind == "scintilla" else units
        self.kind, self.first, self.beside, self.rtl = kind, first, beside, rtl
        self.higher, self.row_height, self.qt = higher, row_height, qt
        self.boxes_asked_for = 0
        self.first_child: Rect | None = VIEW
        self.rows: list[_Row] = []
        breaks = "\n\u2028\ufdd0\ufdd1"
        top = left = cell_top = bottom = cells = 0
        for match in re.finditer(f"(?:^|[{breaks}])([^{breaks}]*)", self.text):
            line = match[1]
            if match[0].startswith("\ufdd0"):
                cell_top = bottom if cells % columns == 0 else cell_top
                top, left, cells = cell_top, 30 * (cells % columns) + 2, cells + 1
            elif match[0].startswith("\ufdd1"):
                top, left, cell_top, cells = bottom, 0, 0, 0
            if line == in_cell:
                cell_top = top
            line_top = self.rows[-1].line_top if match[0].startswith("\u2028") else top
            row = r"[W\u4e00-\u9fff]{1,30}|\S.{0,59}(?=\s|$)|\S{60}"
            parts = [part.span() for part in re.finditer(row, line) if wrap]
            for i, (a, b) in enumerate(parts or [(0, len(line))]):
                letters = range(match.start(1) + a, match.start(1) + b)
                self.rows.append(_Row(letters, top + i, left, line_top, cell_top))
            top += i + 1
            bottom = max(bottom, top)
        self.folded = folded
        self.lines = Counter(row.line_top for row in self.rows)  # with their number of rows
        above, below = self.rows[first].line_top, first + 200 // row_height
        self.new = {
            line
            for line in self.lines
            if line < above and new == "above" or line >= below and new == "below"
        }
        # What the scroll bar counts: the rows above the view, and all of them
        self.value, self.count = self._count(self.rows[:first]), self._count(self.rows)
        self.scroll_bars = [_scroll_bar(Rect(700, 100, 720, 300), self)]
        if not wrap and max(len(row.letters) for row in self.rows) > 60:
            self.scroll_bars.append(_scroll_bar(Rect(100, 300, 700, 320), self))

    def _count(self, rows: list[_Row]) -> int:
        return sum(row.top == row.line_top or row.line_top not in self.new for row in rows)

    @property
    def maximum(self) -> int:
        return self.count - self.folded - 200 // self.row_height

    def _lay_out(self, line: int) -> None:
        if line in self.new:
            self.new.remove(line)
            self.count += self.lines[line] - 1
            if line < self.rows[self.first].line_top:
                self.value += self.lines[line] - 1

    def boxes(self, start: int, end: int) -> list[Rect]:
        """Return the boxes of a part of the text as Qt says them, one for each of its rows.

        Since 6.11, every second one is left out. Before, a row is left out if it ends within a word,
        but not the first one, and not two after each other. All lines from the start of the part to
        the end of the text are laid out.
        """
        found: list[Rect] = []
        i = self._index_of(start) if start < end else len(self.rows)
        while i < len(self.rows) and (self.new or self.rows[i].letters.start < end):
            row = self.rows[i]
            self._lay_out(row.line_top)
            a, b = max(start, row.letters.start), min(end, row.letters.stop)
            if a < b:
                box, last = self.box(a), self.box(b - 1)
                left, right = min(box.left, last.left), max(box.right, last.right)
                found.append(Rect(left, box.top, right, box.bottom))
            i += 1
            if i < len(self.rows) and (self.qt > 5 or self._ends_within_word(self.rows[i])):
                self._lay_out(self.rows[i].line_top)
                i += 1
        return found

    def _ends_within_word(self, row: _Row) -> bool:
        return self.text[row.letters.stop : row.letters.stop + 1].isalnum()

    def _index_of(self, position: int) -> int:
        return bisect_right(self.rows, position, key=lambda row: row.letters.start) - 1

    def box(self, position: int) -> Rect:
        """Return the box of a letter as Qt says it."""
        if self.kind == "quick":
            return Rect()
        row = self.rows[self._index_of(position)]
        is_last = row.line_top == self.rows[-1].line_top
        if self.kind == "rich":  # in a table, it's the position in the cell
            top = VIEW.top + 20 * (row.top - row.cell_top - self.first)
        else:  # a row out of view counts like a pixel
            top = VIEW.top + self.row_height * (row.top - row.line_top) - self.value
            top += 2 * (self.text[position] >= "\u4e00")  # its font is higher
        column = 0 if self.kind == "scintilla" else position - row.letters.start
        # An accent or a vowel sign is at the right of the letter that it belongs to
        column += unicodedata.category(self.text[position])[0] == "M"
        # In text that goes from right to left, the box is that of the letter before
        beside = 10 * (column - self.beside)
        left = VIEW.right - beside if self.rtl else VIEW.left + beside
        return Rect(left, top, left + 10, top + 20 + self.higher * is_last)

    def letter_at(self, x: int, y: int) -> int | None:
        """Return the letter that Qt finds at a point of the screen."""
        beside = VIEW.right - 1 - x if self.rtl else x - VIEW.left
        for row in self.rows:
            if self.kind in ("plain", "quick") or row.top != self.first + (y - VIEW.top) // 20:
                continue
            if self.kind == "scintilla":  # the nearest place between two letters
                place = min(row.letters.start + self.beside + round(beside / 10), row.letters.stop)
                return place if place < len(self.text) else None
            column = self.beside + beside // 10 - row.left
            if 0 <= column < len(row.letters):
                position = row.letters[column]
                # Of an emoji, it's always the first half
                return position - ("\udc00" <= self.text[position] <= "\udfff")
        return None

    def text_in_view(self, rows: int = 10) -> str:
        """Return the rows that are in view, with the spaces and line breaks between them."""
        shown = [row.letters for row in self.rows if 0 <= row.top - self.first < rows]
        return self.text[shown[0].start : shown[-1].stop].replace("\u2028", "\n").strip()

    def element(self) -> MagicMock:
        def everything(_: object = None) -> _QtRange:
            return _QtRange(self, 0, len(self.text))

        def range_at(point: POINT) -> _QtRange | None:
            position = self.letter_at(point.x, point.y)
            if position is not None:
                return _QtRange(self, position, position)
            if self.qt == 5:
                return None
            raise COMError(UIAError.UIA_E_ELEMENTNOTAVAILABLE, "", (None, None, None, 0, None))

        pattern = MagicMock()
        pattern.GetSelection.return_value = None
        pattern.GetVisibleRanges.return_value = SimpleNamespace(Length=1, GetElement=everything)
        pattern.RangeFromPoint.side_effect = range_at
        type(pattern).DocumentRange = property(everything)
        field = _element(EditControl, value=self.text)
        field.CachedFrameworkId = "Qt"
        box = Rect(98, 98, 722, 322)  # with a frame and scroll bars
        field.CachedBoundingRectangle = field.BoundingRectangle = box
        field.GetPattern.side_effect = {PatternId.TextPattern: TextPattern(pattern)}.get
        child = MagicMock(spec=GroupControl, BoundingRectangle=self.first_child)
        field.GetFirstChildControl.return_value = child if self.first_child else None
        field.FindAll.return_value = self.scroll_bars
        # As in a real control, if the walk goes word by word
        field.GetAllWordBoundingBoxes = lambda *args: Control.GetAllWordBoundingBoxes(field, *args)
        field._iter_word_ranges = lambda *args: Control._iter_word_ranges(field, *args)
        return field


def _scroll_bar(box: Rect, field: _QtField) -> MagicMock:
    bar, pattern = MagicMock(spec=ScrollBarControl, BoundingRectangle=box), MagicMock()
    type(pattern).Value = property(lambda _: float(field.value))
    type(pattern).Maximum = property(lambda _: float(field.maximum))
    bar.GetPattern.return_value = pattern
    return bar


def _read(monkeypatch: pytest.MonkeyPatch, field: _QtField, **options: float) -> TreeState:
    """Capture a window with two buttons, the field and another button."""
    children = [_button("Open", 0, 0), _button("Save", 60, 0), field.element()]
    root = _element(WindowControl, "Log", children=[*children, _button("Close", 120, 0)])
    root.ClassName = "Qt6110QWindowIcon"
    root.BoundingRectangle = Rect(0, 0, 1280, 800)
    monkeypatch.setattr(qt_text, "CreatePropertyCondition", mock.Mock())
    return _capture(monkeypatch, SimpleNamespace(root=root, requests={}), **options)


def _text(tree_state: TreeState) -> dict[str, str]:
    """Return the text that is listed, with its boxes. The buttons have to be listed, too."""
    listed = _listed(tree_state)
    assert [name for kind, name in listed if kind == "Button"] == ["Open", "Save", "Close"]
    boxes = {node.name: node.bounding_box for node in tree_state.interactive_nodes}
    return {name: boxes[name].xyxy_to_string() for kind, name in listed if kind == "Word"}


@pytest.mark.parametrize("merge_word_nodes", ["", "0", "1"])
def test_text_goes_on_after_an_empty_or_indented_line(
    monkeypatch: pytest.MonkeyPatch, merge_word_nodes: str
) -> None:
    monkeypatch.setenv("WINDOWS_MCP_MERGE_WORD_NODES", merge_word_nodes)
    field = _QtField("def fits(ship):\n    size = ship.size\n\n    return  size < 7\n")

    assert _text(_read(monkeypatch, field)) == {
        "def fits(ship):": "(100,100,250,120)",
        "size = ship.size": "(140,120,300,140)",
        "return  size < 7": "(140,160,300,180)",
    }


@pytest.mark.parametrize("first", [0, 500, 990])
def test_only_lines_in_view_are_read(monkeypatch: pytest.MonkeyPatch, first: int) -> None:
    """With all of the text, the limit of 500 elements would be reached before the toolbar."""
    field = _QtField("\n".join(LOG), first=first)

    tree_state = _read(monkeypatch, field)

    assert list(_text(tree_state)) == LOG[first : first + 10]
    assert not tree_state.truncated
    assert field.boxes_asked_for < 45  # each one takes longer the more lines come after it


@pytest.mark.parametrize("is_only_line", [False, True])
def test_wrapped_line_is_one_element(monkeypatch: pytest.MonkeyPatch, is_only_line: bool) -> None:
    """It has 40 rows. The view starts at the 20th and ends in the 30th of them."""
    words = [f"w{i:03d}" for i in range(480)]  # 12 in a row
    if is_only_line:
        field = _QtField(" ".join(words), first=20, wrap=True)
    else:
        field = _QtField(f"Start\n{' '.join(words)}\nEnd", first=21, wrap=True)

    assert _text(_read(monkeypatch, field)) == {f"...{' '.join(words[240:360])}...": VIEW_BOX}


@pytest.mark.parametrize(("kind", "rtl"), [("rich", False), ("rich", True), ("scintilla", False)])
def test_part_of_a_line_beside_the_view_is_cut(
    monkeypatch: pytest.MonkeyPatch, kind: str, rtl: bool
) -> None:
    line = "".join(f"{i:03d}." for i in range(50))

    def read(beside: int) -> list[str]:
        field = _QtField(f"{line}\nshort", kind, beside=beside, rtl=rtl)
        return list(_text(_read(monkeypatch, field)))

    assert read(0) == [f"{line[:60]}...", "short"]
    assert read(40) == [f"...{line[40:100]}..."]


@pytest.mark.parametrize(
    ("text", "lines"),
    [
        (  # each emoji counts as two letters
            "🚢🚢 Harbour\n  news 🚢",
            {"🚢🚢 Harbour": "(100,100,220,120)", "news 🚢": "(120,120,190,140)"},
        ),
        (  # Qt says that the last vowel sign is at the right of the text, where it finds no letter
            "\nHarbour\nनमस्ते",
            {"Harbour": "(100,120,170,140)", "नमस्ते": "(100,140,170,160)"},
        ),
        (  # U+2028 ends a line within a paragraph, for example after a <br>
            "Berths\u2028Pier 7\u2028",
            {"Berths": "(100,100,160,120)", "Pier 7": "(100,120,160,140)"},
        ),
        (  # U+FFFC stands for an image. It would be an element without a name.
            "Berths\n\ufffc\n\ufffcPier 7 \ufffcis free",
            {"Berths": "(100,100,160,120)", "Pier 7 is free": "(110,140,260,160)"},
        ),
    ],
)
def test_special_letters(monkeypatch: pytest.MonkeyPatch, text: str, lines: dict[str, str]) -> None:
    assert _text(_read(monkeypatch, _QtField(text))) == lines


@pytest.mark.parametrize("button", [None, Rect(690, 100, 710, 120)])
def test_text_of_a_line_edit_is_complete(
    monkeypatch: pytest.MonkeyPatch, button: Rect | None
) -> None:
    """Also the part of it that is scrolled out of view.

    A line edit has no viewport. Its first child can be the button that clears it.
    """

    def read(text: str) -> dict[str, str]:
        field = _QtField(text)
        field.first_child = button
        return _text(_read(monkeypatch, field))

    path = "C:/" + "harbour film/" * 9 + "with subtitles.mp4"  # twice as wide as the field

    assert read(path) == {path: "(98,98,722,322)"}
    assert list(read("0123456789" * 200)) == ["0123456789" * 100 + "..."]


@pytest.mark.parametrize("qt", [5, 6])
def test_tables_are_between_the_lines_around_them(monkeypatch: pytest.MonkeyPatch, qt: int) -> None:
    """Qt only gives the position of their text in the cell.

    U+FDD0 starts a cell, and U+FDD1 ends the table. A frame is the same with a single cell.
    """
    table = "\ufdd0Name\ufdd0Berth\ufdd0Aurora\ufdd0Pier 7\ufdd1"
    frame = "\ufdd0Two of them\n  are late\ufdd1"
    field = _QtField(f"Ships{table}Notes{frame}End", qt=qt)

    assert _text(_read(monkeypatch, field)) == {
        "Ships": "(100,100,150,120)",
        "Name\nBerth\nAurora\nPier 7": "(100,120,700,200)",
        "Notes": "(100,200,150,220)",
        "Two of them\nare late": "(100,220,700,260)",
        "End": "(100,260,130,280)",
    }


def test_text_after_a_table_can_be_in_a_cell_as_well(monkeypatch: pytest.MonkeyPatch) -> None:
    field = _QtField(
        "Harbour\nShips\ufdd0Outer\ufdd0Inner\ufdd1After it\ufdd1End", in_cell="After it"
    )

    assert list(_text(_read(monkeypatch, field))) == [
        "Harbour",
        "Ships",
        "Outer\nInner\nAfter it",
        "End",
    ]


def test_text_can_be_nothing_but_a_table(monkeypatch: pytest.MonkeyPatch) -> None:
    field = _QtField("\ufdd0Name\ufdd0Berth\ufdd0\ufffc\ufdd1")

    assert _text(_read(monkeypatch, field)) == {"Name\nBerth": VIEW_BOX}


@pytest.mark.parametrize("first", [0, 150, 292])
def test_only_the_part_in_view_of_a_long_table_is_read(
    monkeypatch: pytest.MonkeyPatch, first: int
) -> None:
    """Up to 100 letters before it and after it can be listed as well."""
    cells = [f"ship {i:03d} is at pier {i % 7}" for i in range(300)]
    field = _QtField("Ships\ufdd0" + "\ufdd0".join(cells) + "\ufdd1End", first=first)

    [table] = [text for text in _text(_read(monkeypatch, field)) if "pier" in text]

    in_view = [cell for cell in cells if cell in field.text_in_view()]
    assert "\n".join(in_view) in table
    assert len(table) < len("\n".join(in_view)) + 2 * 100 + len("......")


def test_cell_can_end_higher_than_the_one_before_it(monkeypatch: pytest.MonkeyPatch) -> None:
    """The view ends in the first cell, and all of the second one is in view."""
    notes = "\n".join(f"The crane at pier {i:02d} is ready" for i in range(60))
    field = _QtField(f"Notes\ufdd0{notes}\ufdd0Mia\nLeo\nAda\nTom\ufdd1End", columns=2)

    [_, table] = _text(_read(monkeypatch, field))

    assert table.startswith(notes) and "Tom" in table and "End" not in table


def test_cells_of_a_long_table_can_be_short(monkeypatch: pytest.MonkeyPatch) -> None:
    """Then the points for which Qt is asked must not all be beside them."""
    cells = [chr(0x4E00 + i) for i in range(600)]
    field = _QtField("\ufdd0" + "\ufdd0".join(cells) + "\ufdd1", first=100, columns=2)

    [table] = _text(_read(monkeypatch, field))

    assert "\n".join(cells[200:220]) in table


def test_table_that_is_out_of_view_is_left_out(monkeypatch: pytest.MonkeyPatch) -> None:
    field = _QtField("\ufdd0Name\ufdd0Berth\ufdd1" + "\n".join(LOG[:30]), first=5)

    assert list(_text(_read(monkeypatch, field))) == LOG[2:12]


def test_text_without_boxes_is_left_out(monkeypatch: pytest.MonkeyPatch) -> None:
    field = _QtField("\n".join(LOG), "quick")

    tree_state = _read(monkeypatch, field, limit=4)

    assert _text(tree_state) == {}
    assert not tree_state.truncated
    assert field.boxes_asked_for == 1


@pytest.mark.parametrize("first", [0, 500, 990])
def test_lines_in_scintilla_are_found_by_point(monkeypatch: pytest.MonkeyPatch, first: int) -> None:
    """All of its letters have the same position, but it knows the nearest one to each point."""
    field = _QtField("\n".join(LOG), "scintilla", first)

    text = _text(_read(monkeypatch, field))

    assert list(text) == LOG[first : first + 10]
    tops = [int(box.split(",")[1]) for box in text.values()]
    assert [top // 20 for top in tops] == list(range(5, 15))


def test_last_row_in_scintilla_can_be_cut_off(monkeypatch: pytest.MonkeyPatch) -> None:
    field = _QtField("\n".join(LOG), "scintilla", 500)
    field.first_child = Rect(100, 100, 700, 311)  # with 11 pixels of one more row

    assert list(_text(_read(monkeypatch, field))) == LOG[500:511]


@pytest.mark.parametrize("first", [0, 21])
def test_emoji_count_as_one_letter_in_scintilla(
    monkeypatch: pytest.MonkeyPatch, first: int
) -> None:
    """In the other fields, each of them counts as two."""
    lines = [*(f"🚢 {line}" for line in LOG[:30]), "}"]
    field = _QtField("\n".join(lines), "scintilla", first)

    assert list(_text(_read(monkeypatch, field))) == lines[first : first + 10]


def test_wrapped_and_empty_lines_in_scintilla(monkeypatch: pytest.MonkeyPatch) -> None:
    lines = [" ".join(f"{i:02d}w{j:02d}" for j in range(40)) for i in range(50)]  # of 4 rows
    field = _QtField("\n\n".join(lines), "scintilla", 101, wrap=True)

    [first, second, third] = field.text_in_view().split("\n\n")
    assert list(_text(_read(monkeypatch, field))) == [f"...{first}", second, f"{third}..."]


@pytest.mark.parametrize("first", [0, 500, 990])
def test_lines_without_positions_are_one_element(
    monkeypatch: pytest.MonkeyPatch, first: int
) -> None:
    """The scroll bar tells which of them are in view. There can be one more at the end."""
    field = _QtField("\n".join(LOG), "plain", first)

    assert _text(_read(monkeypatch, field)) == {"\n".join(LOG[first : first + 11]): VIEW_BOX}
    assert field.boxes_asked_for < 10


def test_last_line_without_a_position_can_be_a_heading(monkeypatch: pytest.MonkeyPatch) -> None:
    """Its letters are larger. The number of lines that fit in the view doesn't depend on them."""
    field = _QtField("\n".join([*LOG, "# The end"]), "plain", 500, higher=20)

    assert _text(_read(monkeypatch, field)) == {"\n".join(LOG[500:511]): VIEW_BOX}


def test_log_can_go_on_while_it_is_read(monkeypatch: pytest.MonkeyPatch) -> None:
    """There can be no letter anymore where one of the last lines started."""
    field = _QtField("\n".join(LOG), "plain", len(LOG) - 10)
    gone, boxes = field.text.rindex(LOG[-3]), field.boxes
    monkeypatch.setattr(
        field, "boxes", lambda start, end: [] if start == gone else boxes(start, end)
    )

    assert _text(_read(monkeypatch, field)) == {field.text_in_view(): VIEW_BOX}


def test_scroll_bar_counts_lines_that_are_off_the_screen(monkeypatch: pytest.MonkeyPatch) -> None:
    """The window reaches past the lower edge of the screen, and so does the field in it."""
    screen = BoundingBox(left=0, top=0, right=1920, bottom=180, width=1920, height=180)
    monkeypatch.setattr("tests.test_tree_page_text.SCREEN", screen)
    field = _QtField("\n".join(LOG), "plain", 500)

    assert _text(_read(monkeypatch, field)) == {"\n".join(LOG[500:511]): "(100,100,700,180)"}


def test_long_lines_without_positions_are_not_cut_at_the_sides(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Nothing tells which part of them is in view, so only very long ones are cut."""
    line = "".join(f"{i:03d}." for i in range(300))
    field = _QtField(f"{line}\nshort", "plain", beside=40)

    assert _text(_read(monkeypatch, field)) == {f"{line[:1000]}...\nshort": VIEW_BOX}


@pytest.mark.parametrize("first_long", [20, 200])
def test_few_wrapped_lines_without_positions(
    monkeypatch: pytest.MonkeyPatch, first_long: int
) -> None:
    """The scroll bar counts eight rows more than there are lines. They can be above the view."""
    lines = [" ".join(f"{i:03d}w{j}" for j in range(9)) for i in range(300)]
    for i in range(first_long, first_long + 8):
        lines[i] += " " + lines[i]
    field = _QtField("\n".join(lines), "plain", 100, wrap=True)

    [text] = _text(_read(monkeypatch, field))

    assert field.text_in_view() in text
    assert text.split("\n") == lines[92:111]
    assert field.boxes_asked_for < 10


@pytest.mark.parametrize("qt", [5, 6])
@pytest.mark.parametrize("row_height", [20, 26])
def test_rows_are_counted(row_height: int, qt: int) -> None:
    """Qt doesn't have a box for each of them, and which ones are missing depends on the others."""
    lines = [
        " ".join(["berth" * 8] * 3),  # of 3 rows
        "",
        "",
        "berth" * 50,  # of 5 rows
        "\u6e2f" * 75,  # of 3 rows
        "\u6e2f" * 60 + " has 7 berths",  # of 3 rows
        "Berths\u2028\u2028and piers",  # of 3 rows
        "   ",
        "short",
        " ".join(["pier"] * 60),  # of 5 rows
    ]
    for i in range(len(lines)):
        said = "\n".join(lines[i:] + lines[:i])
        field = _QtField(said, "plain", wrap=True, row_height=row_height, qt=qt)
        text = qt_text._QtText(field.element().GetPattern(PatternId.TextPattern))

        above = [text.rows_above(match.start()) for match in re.finditer("^", said, re.MULTILINE)]

        assert above == [row.top for row in field.rows if row.top == row.line_top]
        assert text.rows == len(field.rows)


@pytest.mark.parametrize("qt", [5, 6])
@pytest.mark.parametrize("new", ["", "above", "below"])
def test_many_wrapped_lines_without_positions(
    monkeypatch: pytest.MonkeyPatch, new: str, qt: int
) -> None:
    """Qt is asked how many rows are above a line, until that is one at the top of the view.

    Before that, it has to lay out all lines. Otherwise, the scroll bar counts too few rows.
    """
    for first in range(7, 547, 16):
        field = _QtField("\n".join(WRAPPED), "plain", first, wrap=True, new=new, qt=qt)

        [text] = _text(_read(monkeypatch, field))

        assert field.text_in_view(rows=11) in text
        assert len(text.split("\n")) <= 2 * 10
        assert field.boxes_asked_for < 30


def test_long_text_without_positions_is_laid_out(monkeypatch: pytest.MonkeyPatch) -> None:
    lines = [" ".join(f"{i:03d}w{j:02d}" for j in range(25)) for i in range(700)]  # of 4 rows
    field = _QtField("\n".join(lines), "plain", 1402, wrap=True, new="below")

    [text] = _text(_read(monkeypatch, field))

    assert field.text_in_view() in text
    assert len(text.split("\n")) <= 2 * 10


@pytest.mark.parametrize("qt", [5, 6])
@pytest.mark.parametrize("new", ["", "above", "below"])
def test_line_breaks_within_paragraphs_without_positions(
    monkeypatch: pytest.MonkeyPatch, new: str, qt: int
) -> None:
    """Until Qt has laid out a paragraph, the scroll bar counts all of its lines as one row."""
    paragraphs = [f"{i:03d} Berths\u2028\u2028and\n\u2028piers" for i in range(150)]  # of 5 rows
    field = _QtField("\n".join(paragraphs), "plain", 401, wrap=True, new=new, qt=qt)

    [text] = _text(_read(monkeypatch, field))

    assert field.text_in_view() in text
    assert text.count("Berths") <= 2 * 10


@pytest.mark.parametrize(("first", "lines"), [(0, WRAPPED[:11]), (546, WRAPPED[-10:])])
def test_wrapped_lines_at_the_ends_of_a_text_without_positions(
    monkeypatch: pytest.MonkeyPatch, first: int, lines: list[str]
) -> None:
    """Each line has at least one row, so no others can be in view there, however long the text is."""
    monkeypatch.setattr(qt_text, "_COUNTABLE", 0)
    field = _QtField("\n".join(WRAPPED), "plain", first, wrap=True)

    assert _text(_read(monkeypatch, field)) == {"\n".join(lines): VIEW_BOX}
    assert field.boxes_asked_for < 10


@pytest.mark.parametrize("qt", [5, 6])
@pytest.mark.parametrize(
    ("lines", "first"),
    [
        ([LONG_LINE], (0, 95, 240)),
        ([LONG_LINE[i : i + 1700] for i in range(0, 14000, 1701)], (0, 25, 96)),  # of 31 rows
        ([*WRAPPED[:20], LONG_LINE, *WRAPPED[-20:]], (30, 57, 200, 305, 315)),
    ],
)
def test_long_wrapped_lines_without_positions(
    monkeypatch: pytest.MonkeyPatch, lines: list[str], first: tuple[int, ...], qt: int
) -> None:
    """If a line has more than two pages, only its rows in view are listed."""
    for row in first:
        field = _QtField("\n".join(lines), "plain", row, wrap=True, new="above", qt=qt)

        [text] = _text(_read(monkeypatch, field))

        assert field.text_in_view(rows=11) in text
        assert len(re.findall(r"\d{6}", text)) <= 13 * 8


def test_wrapped_lines_of_up_to_two_pages_are_listed_as_a_whole(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """It would take about 20 requests for each of them to find the letters in view."""
    lines = [
        *WRAPPED[-12:],
        *(LONG_LINE[i : i + 1098] for i in range(0, 14000, 1099)),
    ]  # of 20 rows
    for first in (10, 30, 50, 90):
        field = _QtField("\n".join(lines), "plain", first, wrap=True)

        [text] = _text(_read(monkeypatch, field))

        assert field.text_in_view() in text
        assert f"\n{text}\n" in "\n".join(["", *lines, ""])
        last = text.split("\n")[-1]
        assert len(last) < 1000 or field.text_in_view()[-6:] in last
        assert field.boxes_asked_for < 30


@pytest.mark.parametrize("qt", [5, 6])
def test_view_can_end_in_a_long_wrapped_line(monkeypatch: pytest.MonkeyPatch, qt: int) -> None:
    """No other line can be in view then."""
    lines = [*WRAPPED[:20], LONG_LINE, *WRAPPED[-20:]]
    field = _QtField("\n".join(lines), "plain", 200, wrap=True, qt=qt)

    [text] = _text(_read(monkeypatch, field))

    assert re.fullmatch(r"\.\.\.[\d ]+\.\.\.", text)


@pytest.mark.parametrize("qt", [5, 6])
def test_row_can_be_higher_than_its_letters(monkeypatch: pytest.MonkeyPatch, qt: int) -> None:
    field = _QtField("\n".join(WRAPPED), "plain", 300, wrap=True, row_height=26, qt=qt)

    [text] = _text(_read(monkeypatch, field))

    assert field.text_in_view() in text
    assert len(text.split("\n")) <= 2 * 10


@pytest.mark.parametrize(("lines", "first"), [(LOG, 500), (WRAPPED, 300)])
def test_scroll_bar_can_go_past_the_end(
    monkeypatch: pytest.MonkeyPatch, lines: list[str], first: int
) -> None:
    """Some editors can be scrolled until only the last line is in view."""
    field = _QtField("\n".join(lines), "plain", first, wrap=True, folded=-9)

    [text] = _text(_read(monkeypatch, field))

    assert field.text_in_view() in text
    assert len(text.split("\n")) <= 2 * 10


@pytest.mark.parametrize("in_view", [LOG[500:510], LOG[508:518]])
def test_scroll_bar_leaves_out_folded_lines(
    monkeypatch: pytest.MonkeyPatch, in_view: list[str]
) -> None:
    """They can be above the view or below it, so as many more lines are listed."""
    field = _QtField("\n".join(LOG), "plain", 500, folded=8)

    [text] = _text(_read(monkeypatch, field))

    assert "\n".join(in_view) in text
    assert len(text.split("\n")) <= 2 * 10


@pytest.mark.parametrize(
    ("lines", "folded", "countable", "is_counted"),
    [
        (WRAPPED, 0, 10_000, False),  # the text is too long
        (LOG, 300, 1_000_000, False),  # an editor has folded too many lines
        (WRAPPED, 50, 1_000_000, True),
    ],
)
def test_there_are_only_dots_if_it_is_unclear_which_lines_are_in_view(
    monkeypatch: pytest.MonkeyPatch,
    lines: list[str],
    folded: int,
    countable: int,
    is_counted: bool,
) -> None:
    """Other lines would look as if they were in view. The field can still be clicked."""
    monkeypatch.setattr(qt_text, "_COUNTABLE", countable)
    field = _QtField("\n".join(lines), "plain", 300, wrap=True, folded=folded)

    assert _text(_read(monkeypatch, field)) == {"...": VIEW_BOX}
    assert (field.boxes_asked_for > 10) == is_counted


def test_text_that_takes_too_long_to_lay_out_is_left_out(monkeypatch: pytest.MonkeyPatch) -> None:
    """The request fails after five seconds."""
    field = _QtField("\n".join(WRAPPED), "plain", 300, wrap=True)
    boxes = field.boxes

    def slow(start: int, end: int) -> list[Rect]:
        if not start:
            raise COMError(UIAError.UIA_E_TIMEOUT, "", (None,) * 5)
        return boxes(start, end)

    monkeypatch.setattr(field, "boxes", mock.Mock(side_effect=slow))

    assert _text(_read(monkeypatch, field)) == {}
    assert field.boxes.mock_calls.count(mock.call(0, 1)) == 1


def test_text_without_a_scroll_bar_is_listed_from_the_start(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """All of it can be in view. If not, nothing tells which part is."""

    def read(lines: list[str]) -> dict[str, str]:
        field = _QtField("\n".join(lines), "plain", 7)
        field.scroll_bars.clear()
        return _text(_read(monkeypatch, field))

    assert read(LOG[:30]) == {"\n".join(LOG[:30]): VIEW_BOX}
    assert read(LOG) == {"\n".join(LOG)[:20_000] + "...": VIEW_BOX}


def test_program_that_hangs_is_only_asked_once(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each request takes five seconds then."""
    field = _QtField("\n".join(LOG))
    field.letter_at = mock.Mock(side_effect=COMError(UIAError.UIA_E_TIMEOUT, "", (None,) * 5))

    assert _text(_read(monkeypatch, field)) == {}
    assert field.letter_at.call_count == 1


def _slow_down(monkeypatch: pytest.MonkeyPatch) -> None:
    """Let each request for boxes take half a second."""
    now = [0.0]
    monkeypatch.setattr(budget, "monotonic", lambda: now[0])
    boxes = _QtRange.GetBoundingRectangles

    def slow(text: _QtRange) -> list[float]:
        now[0] += 0.5
        return boxes(text)

    monkeypatch.setattr(_QtRange, "GetBoundingRectangles", slow)


def test_no_more_lines_are_read_when_the_time_is_up(monkeypatch: pytest.MonkeyPatch) -> None:
    """A capture for WaitFor has a deadline."""
    _slow_down(monkeypatch)

    tree_state = _read(monkeypatch, _QtField("\n".join(LOG)), deadline=5)

    assert [name for kind, name in _listed(tree_state) if kind == "Word"] == LOG[:4]
    assert tree_state.timed_out


def test_no_more_rows_are_counted_when_the_time_is_up(monkeypatch: pytest.MonkeyPatch) -> None:
    _slow_down(monkeypatch)
    field = _QtField("\n".join(WRAPPED), "plain", 300, wrap=True)

    tree_state = _read(monkeypatch, field, deadline=3)

    assert [name for kind, name in _listed(tree_state) if kind == "Word"] == ["..."]
    assert tree_state.timed_out


def test_no_more_long_lines_are_read_when_the_time_is_up(monkeypatch: pytest.MonkeyPatch) -> None:
    """It takes about 25 requests to find the letters of such a line that are in view."""
    _slow_down(monkeypatch)
    field = _QtField(f"{LONG_LINE}\nNext {LONG_LINE}", "plain", 245, wrap=True)

    tree_state = _read(monkeypatch, field, deadline=18)

    [text] = [name for kind, name in _listed(tree_state) if kind == "Word"]
    assert text.endswith(LONG_LINE[-300:])
    assert tree_state.timed_out
    assert field.boxes_asked_for <= 2 * 18 + 1


@pytest.mark.parametrize("kind", ["plain", "rich"])
@pytest.mark.parametrize(("deadline", "is_found"), [(5, False), (12, True)])
def test_search_in_a_long_line_ends_when_the_time_is_up(
    monkeypatch: pytest.MonkeyPatch, kind: str, deadline: int, is_found: bool
) -> None:
    """For each letter, Qt goes through all rows after it.

    If the search already knows where the view starts, the rows that it has found there are listed.
    """
    _slow_down(monkeypatch)
    field = _QtField(LONG_LINE, kind, 95, wrap=True)

    tree_state = _read(monkeypatch, field, deadline=deadline)

    words = [int(word) for word in re.findall(r"\d{6}", str(_listed(tree_state)))]
    assert bool(words) == is_found
    assert set(words) <= set(range(94 * 8, 107 * 8))  # there are 8 of them in a row
    assert tree_state.timed_out
    assert field.boxes_asked_for <= 2 * deadline + 1
