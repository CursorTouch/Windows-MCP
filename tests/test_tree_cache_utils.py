from _ctypes import COMError
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from windows_mcp.tree import cache_utils
from windows_mcp.tree.cache_utils import CachedControlHelper, CacheRequestFactory
from windows_mcp.uia import ControlType, ListItemControl, PropertyId


UIA_E_ELEMENTNOTAVAILABLE = -2147220991


def _cache_request():
    request = MagicMock()
    clone = MagicMock()
    request.Clone.return_value = clone
    clone.check_request = object()
    return request


def _stale_element_error():
    return COMError(
        UIA_E_ELEMENTNOTAVAILABLE,
        "An event was unable to invoke any of the subscribers",
        (None, None, None, 0, None),
    )


def test_unavailable_element_skips_regular_children_fallback():
    node = MagicMock()
    node.Element.BuildUpdatedCache.side_effect = _stale_element_error()

    children = CachedControlHelper.get_cached_children(node, _cache_request())

    assert children == []
    node.GetChildren.assert_not_called()


def test_unavailable_element_during_fallback_is_pruned():
    node = MagicMock()
    node.Element.BuildUpdatedCache.side_effect = RuntimeError("cache provider failed")
    node.GetChildren.side_effect = _stale_element_error()

    children = CachedControlHelper.get_cached_children(node, _cache_request())

    assert children == []


def test_unexpected_cache_failure_still_uses_regular_children():
    node = MagicMock()
    expected = [MagicMock(), MagicMock()]
    node.Element.BuildUpdatedCache.side_effect = RuntimeError("cache provider failed")
    node.GetChildren.return_value = expected

    assert CachedControlHelper.get_cached_children(node, _cache_request()) == expected


def test_children_are_listed_without_a_call_for_each_of_them():
    """A long list would take one call per row, and one row that is gone would hide all of them."""

    class Row:
        CachedControlType = ControlType.ListItemControl

        @property
        def CurrentControlType(self):
            raise _stale_element_error()

    rows = [Row(), Row(), Row()]
    node = MagicMock()
    node.Element.BuildUpdatedCache.return_value.GetCachedChildren.return_value = SimpleNamespace(
        Length=len(rows), GetElement=rows.__getitem__
    )

    children = CachedControlHelper.get_cached_children(node, _cache_request())

    assert [child.Element for child in children] == rows
    assert all(isinstance(child, ListItemControl) for child in children)


@pytest.mark.parametrize(
    ("control_type", "is_control", "has_text_pattern", "is_offscreen", "expected"),
    [
        (ControlType.ButtonControl, True, False, False, True),
        (ControlType.EditControl, True, True, True, True),
        (ControlType.GroupControl, False, False, False, False),
        (ControlType.TextControl, True, True, False, True),
        (ControlType.TextControl, False, True, False, True),  # in a link or a list item
        (ControlType.TextControl, True, True, True, False),
        (ControlType.TextControl, True, False, False, False),  # a heading, which holds text
    ],
)
def test_page_request_finds_controls_and_visible_text(
    monkeypatch, control_type, is_control, has_text_pattern, is_offscreen, expected
):
    monkeypatch.setattr(
        cache_utils,
        "CreatePropertyCondition",
        lambda property_id, value: lambda element: element[property_id] == value,
    )
    monkeypatch.setattr(cache_utils, "CreateNotCondition", lambda a: lambda e: not a(e))
    monkeypatch.setattr(cache_utils, "CreateAndCondition", lambda a, b: lambda e: a(e) and b(e))
    monkeypatch.setattr(cache_utils, "CreateOrCondition", lambda a, b: lambda e: a(e) or b(e))
    control_view = MagicMock(TreeFilter=lambda e: e[PropertyId.IsControlElementProperty])
    monkeypatch.setattr(cache_utils, "CacheRequest", lambda: control_view)
    element = {
        PropertyId.ControlTypeProperty: control_type,
        PropertyId.IsControlElementProperty: is_control,
        PropertyId.IsTextPatternAvailableProperty: has_text_pattern,
        PropertyId.IsOffscreenProperty: is_offscreen,
    }

    assert CacheRequestFactory.create_page_traversal_cache().TreeFilter(element) is expected
