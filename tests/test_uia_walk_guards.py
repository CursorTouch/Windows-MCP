"""Regression tests for cycle & depth/step guards on UIA traversal loops (Addresses #716)."""

import logging
from unittest.mock import MagicMock, patch

from windows_mcp.desktop.service import Desktop
from windows_mcp.tree.service import Tree
from windows_mcp.uia.controls import (
    _MAX_SIBLING_WALK,
    _WORD_PROGRESS_CHECK_INTERVAL,
    Control,
    TextPatternRangeEndpoint,
)


class _FakeControl:
    def __init__(
        self,
        rid=None,
        hwnd=0,
        control_type="GroupControl",
        localized_control_type="group",
    ):
        self._rid = rid
        self.NativeWindowHandle = hwnd
        self.ControlTypeName = control_type
        self.CachedLocalizedControlType = localized_control_type
        self._first_child = None
        self._next_sibling = None
        self._prev_sibling = None
        self._parent = None
        self.first_child_calls = 0

    def GetRuntimeId(self):
        return self._rid

    def GetFirstChildControl(self):
        self.first_child_calls += 1
        return self._first_child

    def GetNextSiblingControl(self):
        return self._next_sibling

    def GetPreviousSiblingControl(self):
        return self._prev_sibling

    def GetParentControl(self):
        return self._parent


def test_dom_correction_breaks_on_cycle_and_avoids_duplicate_com_call(caplog):
    tree = Tree.__new__(Tree)
    a = _FakeControl(rid=(1, 1), control_type="GroupControl")
    b = _FakeControl(rid=(1, 2), control_type="GroupControl")
    a._first_child = b
    b._first_child = a

    a.CachedControlTypeName = "GroupControl"
    a.CachedIsKeyboardFocusable = True
    dom_nodes = [object()]

    with caplog.at_level(logging.WARNING):
        assert tree._dom_correction(a, dom_nodes, "TestWindow") is None

    assert dom_nodes == []
    assert a.first_child_calls == 1
    assert b.first_child_calls == 1
    assert "Cycle detected in _dom_correction" in caplog.text


def test_get_window_from_element_handle_returns_starting_control_on_parent_cycle(caplog):
    desktop = Desktop.__new__(Desktop)
    root = _FakeControl(rid=(0, 0), hwnd=999)
    a = _FakeControl(rid=(2, 1), hwnd=101)
    b = _FakeControl(rid=(2, 2), hwnd=102)
    a._parent = b
    b._parent = a

    with (
        caplog.at_level(logging.WARNING),
        patch("windows_mcp.desktop.service.uia.ControlFromHandle", return_value=a),
        patch("windows_mcp.desktop.service.uia.GetRootControl", return_value=root),
    ):
        res = desktop.get_window_from_element_handle(101)

    assert res is a
    assert "Cycle detected in get_window_from_element_handle" in caplog.text


def test_get_children_preserves_siblings_with_shared_runtime_id(caplog):
    parent = Control.__new__(Control)
    siblings = [_FakeControl(rid=(rid,)) for rid in (1, 2, 2, 3, 4)]
    for current, nxt in zip(siblings, siblings[1:]):
        current._next_sibling = nxt

    with (
        caplog.at_level(logging.WARNING),
        patch("windows_mcp.uia.controls._ViewWalkerState.is_broken", return_value=False),
        patch.object(Control, "GetFirstChildControl", return_value=siblings[0]),
    ):
        children = parent.GetChildren()

    assert children == siblings
    assert caplog.text == ""


def test_get_children_stops_at_step_cap_on_sibling_cycle_and_logs_warning(caplog):
    parent = Control.__new__(Control)
    a = _FakeControl(rid=(3, 1))
    b = _FakeControl(rid=(3, 2))
    a._next_sibling = b
    b._next_sibling = a

    with (
        caplog.at_level(logging.WARNING),
        patch("windows_mcp.uia.controls._ViewWalkerState.is_broken", return_value=False),
        patch.object(Control, "GetFirstChildControl", return_value=a),
    ):
        children = parent.GetChildren()

    assert len(children) == _MAX_SIBLING_WALK
    assert "Sibling walk cap" in caplog.text


