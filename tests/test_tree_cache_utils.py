from _ctypes import COMError
from unittest.mock import MagicMock

from windows_mcp.tree.cache_utils import CachedControlHelper
from windows_mcp.uia import ButtonControl, ControlType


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


def test_children_take_their_control_type_from_the_cache():
    # CurrentControlType is another call into the target app for every element, for a
    # value the cache request has already fetched.
    class CachedElement:
        CachedControlType = ControlType.ButtonControl

        @property
        def CurrentControlType(self):
            raise AssertionError("read the control type from the app again")

    node = MagicMock()
    elements = node.Element.BuildUpdatedCache.return_value.GetCachedChildren.return_value
    elements.Length = 2
    elements.GetElement.side_effect = lambda index: CachedElement()

    children = CachedControlHelper.get_cached_children(node, _cache_request())

    assert [type(child) for child in children] == [ButtonControl, ButtonControl]
    assert all(child._is_cached for child in children)
    node.GetChildren.assert_not_called()
