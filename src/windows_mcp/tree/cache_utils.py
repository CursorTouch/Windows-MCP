"""
UIA Caching Utilities for Performance Optimization

This module provides utilities for implementing UI Automation caching
to reduce cross-process COM calls during tree traversal.
"""

from _ctypes import COMError

from windows_mcp.uia import (
    CacheRequest,
    ControlType,
    CreateAndCondition,
    CreateNotCondition,
    CreateOrCondition,
    CreatePropertyCondition,
    PropertyId,
    PatternId,
    TreeScope,
    Control,
    UIADeadElementError,
    from_com_error,
    is_timeout_exception,
)
from typing import Any, Callable, Optional
import logging

logger = logging.getLogger(__name__)


def is_uia_dead_element_error(error: BaseException) -> bool:
    """Return True for UIA failures that mean the element no longer exists."""
    if isinstance(error, UIADeadElementError):
        return True
    if isinstance(error, COMError):
        return isinstance(from_com_error(error), UIADeadElementError)
    return False


class CacheRequestFactory:
    """Factory for creating optimized cache requests for different scenarios."""
    
    @staticmethod
    def create_tree_traversal_cache() -> CacheRequest:
        """
        Creates a cache request optimized for tree traversal.
        Caches all commonly accessed properties and patterns.
        
        This cache request is designed to minimize COM calls during
        the tree_traversal() operation in tree/service.py.
        
        Returns:
            CacheRequest configured for tree traversal
        """
        cache_request = CacheRequest()
        
        # Set scope to cache element and its children
        # This allows us to get children with pre-cached properties
        cache_request.TreeScope = TreeScope.TreeScope_Element | TreeScope.TreeScope_Children
        
        # Basic identification properties
        cache_request.AddProperty(PropertyId.NameProperty)
        cache_request.AddProperty(PropertyId.AutomationIdProperty)
        cache_request.AddProperty(PropertyId.LocalizedControlTypeProperty)
        cache_request.AddProperty(PropertyId.AcceleratorKeyProperty)
        cache_request.AddProperty(PropertyId.ClassNameProperty)
        cache_request.AddProperty(PropertyId.ControlTypeProperty)
        # RuntimeId is the only exact element identity UIA offers — it is what makes
        # deduplication sound rather than heuristic. FrameworkId ('Chrome'/'XAML'/
        # 'Win32'/'WPF') gives per-element provider info; IsContentElement is the
        # content-view counterpart of the already-cached IsControlElement, and
        # ClickablePoint is absent on elements that cannot actually be clicked.
        # These are batched into the existing BuildUpdatedCache round-trip, so they
        # are effectively free — measured cost is below run-to-run noise.
        cache_request.AddProperty(PropertyId.RuntimeIdProperty)
        cache_request.AddProperty(PropertyId.IsContentElementProperty)
        cache_request.AddProperty(PropertyId.FrameworkIdProperty)
        cache_request.AddProperty(PropertyId.ClickablePointProperty)
        
        # State properties for visibility and interaction checks
        cache_request.AddProperty(PropertyId.IsEnabledProperty)
        cache_request.AddProperty(PropertyId.IsOffscreenProperty)
        cache_request.AddProperty(PropertyId.IsControlElementProperty)
        cache_request.AddProperty(PropertyId.HasKeyboardFocusProperty)
        cache_request.AddProperty(PropertyId.IsKeyboardFocusableProperty)
        cache_request.AddProperty(PropertyId.IsPasswordProperty)
        
        # Layout properties
        cache_request.AddProperty(PropertyId.BoundingRectangleProperty)
        cache_request.AddProperty(PropertyId.HelpTextProperty)
        
        # Patterns
        cache_request.AddPattern(PatternId.LegacyIAccessiblePattern)
        cache_request.AddPattern(PatternId.ScrollPattern)
        cache_request.AddPattern(PatternId.WindowPattern)
        
        # LegacyIAccessible properties
        cache_request.AddProperty(PropertyId.LegacyIAccessibleRoleProperty)
        cache_request.AddProperty(PropertyId.LegacyIAccessibleValueProperty)
        cache_request.AddProperty(PropertyId.LegacyIAccessibleDefaultActionProperty)
        cache_request.AddProperty(PropertyId.LegacyIAccessibleStateProperty)

        # Scroll properties
        cache_request.AddProperty(PropertyId.ScrollHorizontallyScrollableProperty)
        cache_request.AddProperty(PropertyId.ScrollVerticallyScrollableProperty)
        cache_request.AddProperty(PropertyId.ScrollHorizontalScrollPercentProperty)
        cache_request.AddProperty(PropertyId.ScrollVerticalScrollPercentProperty)

        # ExpandCollapse properties
        cache_request.AddProperty(PropertyId.ExpandCollapseExpandCollapseStateProperty)

        # Selection properties
        cache_request.AddProperty(PropertyId.SelectionCanSelectMultipleProperty)
        cache_request.AddProperty(PropertyId.SelectionIsSelectionRequiredProperty)
        cache_request.AddProperty(PropertyId.SelectionSelectionProperty)

        # SelectionItem properties
        cache_request.AddProperty(PropertyId.SelectionItemIsSelectedProperty)
        cache_request.AddProperty(PropertyId.SelectionItemSelectionContainerProperty)

        # Window properties
        cache_request.AddProperty(PropertyId.WindowIsModalProperty)

        # Toggle properties (ButtonControl, CheckBoxControl)
        cache_request.AddProperty(PropertyId.ToggleToggleStateProperty)

        # RangeValue properties (SliderControl)
        cache_request.AddProperty(PropertyId.RangeValueValueProperty)
        cache_request.AddProperty(PropertyId.RangeValueMinimumProperty)
        cache_request.AddProperty(PropertyId.RangeValueMaximumProperty)
        
        return cache_request

    @staticmethod
    def create_page_traversal_cache() -> CacheRequest:
        """
        Creates the cache request for walking a Chromium page together with its text.

        In Chromium each piece of text is an element of its own. The ones in a link, a heading
        or a list item are not in the control view, so the request asks for them too, if they
        are visible. It leaves out the text controls around them, such as headings: the walk has
        no use for these, and each would cost a call for its children.

        Returns:
            CacheRequest configured for the elements of a page
        """
        cache_request = CacheRequestFactory.create_tree_traversal_cache()
        text = CreatePropertyCondition(PropertyId.ControlTypeProperty, ControlType.TextControl)
        piece = CreatePropertyCondition(PropertyId.IsTextPatternAvailableProperty, True)
        visible = CreatePropertyCondition(PropertyId.IsOffscreenProperty, False)
        cache_request.TreeFilter = CreateOrCondition(
            CreateAndCondition(cache_request.TreeFilter, CreateNotCondition(text)),
            CreateAndCondition(text, CreateAndCondition(piece, visible)),
        )
        return cache_request