def test_get_sibling_control_preserves_shared_runtime_id_and_caps_cycle(caplog):
    siblings = [_FakeControl(rid=(rid,)) for rid in (1, 2, 2, 3, 4)]
    for current, nxt in zip(siblings, siblings[1:]):
        current._next_sibling = nxt
        nxt._prev_sibling = current

    # Shared RuntimeId (2,) must not stop GetSiblingControl from reaching later siblings.
    found = Control.GetSiblingControl(siblings[0], lambda c: c is siblings[-1], forward=True)
    assert found is siblings[-1]

    # Cyclic sibling chain hits the step cap and logs warnings instead of spinning forever.
    a = _FakeControl(rid=(4, 1))
    b = _FakeControl(rid=(4, 2))
    a._next_sibling = b
    b._next_sibling = a
    a._prev_sibling = b
    b._prev_sibling = a

    with caplog.at_level(logging.WARNING):
        res = Control.GetSiblingControl(a, lambda _: False, forward=False)

    assert res is None
    assert "GetSiblingControl (previous)" in caplog.text
    assert "GetSiblingControl (next)" in caplog.text


def test_iter_word_ranges_breaks_when_move_does_not_advance(caplog):
    counters = {"clone": 0, "start_compare": 0}

    class _StuckRange:
        def __init__(self, pos=0):
            self.pos = pos

        def Clone(self):
            counters["clone"] += 1
            return _StuckRange(self.pos)

        def ExpandToEnclosingUnit(self, unit, waitTime=0):
            pass

        def CompareEndpoints(self, ep1, other, ep2):
            if ep2 == TextPatternRangeEndpoint.End:
                return -1
            counters["start_compare"] += 1
            return self.pos - other.pos

        def GetText(self, maxLength):
            return "stuck"

        def Move(self, unit, count, waitTime=0):
            return 1

    ctrl = Control.__new__(Control)
    tp = MagicMock()
    tp.GetVisibleRanges.return_value = [_StuckRange(0)]

    with caplog.at_level(logging.WARNING):
        words = list(ctrl._iter_word_ranges(tp))

    assert len(words) == 2 * _WORD_PROGRESS_CHECK_INTERVAL
    assert words[0][0] == "stuck"
    assert counters["clone"] == 2  # 1 initial Clone() + 1 periodic checkpoint Clone()
    assert counters["start_compare"] == 1
    assert "TextRange.Move stopped advancing" in caplog.text


def test_iter_word_ranges_checks_progress_only_periodically():
    class _AdvancingRange:
        def __init__(self, total_words: int, pos: int = 0, counters: dict | None = None):
            self.total_words = total_words
            self.pos = pos
            self.counters = counters if counters is not None else {"clone": 0, "start_compare": 0}

        def Clone(self):
            self.counters["clone"] += 1
            return _AdvancingRange(self.total_words, self.pos, self.counters)

        def ExpandToEnclosingUnit(self, unit, waitTime=0):
            pass

        def CompareEndpoints(self, ep1, other, ep2):
            if ep2 == TextPatternRangeEndpoint.End:
                return -1 if self.pos < self.total_words else 0
            self.counters["start_compare"] += 1
            return self.pos - other.pos

        def GetText(self, maxLength):
            return f"w{self.pos}"

        def Move(self, unit, count, waitTime=0):
            if self.pos >= self.total_words:
                return 0
            self.pos += count
            return count

    ctrl = Control.__new__(Control)

    # Short text (< interval): zero extra Clone / Start-CompareEndpoints calls beyond initial Clone.
    short_range = _AdvancingRange(total_words=20)
    tp_short = MagicMock()
    tp_short.GetVisibleRanges.return_value = [short_range]
    short_words = [w for w, _ in ctrl._iter_word_ranges(tp_short)]
    assert len(short_words) == 20
    assert short_range.counters["clone"] == 1
    assert short_range.counters["start_compare"] == 0

    # Long text (> 2 * interval): only periodic checkpoints instead of per-word calls.
    long_range = _AdvancingRange(total_words=250)
    tp_long = MagicMock()
    tp_long.GetVisibleRanges.return_value = [long_range]
    long_words = [w for w, _ in ctrl._iter_word_ranges(tp_long)]
    assert len(long_words) == 250
    assert long_range.counters["clone"] == 3  # 1 initial + checkpoints at steps 100 and 200
    assert long_range.counters["start_compare"] == 1  # compared at step 200
