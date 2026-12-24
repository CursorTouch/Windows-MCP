"""Merging of per-word text leaves into one leaf per line run.

Electron/Chromium apps often report one UI Automation word range per glyph
(every CJK character becomes its own ``Word`` node), which can make up most of
a Snapshot. Adjacent words on the same text line are merged into a single node
whose box covers the whole run.

Merging is on by default for a Chromium or Electron top-level window and off
for every other app, so a word in Firefox or Notepad stays clickable on its
own. ``WINDOWS_MCP_MERGE_WORD_NODES`` overrides that for every window:
``1``/``true``/``yes``/``on`` merges, and ``0``/``false``/``no``/``off`` does
not. An unset, empty, or unrecognized value keeps the per-window default.

The page of an Electron app is not read word by word at all when merging is on. Its
text is in the elements that the walk passes, and ``PageText`` joins it by line.
"""

from __future__ import annotations

import os
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from itertools import pairwise
from typing import Protocol, TypeVar

from windows_mcp.desktop.utils import remove_private_use_chars
from windows_mcp.tree.views import SemanticNode
from windows_mcp.uia import (
    Control,
    EditControl,
    GroupControl,
    PatternId,
    PropertyId,
    Rect,
    TextControl,
    TextPattern,
    TextPatternRangeEndpoint,
    TextRange,
    TextUnit,
    is_timeout_exception,
)


class _RectLike(Protocol):
    left: int
    top: int
    right: int
    bottom: int


R = TypeVar("R", bound=_RectLike)

_TRUE_VALUES = {"1", "true", "yes", "on"}
_FALSE_VALUES = {"0", "false", "no", "off"}

# Chromium and Electron top-level windows (Chrome, Edge, VS Code, Cursor, Slack,
# Discord). Firefox uses MozillaWindowClass and must not match.
_CHROMIUM_WIDGET_CLASS_PREFIX = "Chrome_WidgetWin"
_CHROMIUM_RENDER_WIDGET_CLASS = "Chrome_RenderWidgetHostHWND"

_START, _END = TextPatternRangeEndpoint.Start, TextPatternRangeEndpoint.End
# Chromium needs about 0.1 seconds to find the visible lines of a text with 100 lines, 1 second for
# 300 and 6 seconds for 800. From this length on, _lines_in_view() looks for them.
_LONG_TEXT = 1000  # characters
_MOST_LINES = 500  # of one text


def is_chromium_window_class(class_name: str | None) -> bool:
    """Return True when ``class_name`` belongs to a Chromium or Electron window.

    Top-level Chromium and Electron windows are ``Chrome_WidgetWin_*``. The
    render host class is ``Chrome_RenderWidgetHostHWND``. A missing or empty
    name is not Chromium.
    """
    if not isinstance(class_name, str) or not class_name:
        return False
    return (
        class_name.startswith(_CHROMIUM_WIDGET_CLASS_PREFIX)
        or class_name == _CHROMIUM_RENDER_WIDGET_CLASS
    )


def is_chromium_window(node: object) -> bool:
    """Return True when a top-level window's ``ClassName`` is Chromium or Electron.

    ``ClassName`` is the live UI Automation property (``CurrentClassName``).
    A missing attribute, ``None``, an empty string, or a COM failure is treated
    as not Chromium, so that window keeps one node per word.
    """
    try:
        class_name = getattr(node, "ClassName")
    except Exception:
        return False
    return is_chromium_window_class(class_name)