def leave_out_offscreen(cache_request: CacheRequest, out_of_time: Callable[[], bool]) -> None:
    """
    Make get_cached_children() leave out the off-screen elements that the tree walk ignores.

    A long page has thousands of them, and the walk made one call for the children of each.
    UI Automation puts the children of an element that is left out in its place, so one that
    is on screen is still found.

    The walk does use a few off-screen elements, and they stay: text fields and list items
    (see `is_visible` in tree_traversal()) and the root of a page.

    Args:
        cache_request: The request for children. It stays as it is if UI Automation doesn't
            accept the filter.
        out_of_time: Asked after a timeout. If it returns True, get_cached_children() doesn't try
            again without the filter.
    """
    try:
        every_child = cache_request.TreeFilter
        used = CreatePropertyCondition(PropertyId.IsOffscreenProperty, False)
        for property_id, value in (
            (PropertyId.ControlTypeProperty, ControlType.EditControl),
            (PropertyId.ControlTypeProperty, ControlType.ListItemControl),
            (PropertyId.AutomationIdProperty, "RootWebArea"),
        ):
            used = CreateOrCondition(used, CreatePropertyCondition(property_id, value))
        cache_request.TreeFilter = CreateAndCondition(every_child, used)
    except Exception as e:
        logger.debug(f"Could not leave out off-screen elements: {e}")
        return
    cache_request.every_child = every_child
    cache_request.out_of_time = out_of_time
    cache_request.leaves_out_offscreen = True


