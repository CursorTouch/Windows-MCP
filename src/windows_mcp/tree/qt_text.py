"""Reading the text that is in view in the text fields of Qt programs.

Other fields are read by ``Control.GetAllWordBoundingBoxes()``, which goes word by word through the
text that the program calls visible. Qt (checked with versions from 5.15 to 6.12) has its own ways
there:

- It calls all of the text visible, also what is scrolled out of view.
- Moving by word gets stuck where two spaces or line breaks follow each other, so at the first
  empty line or indentation.
- To find the box of a word, it goes through all lines from there to the end of the text. With
  10,000 lines, that takes 40 to 70 ms.
- In a ``QPlainTextEdit``, every line has the position of the first one, and in a QScintilla
  editor, every letter has the same position.
- In a table or a frame, text has its position in the cell.

So the text is read at once here, and Qt is only asked where a line starts and where it ends. Where
that doesn't help, it is asked which letter is at a point of the screen. In a ``QPlainTextEdit``, it
never finds one, so the scroll bar has to do.
"""

from __future__ import annotations

import re
from _ctypes import COMError
from bisect import bisect_left, bisect_right
from collections.abc import Callable
from functools import cached_property
from itertools import accumulate, pairwise
from operator import itemgetter

from windows_mcp.desktop.utils import repair_surrogates
from windows_mcp.uia import (
    Control,
    ControlType,
    CreatePropertyCondition,
    PatternId,
    PropertyId,
    RangeValuePattern,
    Rect,
    TextPattern,
    TextPatternRangeEndpoint,
    TextUnit,
    TreeScope,
    UIAError,
)

# U+FDD0 starts each cell of a table, and U+FDD1 ends the table. A frame is like a table with one
# cell. If a table is in a cell of another one, the text after it isn't recognized as part of that.
_TABLE = re.compile("(?:\ufdd0[^\ufdd1]*)?\ufdd1")
# A line without the white space around it. U+FFFC stands for an image.
_LINE = re.compile("[^\\s\ufffc](?:.*[^\\s\ufffc])?")
_EDGE = 2  # pixels of a line that show nothing of its text
# At most so many letters of a QLineEdit, or of a line that is wider than a QPlainTextEdit, are
# listed. Up to that length, a table is listed as a whole, even if it sticks out.
_LONGEST = 1000
_AROUND = 100  # letters around the view that are listed if a longer table goes on there
# The rows of a longer text aren't counted. Qt has to lay out all lines for that. With a million
# letters, this takes one to four seconds, and after five, the request would fail.
_COUNTABLE = 1_000_000