def merge_word_nodes_enabled(
    env: "os._Environ[str] | dict[str, str] | None" = None,
    *,
    is_chromium: bool = False,
) -> bool:
    """Return whether adjacent Word leaves on one line should be merged.

    An explicit ``WINDOWS_MCP_MERGE_WORD_NODES`` value applies to every window.
    Truthy values are ``1``, ``true``, ``yes``, and ``on``; falsy values are
    ``0``, ``false``, ``no``, and ``off`` (case-insensitive, surrounding
    whitespace ignored). When the variable is unset, empty, or unrecognized,
    a Chromium/Electron window merges and any other window does not.

    Args:
        env: Mapping to read from. Defaults to ``os.environ``.
        is_chromium: Whether the top-level window is Chromium or Electron.
            Used only when the variable does not set an explicit override.
    """
    source = os.environ if env is None else env
    value = source.get("WINDOWS_MCP_MERGE_WORD_NODES", "").strip().lower()
    if value in _TRUE_VALUES:
        return True
    if value in _FALSE_VALUES:
        return False
    return is_chromium


def _is_wide(char: str) -> bool:
    return unicodedata.east_asian_width(char) in ("W", "F")


def _joiner(left: str, right: str) -> str:
    # CJK text has no spaces between glyphs; Latin words need one.
    if not left or not right or _is_wide(left[-1]) or _is_wide(right[0]):
        return ""
    return " "


def _same_line(a: _RectLike, b: _RectLike) -> bool:
    overlap = min(a.bottom, b.bottom) - max(a.top, b.top)
    height = min(a.bottom - a.top, b.bottom - b.top)
    return height > 0 and overlap * 2 >= height


def _adjacent(a: _RectLike, b: _RectLike) -> bool:
    height = max(a.bottom - a.top, b.bottom - b.top)
    gap = b.left - a.right
    # Next word starts after the previous one and no further than ~one glyph away.
    return b.left >= a.left and gap <= max(2, height)


def _cover(a: R, b: R) -> R:
    """Return the smallest rect that covers both."""
    return type(a)(
        min(a.left, b.left), min(a.top, b.top), max(a.right, b.right), max(a.bottom, b.bottom)
    )


def merge_word_runs(words: list[tuple[str, R]]) -> list[tuple[str, R]]:
    """Merge consecutive ``(text, rect)`` words that sit next to each other on one line.

    The input order (reading order from UI Automation) is kept. A new rect of the
    same type as the inputs, built as ``type(rect)(left, top, right, bottom)``,
    covers each merged run.
    """
    merged: list[tuple[str, R]] = []
    for text, rect in words:
        if merged:
            prev_text, prev_rect = merged[-1]
            if _same_line(prev_rect, rect) and _adjacent(prev_rect, rect):
                box = _cover(prev_rect, rect)
                merged[-1] = (prev_text + _joiner(prev_text, text) + text, box)
                continue
        merged.append((text, rect))
    return merged


def _in_word(text: str, i: int) -> bool:
    """Return whether position ``i`` of ``text`` is inside a word or a number."""
    left, right = text[i - 1 : i], text[i : i + 1]
    return (
        (left.isdigit() and right.isdigit())
        or (left.isalpha() and right.islower())
        or (left.isupper() and right.isupper())
    )


class ControlName:
    """The name of a control, to find out which text on the page it already says.

    Each place in it says one piece of text only: the "1" of an unread badge is not in the name
    "Team 1" if the page has "Team 1" as well.
    """

    def __init__(self, name: str) -> None:
        self._name = " ".join(name.split())
        self._free = self._lower(self._name)

    @staticmethod
    def _lower(text: str) -> str:
        """Style sheets can change the case. "İ" would become two characters in lower case."""
        return text.replace("İ", "i").lower()

    def take(self, text: str) -> bool:
        """Return whether the name says ``text``. If so, its place there is taken.

        A part of a word doesn't count: the "M" next to README.md in a list of files is not in
        that name.
        """
        text = self._lower(" ".join(text.split()))
        i = self._free.find(text)
        while i >= 0 and (_in_word(self._name, i) or _in_word(self._name, i + len(text))):
            i = self._free.find(text, i + 1)
        if i < 0:
            return False
        self._free = self._free[:i] + "\0" * len(text) + self._free[i + len(text) :]
        return True