class CachedControlHelper:
    """Helper class for working with cached controls."""
    
    @staticmethod
    def build_cached_control(node: Control, cache_request: Optional[CacheRequest] = None) -> Control:
        """
        Build a cached version of a control.
        
        Args:
            node: The control to cache
            cache_request: Optional custom cache request. If None, uses tree traversal cache.
        
        Returns:
            A control with cached properties, or the original control if caching fails
        """
        if cache_request is None:
            cache_request = CacheRequestFactory.create_tree_traversal_cache()
        
        try:
            cached_node = node.BuildUpdatedCache(cache_request)
            cached_node._is_cached = True
            return cached_node
        except Exception as e:
            logger.debug(f"Failed to build cached control: {e}")
            return node
    
    @staticmethod
    def get_cached_children(node: Control, cache_request: Optional[CacheRequest] = None) -> list[Control]:
        """
        Get children with pre-cached properties.
        
        This is the most significant optimization - it retrieves all children
        with their properties already cached, eliminating the need for individual
        property access calls on each child.
        
        Args:
            node: The parent control
            cache_request: Optional custom cache request. If None, uses tree traversal cache.
        
        If the request leaves out off-screen elements and fails, all children are read instead.
        After a timeout, that is one more call, and only if there is time left for it.
        
        Returns:
            List of children with cached properties
        """
        if cache_request is None:
            cache_request = CacheRequestFactory.create_tree_traversal_cache()
            
        # Optimization: To avoid redundant COM property fetches for the parent node,
        # we only need the Children scope. If TreeScope_Element is omitted,
        # UI Automation only fetches the children and their properties.
        # We clone the request to avoid modifying shared cache request objects.
        req_clone = cache_request.Clone()
        req_clone.TreeScope = TreeScope.TreeScope_Children
        
        try:
            # Bypass `Control.CreateControlFromElement` when building the cache.
            # When TreeScope_Element is omitted, BuildUpdatedCache returns a dummy element
            # which does not have valid properties (like CurrentControlType), 
            # so our python wrapper would crash. We just use the raw IUIAutomationElement.
            updated_element = node.Element.BuildUpdatedCache(req_clone.check_request)
            element_array = updated_element.GetCachedChildren()
            
            children = []
            if element_array:
                length = element_array.Length
                for i in range(length):
                    child_elem = element_array.GetElement(i)
                    # Without the cache this would be one call into the application per child.
                    child_control = Control.CreateControlFromElement(child_elem, useCache=True)
                    if child_control:
                        child_control._is_cached = True
                        children.append(child_control)
            
            logger.debug(f"Retrieved {len(children)} cached children (newly built)")
            return children
            
        except Exception as e:
            if getattr(cache_request, "leaves_out_offscreen", False) is True and not (
                is_timeout_exception(e) and cache_request.out_of_time()
            ):
                # Such a call goes through all off-screen elements below the node. There can be too
                # many for one call, or it can meet one that has just gone. Neither says anything
                # about the node itself.
                logger.debug(f"Failed to leave out off-screen elements, reading all children: {e}")
                if is_uia_dead_element_error(e):
                    every_child_request = cache_request.Clone()
                    every_child_request.TreeFilter = cache_request.every_child
                    return CachedControlHelper.get_cached_children(node, every_child_request)
                # Don't try it again in this window.
                cache_request.TreeFilter = cache_request.every_child
                cache_request.leaves_out_offscreen = False
                return CachedControlHelper.get_cached_children(node, cache_request)

            if is_uia_dead_element_error(e):
                logger.debug("UIA element is no longer available; pruning stale subtree")
                return []
            if is_timeout_exception(e):
                # The provider did not answer; the uncached fallback would wait out the
                # same timeout again (once per child call). Let the window fail now.
                raise

            logger.debug(f"Failed to get cached children, falling back to regular access: {e}")
            try:
                return node.GetChildren()
            except Exception as fallback_error:
                if is_uia_dead_element_error(fallback_error):
                    logger.debug("UIA element died during fallback; pruning stale subtree")
                    return []
                raise