def _rows_down(a: Rect, b: Rect) -> int:
    """Return how many rows a box is below another one. Rows can be higher than their letters."""
    return (b.top - a.top + b.height() // 4) // b.height()


class _QtText:
    """The text of a field, and where Qt says that its letters are."""

    def __init__(self, pattern: TextPattern) -> None:
        self._pattern = pattern
        self._document = pattern.DocumentRange
        text = self._document.GetText(-1)
        start, end = TextPatternRangeEndpoint.Start, TextPatternRangeEndpoint.End
        if self._document.CompareEndpoints(end, self._document, start) != len(text):
            # An emoji counts as two letters in Qt, but not in QScintilla
            units = text.encode("utf-16-le", "surrogatepass")
            text = "".join(map(chr, memoryview(units).cast("H")))
        self.paragraphs = text
        self.text = text.replace("\u2028", "\n")  # U+2028 is a line break within a paragraph
        self._letter = self._document.Clone()
        self._letter.textRange.ExpandToEnclosingUnit(TextUnit.Character)
        self._position = 0
        self.boxes: dict[int, Rect] = {}
        self._placed: dict[int, bool] = {}

    def box(self, position: int) -> Rect:
        """Return the box of a letter. It is empty if Qt doesn't know where that is."""
        if position not in self.boxes:
            # Not with TextRange.Move(): its time.sleep(), even one of 0 seconds, lets other
            # programs run first
            distance = position - self._position
            self._position += self._letter.textRange.Move(TextUnit.Character, distance)
            self.boxes[position] = next(iter(self._letter.GetBoundingRectangles()), Rect())
        return self.boxes[position]

    def _row_boxes(self, start: int, end: int) -> list[Rect]:
        """Return the boxes that Qt has for the rows of a part of the text."""
        part = self._document.Clone()
        move, unit = part.textRange.MoveEndpointByUnit, TextUnit.Character
        move(TextPatternRangeEndpoint.Start, unit, start)
        move(TextPatternRangeEndpoint.End, unit, end - len(self.text))
        return part.GetBoundingRectangles()

    @cached_property
    def _skips_rows(self) -> bool:
        """Return whether Qt leaves out every second row, as it does since 6.11.

        Then only one of two ranges has a box for the last row: either the one from the start of its
        line, or the one from the line break before that.
        """
        end = len(self.text.rstrip("\n"))
        start = self.text.rfind("\n", 0, end) + 1
        return self._row_boxes(start - 1, end)[-1:] != self._row_boxes(start, end)[-1:]

    def rows_of(self, start: int, end: int) -> list[tuple[int, Rect]]:
        """Return the rows of a line in a ``QPlainTextEdit``, with their numbers and boxes.

        Some can be missing, but never two after each other, and not the first or the last one.
        """
        boxes = [*self._row_boxes(start, end), self.box(end - 1)]
        rises = (_rows_down(a, b) for a, b in pairwise(boxes))
        return list(zip(accumulate(rises, initial=0), boxes))

    def _rows_from(self, start: int) -> int:
        """Return how many rows there are from the start of a line on. It can't be the first line.

        Empty rows have no box. Since Qt 6.11, every second row is left out, and those are in the
        range from the line break before the line. In older versions, a row can be left out if it
        ends within a word. The next box is two rows lower then.
        """
        paragraphs = 1 + self.paragraphs.count("\n", start)
        rest = self.text[start:]
        start = len(self.text) - len(rest.lstrip("\n"))
        boxes = self._row_boxes(start, len(self.text))
        if self._skips_rows:
            others = self._row_boxes(start - 1, len(self.text))
            return len(boxes) + len(others) + rest.split("\n").count("")
        # All lines have the same position, so a box that isn't lower than the one before it is in
        # the next line
        top = min(boxes, key=lambda box: box.top, default=Rect())
        rises = (max(0, _rows_down(a, b)) or _rows_down(top, b) for a, b in pairwise([top, *boxes]))
        return paragraphs + sum(rises)

    @cached_property
    def rows(self) -> int:
        """Return how many rows a ``QPlainTextEdit`` has."""
        # Qt lays out all lines for this box. Before, the scroll bar can count a wrapped line as one
        # row, and the other boxes move with it.
        self.box(0)
        self.boxes.clear()
        line, line_break, _ = self.paragraphs.partition("\n")
        rows = 1 + self.rows_of(0, len(line.rstrip()))[-1][0] if line.strip() else 1
        return rows + self._rows_from(len(line) + 1) if line_break else rows

    def rows_above(self, start: int) -> int:
        """Return how many rows there are above a line in a ``QPlainTextEdit``."""
        return self.rows - self._rows_from(start) if start else 0

    def letter_at(self, x: int, y: int) -> int | None:
        """Return the letter at a point of the screen, or None if Qt doesn't find one there."""
        try:
            letter = self._pattern.RangeFromPoint(x, y)
        except COMError as error:
            if error.hresult != UIAError.UIA_E_ELEMENTNOTAVAILABLE:
                raise
            return None  # in Qt 6
        if letter is None:
            return None  # in Qt 5
        start = TextPatternRangeEndpoint.Start
        return letter.CompareEndpoints(start, self._document, start)

    def letters_near(self, box: Rect, rows: range, count: int) -> list[int]:
        """Return letters in a box, from the first few rows of points that have any.

        They can miss some short words. Each row starts at another place, so that the points are
        not all between two columns of a table.
        """
        found: list[int] = []
        for i, y in enumerate(rows):
            points = ((x, y) for x in range(box.left + 24 * i % 60, box.right, 60))
            letters = [letter for x, y in points if (letter := self.letter_at(x, y)) is not None]
            if letters:
                found += letters
                count -= 1
                if not count:
                    break
        return found

    def is_placed(self, line: tuple[int, int]) -> bool:
        """Return whether a line is where its boxes are, so whether Qt finds its last letter there.

        It can also find another letter close to it, or only one at the left of the box: an emoji or
        an accent can be a few letters, and in text that goes from right to left, each box is that
        of the letter before.
        """
        start, end = line
        # The lines between two tables are all in the same cell, or all outside of them
        table = self.text.rfind("\ufdd1", 0, start)
        if table not in self._placed:
            box = self.box(end - 1)
            found = (self.letter_at(x, box.ycenter()) for x in (box.xcenter(), box.left - _EDGE))
            self._placed[table] = any(
                letter is not None and max(start, end - 20) <= letter < end for letter in found
            )
        return self._placed[table]


def _part(text: str, start: int, end: int) -> str:
    """Return a part of a text, with dots where it goes on."""
    before = "..." if text[:start].strip() else ""
    after = "..." if text[end:].strip() else ""
    return f"{before}{repair_surrogates(text[start:end]).replace('\ufffc', '')}{after}"


def _viewport(field: Control) -> Rect | None:
    """Return the part of a field that shows text, so without its frame and its scroll bars.

    That is its first child. A ``QLineEdit`` has no such part, but it can have a button there.
    """
    box, child = field.BoundingRectangle, field.GetFirstChildControl()
    inner = child.BoundingRectangle if child is not None else Rect()
    is_viewport = 2 * inner.width() > box.width() and 2 * inner.height() > box.height()
    return inner if is_viewport else None


def _scroll_bar(field: Control) -> RangeValuePattern | None:
    """Return the position of the vertical scroll bar of a field."""
    is_bar = CreatePropertyCondition(PropertyId.ControlTypeProperty, ControlType.ScrollBarControl)
    for bar in field.FindAll(TreeScope.TreeScope_Descendants, is_bar):
        if bar.BoundingRectangle.height() > bar.BoundingRectangle.width():
            return bar.GetPattern(PatternId.RangeValuePattern)
    return None


def _line_in_view(
    text: _QtText, start: int, end: int, view: Rect, out_of_time: Callable[[], bool]
) -> list[tuple[str, Rect]]:
    """Return the part of a line that is in view, with its box. The line can be wrapped."""
    top, bottom = view.top + _EDGE, view.bottom - _EDGE
    a, b = start, end - 1  # the first and the last letter in view
    if text.box(a).bottom <= top or text.box(b).top >= bottom:
        # Only some of its rows are in view. The space where Qt wraps it has no box. If the time is
        # up, the search ends, and only the rows that it has found in view by then are returned.
        letters = [i for i in range(start, end) if not text.text[i].isspace()]
        a = bisect_left(letters, True, key=lambda i: out_of_time() or text.box(i).bottom > top)
        b = bisect_left(letters, True, a, key=lambda i: out_of_time() or text.box(i).top >= bottom)
        if a == b:
            return []
        a, b = letters[a], letters[b - 1]
    first, last = text.box(a), text.box(b)
    if last.top >= first.bottom:  # several rows, as wide as the field
        box = Rect(view.left, first.top, view.right, last.bottom)
    else:
        x1, x2 = min(first.left, last.left), max(first.right, last.right)
        box = Rect(x1, min(first.top, last.top), x2, max(first.bottom, last.bottom))
        if box.right <= view.left or box.left >= view.right:
            return []
        left, right = (a, b) if first.left <= last.left else (b, a)
        if box.left < view.left:
            left = text.letter_at(view.left + _EDGE, box.ycenter()) or left
        if box.right > view.right:
            right = text.letter_at(view.right - _EDGE, box.ycenter()) or right
        a, b = min(left, right), max(left, right)
    return [(_part(text.text[start:end], a - start, b + 1 - start), box.intersect(view))]


def _tables_in_view(text: _QtText, start: int, end: int, space: Rect) -> list[tuple[str, Rect]]:
    """Return the text of the tables and frames between two lines, as one element.

    The first line ends at ``start``, the next one starts at ``end``, and ``space`` is between them.
    """
    content = re.sub("[\ufdd0\ufdd1]", "\n", text.text[start:end])
    if not content.replace("\ufffc", "").strip() or space.height() <= 2 * _EDGE:
        return []
    a, b = 0, len(content)
    if b > _LONGEST:
        # Look for the first and the last letter in view. A cell can end higher than the one before
        # it, so that takes more rows at the end.
        down = range(space.top + _EDGE, space.bottom, 12)
        up = range(space.bottom - _EDGE, space.top, -12)
        first = min(text.letters_near(space, down, 4), default=end)
        last = max(text.letters_near(space, up, 12), default=start)
        a, b = max(0, first - start - _AROUND), last - start + _AROUND
        if a >= b:  # there are only images
            return []
    return [(re.sub(r"\s*\n\s*", "\n", _part(content, a, b)).strip(), space)]


def _lines_by_position(
    text: _QtText,
    lines: list[tuple[int, int]],
    view: Rect,
    out_of_time: Callable[[], bool],
) -> list[tuple[str, Rect]]:
    """Return the lines in view of a ``QTextEdit``, and the tables between them."""
    top, bottom = view.top + _EDGE, view.bottom - _EDGE

    def is_above(i: int) -> bool:
        """Return whether a line is above the view. If its position is unknown, the next one counts."""
        line = next(filter(text.is_placed, lines[i:]), None)
        return line is not None and text.box(line[1] - 1).bottom <= top

    begin = 0
    table, table_top = 0, view.top  # where the tables before the next line start
    if is_above(0):
        begin = bisect_left(range(len(lines)), True, key=lambda i: not is_above(i))
        table = lines[begin - 1][1]
        table_top = text.box(table - 1).bottom

    found: list[tuple[str, Rect]] = []
    for start, end in filter(text.is_placed, lines[begin:]):
        if out_of_time():
            break
        line_top = text.box(start).top
        space = Rect(view.left, table_top, view.right, line_top).intersect(view)
        found += _tables_in_view(text, table, start, space)
        if line_top >= bottom:
            break
        found += _line_in_view(text, start, end, view, out_of_time)
        table, table_top = end, text.box(end - 1).bottom
    else:
        space = Rect(view.left, table_top, view.right, view.bottom).intersect(view)
        found += _tables_in_view(text, table, len(text.text), space)
    return found


def _lines_by_point(
    text: _QtText,
    lines: list[tuple[int, int]],
    view: Rect,
    step: int,
    out_of_time: Callable[[], bool],
) -> list[tuple[str, Rect]]:
    """Return the lines in view of a QScintilla editor.

    All of its letters have the same position. But for each point, it tells the nearest letter.
    There are ``step`` pixels between the points, which is less than the height of a row.
    """
    rows: dict[tuple[int, int], list[tuple[int, int, int]]] = {}  # of each line
    bottom = view.bottom - _EDGE
    for y in (*range(view.top + _EDGE, bottom, step), bottom):
        start = text.letter_at(view.left + _EDGE, y)
        if start is None or out_of_time():
            break  # below the text
        end = text.letter_at(view.right - _EDGE, y)
        end = len(text.text) if end is None else end
        i = bisect_right(lines, start, key=itemgetter(1))
        if i < len(lines) and lines[i][0] < end:  # not an empty line
            row = max(start, lines[i][0]), min(end, lines[i][1]), y
            rows.setdefault(lines[i], []).append(row)
    found = []
    for (start, end), shown in rows.items():
        (a, _, top), (_, b, bottom) = shown[0], shown[-1]
        part = _part(text.text[start:end], a - start, b - start)
        found.append((part, Rect(view.left, top, view.right, bottom + 1)))
    return found


def _lines_at(text: _QtText, lines: list[tuple[int, int]], row: int) -> tuple[int, int]:
    """Return the first and the last line that can be at a row of a ``QPlainTextEdit``.

    Qt is asked how many rows are above a line, until that is one at the row, or up to five rows
    above it.
    """
    starts = [*(start for start, _ in lines), len(text.text)]
    first, above = 0, 0
    last, below = len(lines), text.rows
    while row - above > 5 and last - first > 1:
        # It is there if all rows between the first and the last line have as many letters
        letters = (row - above) * (starts[last] - starts[first]) // (below - above)
        line = bisect_right(starts, starts[first] + letters, first + 2, last) - 1
        rows = text.rows_above(starts[line])
        if rows <= row:
            first, above = line, rows
        else:
            last, below = line, rows
    return first, min(first + row - above, last - 1)  # each line has at least one row


def _lines_by_scroll_bar(
    field: Control,
    text: _QtText,
    height: int,
    viewport: Rect,
    out_of_time: Callable[[], bool],
) -> str:
    """Return the lines in view of a ``QPlainTextEdit``, where all of them have the same position.

    Its scroll bar tells how many rows are above the view. A line has one row, and more of them if
    it is wrapped. Often, that leaves only a few lines that can be in view, for example at both ends
    of the text, and these are returned. Otherwise, the rows of the lines above have to be counted.

    That takes too long in a very long text, and the scroll bar doesn't count lines that an editor
    has folded. If it is still unclear which lines are in view, only dots are returned, because
    other lines would look as if they were.
    """
    bar = _scroll_bar(field)
    if bar is None:  # all of the text is in view, or nothing tells which part of it is
        return _part(text.text, 0, 20 * _LONGEST)
    # The scroll bar can count the rows of a paragraph as one, also if there is a U+2028 in it
    lines = [match.span() for match in re.finditer(r"^(?:.*\S)?", text.paragraphs, re.MULTILINE)]
    page = max(1, viewport.height() // height)
    row = int(bar.Value)
    more = int(bar.Maximum) + page - len(lines)  # rows of wrapped lines, or minus the folded lines
    first, last = max(0, row - max(0, more)), min(len(lines), row + max(0, -more) + page + 1)
    long = next((line for line in lines[first:last] if line[1] - line[0] > _LONGEST), None)
    is_wrapped = long is not None and text.box(long[1] - 1).top > text.box(long[0]).top

    if is_wrapped or last - first > 2 * page:
        if more < 0 or len(text.text) > _COUNTABLE:
            return "..."
        count = text.rows  # Qt lays out all lines for that, and then the scroll bar is right
        row = int(bar.Value)
        if out_of_time() or not 0 < count - int(bar.Maximum) <= page:
            return "..."
        first, last = _lines_at(text, lines, row)
        last += page + 1

    shown = []
    for start, end in lines[first:last]:
        if not is_wrapped or end - start <= _LONGEST:
            shown.append(_part(text.text[start:end], 0, _LONGEST))
            continue
        top = row - text.rows_above(start)  # which of its rows is at the top of the view
        if top < -page or out_of_time():
            break  # the view ends above this line, or it takes too long to read it
        rows = text.rows_of(start, end)
        if rows[-1][0] <= 2 * page:
            shown.append(_part(text.text[start:end], 0, end - start))
        elif boxes := [box for i, box in rows if top - 1 <= i <= top + page + 1]:
            # Only the rows in view. For Qt, this line is where the first one is.
            view = Rect(viewport.left, boxes[0].top, viewport.right, boxes[-1].bottom)
            shown += [part for part, _ in _line_in_view(text, start, end, view, out_of_time)]
        if rows[-1][0] >= top + page:
            break  # the view ends in this line
    return "\n".join(shown)


def text_in_view(
    field: Control, view: Rect, out_of_time: Callable[[], bool] = lambda: False
) -> list[tuple[str, Rect]]:
    """Return the text that is in view in a text field of a Qt program, with its boxes.

    That is one box for each line, whether it is wrapped or not, and one for the tables between two
    lines. If Qt doesn't tell where the lines are, they are one text with the box of the field.

    Args:
        field: The text field.
        view: The part of it that is on the screen.
        out_of_time: Whether the capture has to stop. Then the rest of the text is left out.
    """
    pattern = field.GetPattern(PatternId.TextPattern)
    if pattern is None:
        return []
    text = _QtText(pattern)
    without_tables = _TABLE.sub(lambda table: "\n" * len(table[0]), text.text)
    has_tables = without_tables != text.text
    lines = [match.span() for match in _LINE.finditer(without_tables)]
    letter = text.box(lines[-1][0]) if lines else Rect()
    if not letter.height() and not has_tables:
        return []  # in Qt Quick, no letter has a box
    viewport = _viewport(field)
    if viewport is None:
        # A QLineEdit. All of its text is useful, also what is scrolled out of view.
        return [(_part(text.text.strip(), 0, _LONGEST), view)]
    view = viewport.intersect(view)
    if has_tables or text.is_placed(lines[-1]):
        return _lines_by_position(text, lines, view, out_of_time)
    if text.letter_at(view.left + _EDGE, view.top + _EDGE) is not None:
        step = max(1, 3 * letter.height() // 4)
        return _lines_by_point(text, lines, view, step, out_of_time)
    # One of the last lines can be in a larger font than the others. If the text goes on while it is
    # read, there can be no letter anymore where one of them started.
    height = min(text.box(start).height() or letter.height() for start, _ in lines[-5:])
    shown = _lines_by_scroll_bar(field, text, height, viewport, out_of_time).strip("\n")
    return [(shown, view)] if shown.strip() else []