def is_clickable_part(node: Control, owners: tuple[Control, ...]) -> bool:
    """Return whether ``node`` is a part of the last of ``owners`` with its own click action.

    One example is a "Show more" at the end of a list item. Chromium makes it a group with a
    default action. A group that is hit by a click on the center of the list item doesn't count.
    """
    if not owners or not isinstance(node, GroupControl):
        return False
    if not node.GetCachedPropertyValue(PropertyId.LegacyIAccessibleDefaultActionProperty):
        return False
    box = owners[-1].CachedBoundingRectangle
    return not node.CachedBoundingRectangle.contains(box.xcenter(), box.ycenter())


def _first_line(rects: list[Rect]) -> Rect:
    """Return the box of the line that the first of ``rects`` is on.

    Spaces at the start of a line have a rect of their own, and so has each part of a line with
    text in two directions.
    """
    box = rects[0]
    for rect in rects[1:]:
        if _same_line(box, rect):
            box = _cover(box, rect)
    return box


def _boxes(text: TextRange) -> list[Rect]:
    """Return the boxes of the visible text in a range.

    A line break has a box, too. It is one pixel wide, and it is there even out of view. Boxes are
    rounded outwards, so nobody can read what has a box of two pixels, like a line at the edge of
    the view or a text that is only for screen readers.
    """
    boxes = text.GetBoundingRectangles()
    return [box for box in boxes if box.width() > 1 and box.height() > 2]


def _lines_in_view(text: TextRange, out_of_time: Callable[[], bool]) -> list[tuple[str, Rect]]:
    """Return the visible lines of a long text, each with its box.

    It looks at a few lines at a time: at twice as many as before if they are out of view, and at
    half of them if not, until a single line is left.
    """
    lines: list[tuple[str, Rect]] = []
    count = 1
    while len(lines) < _MOST_LINES and not out_of_time():
        rest = text.Clone()
        moved = rest.MoveEndpointByUnit(_START, TextUnit.Line, count, waitTime=0)
        # Much faster than CompareEndpoints(), which goes through the whole text
        is_last = not moved or not rest.GetText(1)
        part = text.Clone()
        if not is_last:
            part.MoveEndpointByRange(_END, rest, _START, waitTime=0)
        boxes = _boxes(part)
        if not boxes:
            count *= 2
        elif count > 1:
            count //= 2
            continue
        else:
            lines.append((part.GetText(-1), _first_line(boxes)))
        if is_last:
            break
        text = rest
    return lines


@dataclass
class TextPiece:
    """A line of text on a page, or a part of one, and its place in the tree."""

    text: str
    rect: Rect
    owners: tuple[Control, ...]  # the listed controls and clickable parts around it
    control: Control | None  # the field, the button or the clickable part that says it
    parent: SemanticNode | None
    index: int
    in_name: bool = False  # the name of the innermost owner says it, too


