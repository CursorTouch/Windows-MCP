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
from dataclasses import dataclass
from typing import Protocol, TypeVar

from windows_mcp.desktop.utils import remove_private_use_chars
from windows_mcp.tree.views import SemanticNode
from windows_mcp.uia import (
    Control,
    PatternId,
    Rect,
    TextControl,
    TextPattern,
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


def is_in_name(text: str, name: str) -> bool:
    """Return whether the ``name`` of a control already says ``text``.

    A part of a word doesn't count: the "M" next to README.md in a list of files is not in that
    name. Upper and lower case don't matter, because style sheets can change them.
    """
    text, name = " ".join(text.lower().split()), " ".join(name.split())
    lower_name = name.lower()
    return any(
        lower_name.startswith(text, i)
        and not _in_word(name, i)
        and not _in_word(name, i + len(text))
        for i in range(len(name))
    )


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


@dataclass
class TextPiece:
    """A line of text on a page, or a part of one, and its place in the tree."""

    text: str
    rect: Rect
    in_name: bool  # the listed control around it has the same text in its name
    in_control: bool  # a field or a button says it, not the page around that control
    parent: SemanticNode | None
    index: int


class PageText:
    """The visible text of a page, taken from the elements that the walk passes.

    Chromium has an element for each piece of text. The TextPattern of the page has the same text,
    but to find the visible lines Chromium goes through all lines of the page, and for each of
    them through the text before it. On a long page that blocks the program for many seconds.
    Moving by word also ends at the first emoji of a line.
    """

    def __init__(self, page_pattern: TextPattern) -> None:
        self._page_pattern = page_pattern
        self._pieces: list[TextPiece] = []

    def add(self, element: Control, listed_name: str, parent: SemanticNode | None) -> None:
        """Take in the text of an element without children.

        Args:
            element: A piece of text, or a control that keeps its text to itself, like a button.
            listed_name: The name of the listed control that the text belongs to, or "".
            parent: The tree node that the text goes to.
        """
        try:
            lines = self._visible_lines(element)
        except Exception as e:
            if is_timeout_exception(e):
                raise
            return  # for example because the element is gone
        for text, rect in reversed(lines):  # the walk goes from the end of the page to its start
            # Icon fonts use private characters, and U+FFFC stands for an image or a control
            text = remove_private_use_chars(text).replace("\ufffc", "")
            if text.strip():
                index = len(parent.children) if parent else 0
                in_name = is_in_name(text, listed_name)
                in_control = not isinstance(element, TextControl)
                self._pieces.append(TextPiece(text, rect, in_name, in_control, parent, index))

    def _visible_lines(self, element: Control) -> list[tuple[str, Rect]]:
        pattern = element.GetPattern(PatternId.TextPattern)  # text and fields have their own
        if pattern is not None:
            ranges = pattern.GetVisibleRanges()  # one for each line
        else:
            ranges = [self._page_pattern.RangeFromChild(element)]
        lines = [(line.GetText(-1), line.GetBoundingRectangles()) for line in ranges if line]
        if pattern is not None:
            # A line break at the start of the text, as in highlighted code, has a range that goes
            # on to the end of the next line. That line has its own.
            lines = [(text, rects) for text, rects in lines if not text.startswith("\n")]
        name = element.CachedName
        if isinstance(element, TextControl) and len(lines) == 1 and len(lines[0][0]) == len(name):
            # GetText() goes from left to right, even if the text is Arabic with a number in it
            lines = [(name, lines[0][1])]
        return [(text, _first_line(rects)) for text, rects in lines if rects]

    def lines(self) -> list[TextPiece]:
        """Return the text by line, from the top. Pieces next to each other are one line.

        The text of a field or a button stays apart, so that a click on it lands there. A line
        that only says what the names of listed controls say is left out.
        """
        lines: list[TextPiece] = []
        end = 0
        for piece in reversed(self._pieces):
            line = lines[-1] if lines else None
            # Boxes are rounded outwards, so those of neighbors overlap a little
            touches = -2 <= piece.rect.left - end <= 0
            end = piece.rect.right
            apart = line is None or line.in_control or piece.in_control
            if not apart and _same_line(line.rect, piece.rect) and _adjacent(line.rect, piece.rect):
                line.text += piece.text if touches else f" {piece.text}"
                line.rect = _cover(line.rect, piece.rect)
                line.in_name = line.in_name and piece.in_name
            else:
                lines.append(piece)
        for line in lines:
            line.text = " ".join(line.text.split())
        return [line for line in lines if not line.in_name]
