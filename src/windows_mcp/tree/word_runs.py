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
"""

from __future__ import annotations

import os
import unicodedata
from typing import Protocol, TypeVar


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
                box = type(prev_rect)(
                    min(prev_rect.left, rect.left),
                    min(prev_rect.top, rect.top),
                    max(prev_rect.right, rect.right),
                    max(prev_rect.bottom, rect.bottom),
                )
                merged[-1] = (prev_text + _joiner(prev_text, text) + text, box)
                continue
        merged.append((text, rect))
    return merged
