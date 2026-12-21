"""Regression tests for cycle & depth/step guards on UIA traversal loops (Addresses #716)."""
from unittest.mock import MagicMock, patch

from windows_mcp.desktop.service import Desktop
from windows_mcp.tree.service import Tree
from windows_mcp.uia.controls import Control, TextPatternRangeEndpoint, TextUnit


class _FakeControl:
    def __init__(self, rid=None, hwnd=0, control_type="GroupControl"):
        self._rid = rid
        self.NativeWindowHandle = hwnd
        self.ControlTypeName = control_type
        self._first_child = None
        self._next_sibling = None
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
        return None

    def GetParentControl(self):
        return self._parent


def test_dom_correction_breaks_on_cycle_and_avoids_duplicate_com_call():
    tree = Tree.__new__(Tree)
    a = _FakeControl(rid=(1, 1), control_type="GroupControl")
    b = _FakeControl(rid=(1, 2), control_type="GroupControl")
    a._first_child = b
    b._first_child = a

    a.CachedControlTypeName = "GroupControl"
    a.CachedIsKeyboardFocusable = True
    assert tree._dom_correction(a) is None
    assert a.first_child_calls == 1
    assert b.first_child_calls == 1


def test_get_window_from_element_handle_breaks_on_parent_cycle():
    desktop = Desktop.__new__(Desktop)
    root = _FakeControl(rid=(0, 0), hwnd=999)
    a = _FakeControl(rid=(2, 1), hwnd=101)
    b = _FakeControl(rid=(2, 2), hwnd=102)
    a._parent = b
    b._parent = a

    with patch("windows_mcp.desktop.service.uia.ControlFromHandle", return_value=a), \
         patch("windows_mcp.desktop.service.uia.GetRootControl", return_value=root):
        res = desktop.get_window_from_element_handle(101)
        assert res is b


def test_get_children_breaks_on_sibling_cycle():
    parent = Control.__new__(Control)
    a = _FakeControl(rid=(3, 1))
    b = _FakeControl(rid=(3, 2))
    a._next_sibling = b
    b._next_sibling = a

    with patch("windows_mcp.uia.controls._ViewWalkerState.is_broken", return_value=False), \
         patch.object(Control, "GetFirstChildControl", return_value=a):
        children = parent.GetChildren()
        assert children == [a, b]


def test_iter_word_ranges_breaks_when_move_does_not_advance():
    class _StuckRange:
        def __init__(self, pos=0):
            self.pos = pos

        def Clone(self):
            return _StuckRange(self.pos)

        def ExpandToEnclosingUnit(self, unit, waitTime=0):
            pass

        def CompareEndpoints(self, ep1, other, ep2):
            if ep2 == TextPatternRangeEndpoint.End:
                return -1
            return self.pos - other.pos

        def GetText(self, maxLength):
            return "stuck"

        def Move(self, unit, count, waitTime=0):
            return 1

    tp = MagicMock()
    tp.GetVisibleRanges.return_value = [_StuckRange(0)]
    words = list(Control._iter_word_ranges(tp))
    assert len(words) == 1
    assert words[0][0] == "stuck"