class PageText:
    """The visible text of a page, taken from the elements that the walk passes.

    Chromium has an element for each piece of text. The TextPattern of the page has the same text,
    but to find the visible lines Chromium goes through all lines of the page, and for each of
    them through the text before it. On a long page that blocks the program for many seconds.
    Moving by word also ends at the first emoji of a line.

    Args:
        page_pattern: The TextPattern of the page.
        out_of_time: Whether the capture has to stop. Then no more text is taken in.
    """

    def __init__(
        self, page_pattern: TextPattern, out_of_time: Callable[[], bool] = lambda: False
    ) -> None:
        self._page_pattern = page_pattern
        self._out_of_time = out_of_time
        self._pieces: list[TextPiece] = []
        self._too_slow = False

    def add(
        self, element: Control, owners: tuple[Control, ...], parent: SemanticNode | None
    ) -> None:
        """Take in the text of an element without children.

        Args:
            element: A piece of text, or a control that keeps its text to itself, like a button.
            owners: The listed controls and clickable parts around the text, the innermost last.
            parent: The tree node that the text goes to.
        """
        if self._too_slow or self._out_of_time():
            return
        try:
            lines = self._visible_lines(element)
        except Exception as e:
            if is_timeout_exception(e):
                # The controls can still be listed, without more text. If the program hangs, the
                # next call fails as well, and the walk ends.
                self._too_slow = True
                element.Name
            return  # for example because the element is gone
        control: Control | None = element
        if isinstance(element, TextControl):
            apart = [owner for owner in owners if isinstance(owner, (EditControl, GroupControl))]
            control = apart[-1] if apart else None
        for text, rect in reversed(lines):  # the walk goes from the end of the page to its start
            # Icon fonts use private characters, and U+FFFC stands for an image or a control
            text = remove_private_use_chars(text).replace("\ufffc", "")
            if text.strip():
                index = len(parent.children) if parent else 0
                self._pieces.append(TextPiece(text, rect, owners, control, parent, index))

    def _visible_lines(self, element: Control) -> list[tuple[str, Rect]]:
        is_text = isinstance(element, TextControl)
        value = PropertyId.LegacyIAccessibleValueProperty
        whole = element.CachedName if is_text else element.GetCachedPropertyValue(value) or ""
        pattern = element.GetPattern(PatternId.TextPattern)  # text and fields have their own
        if pattern is None:
            ranges = [self._page_pattern.RangeFromChild(element)]
        elif len(whole) >= _LONG_TEXT:
            return _lines_in_view(pattern.DocumentRange, self._out_of_time)
        else:
            ranges = pattern.GetVisibleRanges()  # one for each line
            for line, following in pairwise(ranges):
                # White space where a line ends has a range that goes on to the end of the next line
                if line.CompareEndpoints(_END, following, _START) > 0:
                    line.MoveEndpointByRange(_END, following, _START, waitTime=0)
        lines = [(line.GetText(-1), _boxes(line)) for line in ranges if line]
        if is_text and len(lines) == 1 and len(lines[0][0]) == len(whole):
            # GetText() goes from left to right, even if the text is Arabic with a number in it
            lines = [(whole, lines[0][1])]
        return [(text, _first_line(boxes)) for text, boxes in lines if boxes]

    def _find_text_in_names(self) -> None:
        """Mark the pieces that the name of the listed control around them says as well."""
        names: dict[int, ControlName] = {}
        # From the longest one, because a short text can be a part of a longer one
        for piece in sorted(self._pieces, key=lambda piece: len(piece.text), reverse=True):
            for owner in piece.owners:
                if id(owner) not in names:
                    # A clickable part isn't listed itself, so its text has to be
                    name = "" if isinstance(owner, GroupControl) else owner.CachedName
                    names[id(owner)] = ControlName(name)
                piece.in_name = names[id(owner)].take(piece.text)

    def lines(self) -> list[TextPiece]:
        """Return the text by line, from the top. Pieces next to each other are one line.

        The text of a field, a button or a clickable part stays apart, so that a click on it lands
        there. A line that only says what the names of listed controls say is left out.
        """
        self._find_text_in_names()
        lines: list[TextPiece] = []
        end = 0
        for piece in reversed(self._pieces):
            # A line can go on far outside its box. An average letter is over 3 pixels wide.
            most = max(300, piece.rect.width() // 3)
            if len(piece.text) > most:
                piece.text = f"{piece.text[:most]}..."
            line = lines[-1] if lines else None
            # Boxes are rounded outwards, so those of neighbors overlap a little
            touches = -2 <= piece.rect.left - end <= 0
            end = piece.rect.right
            apart = line is None or line.control is not piece.control
            if not apart and _same_line(line.rect, piece.rect) and _adjacent(line.rect, piece.rect):
                line.text += piece.text if touches else f" {piece.text}"
                line.rect = _cover(line.rect, piece.rect)
                line.in_name = line.in_name and piece.in_name
            else:
                lines.append(piece)
        for line in lines:
            line.text = " ".join(line.text.split())
        return [line for line in lines if not line.in_name]
