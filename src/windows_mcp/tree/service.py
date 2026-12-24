from __future__ import annotations
from windows_mcp.uia import Control, ComboBoxControl, DocumentControl, CheckBoxControl, EditControl, ButtonControl, SliderControl, ScrollPattern, WindowControl, ImageControl, Rect, ExpandCollapseState, ToggleState, PatternId, PropertyId, AccessibleRoleNames, TreeScope, ControlFromHandle, UIADeadElementError, from_com_error, is_timeout_exception, TextPatternRangeEndpoint
from windows_mcp.tree.config import INTERACTIVE_CONTROL_TYPE_NAMES, DOCUMENT_CONTROL_TYPE_NAMES, INFORMATIVE_CONTROL_TYPE_NAMES, DEFAULT_ACTIONS, INTERACTIVE_ROLES, THREAD_MAX_RETRIES, STRUCTURAL_CONTROL_TYPE_NAMES
from windows_mcp.tree.views import TreeElementNode, ScrollElementNode, TextElementNode, Center, BoundingBox, TreeState, SemanticNode, _prune_structural, _reverse_children_order
from windows_mcp.tree.cache_utils import (
    CacheRequestFactory,
    CachedControlHelper,
    is_uia_dead_element_error,
    leave_out_offscreen,
)
from windows_mcp.tree.budget import TreeElementBudget, resolve_max_tree_elements
from windows_mcp.tree.host_process import is_host_window
from windows_mcp.tree.qt_text import text_in_view
from windows_mcp.tree.utils import random_point_within_bounding_box
from windows_mcp.tree.word_runs import PageText, is_chromium_window, is_clickable_part, merge_word_nodes_enabled, merge_word_runs
from windows_mcp.tree import ia2 as ia2_traversal
from typing import TYPE_CHECKING,Optional,Any
from time import sleep,perf_counter
from _ctypes import COMError
from psutil import Process
import logging
import weakref
import win32process
import win32gui
import os

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

_COMTYPES_ORD_TYPEERROR_FRAGMENT = "ord() expected a character"
_COMTYPES_AUTOMATION_PATH_FRAGMENT = "comtypes/automation.py"


def _snapshot_profile_enabled() -> bool:
    value = os.getenv("WINDOWS_MCP_PROFILE_SNAPSHOT", "")
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _excluded_process_names(env: "os._Environ[str] | dict[str, str] | None" = None) -> set[str]:
    """Read the UI Automation traversal exclusion list from the environment.

    Args:
        env: Mapping to read from. Defaults to ``os.environ``.

    Returns:
        Case-folded process basenames listed in
        ``WINDOWS_MCP_EXCLUDE_PROCESSES``, or an empty set when the variable is
        unset or holds no non-blank entry.
    """
    source = os.environ if env is None else env
    raw = source.get("WINDOWS_MCP_EXCLUDE_PROCESSES", "")
    return {part.strip().casefold() for part in raw.split(",") if part.strip()}


def _window_process_name(handle: int) -> Optional[str]:
    """Return the executable basename that owns `handle`.

    Resolves HWND -> PID -> process name using Win32 and psutil only, never UI
    Automation: an excluded window's accessibility provider must not be entered
    just to decide whether to skip it.

    Returns:
        The process name, or None when no owning process can be resolved. A None
        result is treated as "not excluded" so traversal falls back to its
        previous behaviour.
    """
    try:
        _, pid = win32process.GetWindowThreadProcessId(handle)
        if not pid:
            return None
        return Process(pid).name()
    except Exception:
        return None


def _is_comtypes_variant_ord_typeerror(error: TypeError) -> bool:
    message = str(error)
    if _COMTYPES_ORD_TYPEERROR_FRAGMENT not in message:
        return False

    traceback_ref = error.__traceback__
    while traceback_ref is not None:
        filename = traceback_ref.tb_frame.f_code.co_filename.replace("\\", "/").lower()
        if filename.endswith(_COMTYPES_AUTOMATION_PATH_FRAGMENT):
            return True
        traceback_ref = traceback_ref.tb_next

    return False


def _runtime_identity(node: Any) -> Optional[tuple[int, ...]]:
    """Return a hashable UIA RuntimeId for `node`, or None when none can be read.

    RuntimeId is already part of the tree-traversal cache request, so this reads a
    value cached in-process instead of issuing another cross-process UIA round-trip.
    """
    try:
        parts = tuple(int(part) for part in node.GetCachedPropertyValue(PropertyId.RuntimeIdProperty))
    except (TypeError, ValueError, COMError):
        return None
    return parts or None

if TYPE_CHECKING:
    from windows_mcp.desktop.service import Desktop

class Tree:
    def __init__(self,desktop:'Desktop'):
        self.desktop=weakref.proxy(desktop)
        self.screen_size=desktop.get_screen_size()
        self.dom:Optional[Control]=None
        self.dom_bounding_box:BoundingBox=None
        # The whole page. In a frame, dom_bounding_box is the part of the frame that it shows.
        self.page_box:BoundingBox=None
        self.dom_is_ia2:bool=False
        self._dom_node:Optional[ScrollElementNode]=None
        self._has_uia_dom:bool=False
        self.screen_box=desktop.get_screen_box()
        self.tree_state=None
        self.element_budget=TreeElementBudget(resolve_max_tree_elements())

    @staticmethod
    def _build_dom_node(
        dom_control: Control, dom_bounding_box: BoundingBox
    ) -> Optional[ScrollElementNode]:
        try:
            scroll_pattern: ScrollPattern = dom_control.GetCachedPattern(
                PatternId.ScrollPattern, True
            )
            metadata = {
                'has_focused': dom_control.CachedHasKeyboardFocus,
                'horizontal_scrollable': (
                    scroll_pattern.HorizontallyScrollable if scroll_pattern else False
                ),
                'horizontal_scroll_percent': (
                    round(scroll_pattern.HorizontalScrollPercent, 2)
                    if scroll_pattern and scroll_pattern.HorizontallyScrollable
                    else 0
                ),
                'vertical_scrollable': (
                    scroll_pattern.VerticallyScrollable if scroll_pattern else False
                ),
                'vertical_scroll_percent': (
                    round(scroll_pattern.VerticalScrollPercent, 2)
                    if scroll_pattern and scroll_pattern.VerticallyScrollable
                    else 0
                ),
            }
            return ScrollElementNode(
                name='DOM',
                control_type='DocumentControl',
                bounding_box=dom_bounding_box,
                center=dom_bounding_box.get_center(),
                window_name='DOM',
                metadata=metadata,
            )
        except Exception as e:
            logger.debug(f"Failed to get DOM scroll pattern: {e}")
            return None

    def get_state(self,active_window_handle:int|None,other_windows_handles:list[int],use_dom:bool=False,max_tree_elements:int|None=None,deadline:float|None=None)->TreeState:
        # Reset DOM state to prevent leaks and stale data
        self.dom = None
        self.dom_bounding_box = None
        self.dom_is_ia2 = False
        self._dom_node = None
        self._has_uia_dom = False
        # Clip to the virtual screen as it is now: it can change while the server runs
        # (a monitor plugged in or rearranged, an RDP reconnect at another size).
        self.screen_box = self.desktop.get_screen_box()
        # Fresh budget per capture — huge lists/grids (e.g. thousands of rows) must not
        # stall UI Automation or blow up the serialized response.
        self.element_budget = TreeElementBudget(
            resolve_max_tree_elements(requested=max_tree_elements), deadline
        )
        start_time = perf_counter()
        profile_enabled = _snapshot_profile_enabled()

        active_window_flag=False
        if active_window_handle:
            active_window_flag=True
            windows_handles=[active_window_handle]+other_windows_handles
        else:
            windows_handles=other_windows_handles

        try:
            interactive_nodes,scrollable_nodes,dom_informative_nodes,failed_handles,window_sem_nodes=self.get_window_wise_nodes(windows_handles=windows_handles,active_window_flag=active_window_flag,use_dom=use_dom)
            root_node=TreeElementNode(
                name="Desktop",
                control_type="PaneControl",
                bounding_box=self.screen_box,
                center=self.screen_box.get_center(),
                window_name="Desktop",
                metadata={}
            )
            if self.dom is not None:
                dom_node = self._build_dom_node(self.dom, self.dom_bounding_box)
            elif self._dom_node is not None:
                dom_node = self._dom_node
            elif self.dom_is_ia2 and self.dom_bounding_box is not None:
                # Firefox / IA2 path — no UIA scroll pattern, so emit a stub ScrollElementNode.
                # Downstream consumers (Scrape) only need a truthy dom_node and the bounding
                # box. The scroll state is unknown, so vertical_scrollable is None: False
                # would tell Scrape that the page fits on screen.
                dom_node=ScrollElementNode(**{
                    'name':'DOM',
                    'control_type':'DocumentControl',
                    'bounding_box':self.dom_bounding_box,
                    'center':self.dom_bounding_box.get_center(),
                    'window_name':'DOM',
                    'metadata':{
                        'has_focused': False,
                        'horizontal_scrollable': False,
                        'horizontal_scroll_percent': 0,
                        'vertical_scrollable': None,
                        'vertical_scroll_percent': 0,
                    }
                })
            else:
                dom_node=None
        finally:
            # Drop transient DOM capture state so an idle server does not keep a live
            # UIA COM element reference pinned on a browser window (#660).
            self.dom = None
            self._dom_node = None
            self._has_uia_dom = False
            self.dom_bounding_box = None
            self.dom_is_ia2 = False
        # Build semantic tree: desktop → windows → structural/interactive/scrollable
        desktop_root = SemanticNode(control_type='Desktop', element_type='desktop', name='Desktop', window_name='Desktop')
        for win_node in window_sem_nodes:
            desktop_root.add_child(win_node)
        _prune_structural(desktop_root)

        # Detect if tree capture failed for any windows
        status = len(failed_handles) == 0
        if not status:
            logger.warning(f"[Tree] {len(failed_handles)} window(s) failed to capture — UI services may be loading")
        end_time = perf_counter()
        if self.element_budget.truncated:
            logger.warning(
                "[Tree] Capture truncated at %d elements (limit=%d) — some UI elements were "
                "not visited. Set WINDOWS_MCP_MAX_TREE_ELEMENTS to raise the limit.",
                self.element_budget.count,
                self.element_budget.limit,
            )
        if profile_enabled:
            logger.info(
                "Snapshot tree profile: windows=%d active_window=%s interactive_nodes=%d scrollable_nodes=%d dom_nodes=%d failed_windows=%d total_ms=%.1f use_dom=%s truncated=%s",
                len(windows_handles),
                active_window_handle is not None,
                len(interactive_nodes),
                len(scrollable_nodes),
                len(dom_informative_nodes),
                len(failed_handles),
                (end_time - start_time) * 1000,
                use_dom,
                self.element_budget.truncated,
            )
        logger.info(f"[Tree] Tree State capture took {end_time - start_time:.2f} seconds")
        return TreeState(
            status=status,
            root_node=root_node,
            dom_node=dom_node,
            interactive_nodes=interactive_nodes,
            scrollable_nodes=scrollable_nodes,
            dom_informative_nodes=dom_informative_nodes,
            capture_sec=end_time - start_time,
            semantic_tree_root=desktop_root,
            truncated=self.element_budget.truncated,
            element_limit=self.element_budget.limit,
            timed_out=self.element_budget.timed_out,
            timed_out_window=self.element_budget.timed_out_window,
            failed_handles=list(dict.fromkeys(failed_handles)),
        )

    def get_window_wise_nodes(self,windows_handles:list[int],active_window_flag:bool,use_dom:bool=False) -> tuple[list[TreeElementNode],list[ScrollElementNode],list[TextElementNode],list[int],list[SemanticNode]]:
        """Process windows sequentially to avoid COM apartment threading deadlock.

        UI Automation requires STA (Single-Threaded Apartment). Using ThreadPoolExecutor
        with worker threads that each call CoInitialize() creates multiple STA threads,
        causing cross-apartment marshaling deadlocks when the main thread also does
        COM operations (ControlFromHandle, is_window_browser). Sequential processing
        keeps all UIA COM calls in the main thread's STA.

        Windows whose owning process is listed in ``WINDOWS_MCP_EXCLUDE_PROCESSES``
        are skipped before any UIA call, so their accessibility providers are never
        entered. Skipped windows are neither traversed nor reported as failures.
        The windows of the program that launched this server are skipped the same
        way where that applies: by default on the stdio transport, and on any
        transport as ``WINDOWS_MCP_EXCLUDE_HOST_PROCESS`` says.

        A window that closes after the window list was taken (a dialog, menu or
        notification going away) fails every UIA call. When a window's capture fails
        and ``IsWindow`` reports that it is gone, it is neither retried nor reported
        as a failure.

        A window that still exists and fails with an error other than a timeout is
        retried up to ``THREAD_MAX_RETRIES`` times. The wait before a retry starts at
        0.5 seconds and doubles each time.

        A capture with a deadline ends when the time is up, and a window is not retried
        when the wait would last longer than that. Each window is looked up right before
        its walk, so one that hangs can't use up the time of the windows in front of it.
        """
        interactive_nodes, scrollable_nodes, dom_informative_nodes = [], [], []
        failed_handles = []
        window_sem_nodes: list[SemanticNode] = []

        excluded_processes = _excluded_process_names()
        retry_counts = {handle: 0 for handle in windows_handles}
        for handle in windows_handles:
            if is_host_window(handle):
                logger.debug("[Tree] Skipping UIA traversal for host window %s", handle)
                continue
            if excluded_processes:
                # Resolve the owning process before any UIA call: entering an
                # excluded provider is the very thing this skip exists to avoid.
                process_name = _window_process_name(handle)
                if process_name and process_name.casefold() in excluded_processes:
                    logger.debug(
                        "[Tree] Skipping UIA traversal for excluded process %s",
                        process_name,
                    )
                    continue
            if self.element_budget.out_of_time():
                logger.debug("[Tree] Out of time — skipping remaining windows")
                break
            is_browser = False
            try:
                temp_node = ControlFromHandle(handle)
                if active_window_flag and temp_node.ClassName == "Progman":
                    continue
                is_browser = self.desktop.is_window_browser(temp_node)
            except Exception as e:
                if is_timeout_exception(e):
                    logger.warning(
                        f"Window handle {handle} is not responding to UI Automation; "
                        f"skipping it for this capture. Error: {e}"
                    )
                    failed_handles.append(handle)
                    continue
                if not win32gui.IsWindow(handle):
                    # Closed since the window list was taken: nothing to walk, and not a failure.
                    logger.debug(f"Window handle {handle} has closed; skipping it for this capture")
                    continue
            if self.element_budget.exhausted:
                # The other windows are still looked up, to report those that don't answer.
                logger.debug(
                    "[Tree] Element budget exhausted (%d/%d) — skipping window %s",
                    self.element_budget.count,
                    self.element_budget.limit,
                    handle,
                )
                continue
            for attempt in range(THREAD_MAX_RETRIES + 1):
                try:
                    result = self.get_nodes(handle, is_browser, use_dom=use_dom)
                    if result:
                        element_nodes, scroll_nodes, info_nodes, win_sem_node = result
                        interactive_nodes.extend(element_nodes)
                        scrollable_nodes.extend(scroll_nodes)
                        dom_informative_nodes.extend(info_nodes)
                        if win_sem_node is not None:
                            window_sem_nodes.append(win_sem_node)
                    break
                except Exception as e:
                    if is_timeout_exception(e):
                        # The window's UI thread is not answering. Retrying, or even reading
                        # its Name for the log line, would pay the full timeout again.
                        logger.warning(
                            f"Window handle {handle} is not responding to UI Automation; "
                            f"skipping it for this capture. Error: {e}"
                        )
                        failed_handles.append(handle)
                        break
                    if not win32gui.IsWindow(handle):
                        # The window closed before or during its walk. No retry can reach it,
                        # and a window that is gone is not a failed capture.
                        logger.debug(
                            f"Window handle {handle} has closed; skipping it for this capture"
                        )
                        break
                    retry_counts[handle] = attempt + 1
                    try:
                        window_name = ControlFromHandle(handle).Name
                    except Exception:
                        window_name = "Unknown"
                    logger.warning(
                        f"Error in processing window '{window_name}' (handle {handle}), "
                        f"retry attempt {retry_counts[handle]}/{THREAD_MAX_RETRIES}\nError: {e}"
                    )
                    wait_time = 0.5 * (2 ** attempt)
                    if attempt < THREAD_MAX_RETRIES and wait_time < self.element_budget.seconds_left:
                        logger.debug(f"Retrying window {handle} in {wait_time}s...")
                        sleep(wait_time)
                    else:
                        logger.error(f"Task failed completely for handle {handle} after {attempt} retries")
                        failed_handles.append(handle)
                        break

        return interactive_nodes, scrollable_nodes, dom_informative_nodes, failed_handles, window_sem_nodes

    def iou_bounding_box(self, window_box: Rect, element_box: Rect) -> BoundingBox:
        clipped = element_box.intersect(window_box).intersect(self.screen_box)
        if clipped.right > clipped.left and clipped.bottom > clipped.top:
            return BoundingBox(
                left=clipped.left,
                top=clipped.top,
                right=clipped.right,
                bottom=clipped.bottom,
                width=clipped.width(),
                height=clipped.height()
            )
        return BoundingBox(left=0, top=0, right=0, bottom=0, width=0, height=0)

    def _append_word_nodes(self, word_elements:list[tuple[str,Rect]], reference_box:Rect, window_name:str,
                            target_nodes:list[TreeElementNode], current_semantic_node:'Optional[SemanticNode]'=None,
                            is_chromium:bool=False, index:Optional[int]=None):
        """Append one interactive `TreeElementNode` (control_type='Word') per (word, rect) pair.

        Adjacent words on one line are merged when this top-level window should
        merge them (Chromium/Electron by default, or an explicit env override).
        With `index`, they go to that place among the children of `current_semantic_node`.
        """
        if merge_word_nodes_enabled(is_chromium=is_chromium):
            word_elements = merge_word_runs(word_elements)
        for word, rect in word_elements:
            if not self.element_budget.try_consume():
                break
            bounding_box = self.iou_bounding_box(reference_box, rect)
            if bounding_box.width <= 0 or bounding_box.height <= 0:
                continue
            center = bounding_box.get_center()
            word_node = TreeElementNode(**{
                'name':word,
                'control_type':'Word',
                'bounding_box':bounding_box,
                'center':center,
                'window_name':window_name,
                'metadata':{}
            })
            target_nodes.append(word_node)
            if current_semantic_node is not None:
                siblings = current_semantic_node.children
                siblings.insert(len(siblings) if index is None else index, SemanticNode(
                    control_type='Word',
                    element_type='interactive',
                    name=word,
                    window_name=window_name,
                    center=center,
                    bounding_box=bounding_box,
                    metadata={},
                    element=word_node,
                ))



    def element_has_child_element(self, node:Control,control_type:str,child_control_type:str):
        # node is cached — use cached property
        if node.CachedLocalizedControlType==control_type:
            first_child=node.GetFirstChildControl()
            if first_child is None:
                return False
            # first_child from GetFirstChildControl() is NOT cached — use live access
            return first_child.LocalizedControlType==child_control_type

    def _dom_correction(self, node:Control, dom_interactive_nodes:list[TreeElementNode], window_name:str):
        if self.element_has_child_element(node,'list item','link') or self.element_has_child_element(node,'item','link') or self.element_has_child_element(node,"option","button"):
            dom_interactive_nodes.pop()
            return None
        elif node.CachedControlTypeName=='GroupControl':
            dom_interactive_nodes.pop()
            # Inlined is_keyboard_focusable logic for correction
            control_type_name_check = node.CachedControlTypeName
            is_kb_focusable = False
            if control_type_name_check in set(['EditControl','ButtonControl','CheckBoxControl','RadioButtonControl','TabItemControl']):
                 is_kb_focusable = True
            else:
                 is_kb_focusable = node.CachedIsKeyboardFocusable

            if is_kb_focusable:
                child=node
                visited_rids: set[tuple[int, ...]] = set()
                try:
                    rid = child.GetRuntimeId()
                    if rid:
                        visited_rids.add(tuple(rid))
                except Exception:
                    pass
                max_dom_correction_depth = 128
                try:
                    for _ in range(max_dom_correction_depth):
                        next_child = child.GetFirstChildControl()
                        if next_child is None:
                            break
                        # Children from GetFirstChildControl() are NOT cached — use live access
                        if child.ControlTypeName in INTERACTIVE_CONTROL_TYPE_NAMES:
                            return None
                        try:
                            next_rid = next_child.GetRuntimeId()
                            next_rid_key = tuple(next_rid) if next_rid else None
                        except Exception:
                            next_rid_key = None
                        if next_rid_key is not None:
                            if next_rid_key in visited_rids:
                                logger.warning("Cycle detected in _dom_correction first-child walk; aborting.")
                                return None
                            visited_rids.add(next_rid_key)
                        child = next_child
                    else:
                        logger.warning("Depth cap (%d) exceeded in _dom_correction; aborting.", max_dom_correction_depth)
                        return None
                except Exception:
                    return None
                if child.ControlTypeName!='TextControl':
                    return None
                metadata:dict[str,Any]={}
                # node is cached — use cached properties
                element_bounding_box = node.CachedBoundingRectangle
                bounding_box=self.iou_bounding_box(self.dom_bounding_box,element_bounding_box)
                center = bounding_box.get_center()
                has_focused=node.CachedHasKeyboardFocus
                accelerator_key=node.CachedAcceleratorKey
                metadata['has_focused']=has_focused
                if accelerator_key:
                    metadata['shortcut']=accelerator_key

                if isinstance(node,EditControl):
                    try:
                        value = node.GetCachedPropertyValue(PropertyId.LegacyIAccessibleValueProperty)
                        metadata['value']=value.strip() if value else '(empty)'
                    except Exception:
                        pass

                    try:
                        help_text = node.CachedHelpText
                        if help_text:
                            metadata['help_text']=help_text
                    except Exception:
                        pass
                if child.Name.strip():
                    dom_interactive_nodes.append(TreeElementNode(**{
                        'name':child.Name.strip(),
                        'control_type':node.CachedLocalizedControlType,
                        'bounding_box':bounding_box,
                        'center':center,
                        'window_name':window_name,
                        'metadata':metadata
                    }))
        elif self.element_has_child_element(node,'link','heading'):
            dom_interactive_nodes.pop()
            # child from GetFirstChildControl() is NOT cached — use live access
            node=node.GetFirstChildControl()
            control_type='link'
            value = node.GetPropertyValue(PropertyId.LegacyIAccessibleValueProperty) or ''
            element_bounding_box = node.BoundingRectangle
            bounding_box=self.iou_bounding_box(self.dom_bounding_box,element_bounding_box)
            center = bounding_box.get_center()
            is_focused=node.HasKeyboardFocus
            metadata:dict[str,Any]={}
            metadata['has_focused']=is_focused
            if node.Name.strip():
                dom_interactive_nodes.append(TreeElementNode(**{
                    'name':node.Name.strip(),
                    'control_type':control_type,
                    'bounding_box':bounding_box,
                    'center':center,
                    'window_name':window_name,
                    'metadata':metadata
                }))
        else:
            if not node.Name.strip():
                dom_interactive_nodes.pop()


    @staticmethod
    def _scroll_area(dom_node: Optional[ScrollElementNode]) -> int:
        """Return the size of the area that a document scrolls, 0 if it doesn't scroll."""
        if dom_node is None or not dom_node.metadata['vertical_scrollable']:
            return 0
        return dom_node.bounding_box.width*dom_node.bounding_box.height

    def tree_traversal(self, node: Control, window_bounding_box:Rect, window_name:str, is_browser:bool,
                    interactive_nodes:Optional[list[TreeElementNode]]=None, scrollable_nodes:Optional[list[ScrollElementNode]]=None,
                    dom_interactive_nodes:Optional[list[TreeElementNode]]=None, dom_informative_nodes:Optional[list[TextElementNode]]=None,
                    is_dom:bool=False, is_dialog:bool=False,
                    element_cache_req:Optional[Any]=None, children_cache_req:Optional[Any]=None,
                    current_semantic_node:'Optional[SemanticNode]'=None,
                    ancestor_runtime_ids:Optional[frozenset[tuple[int, ...]]]=None,
                    is_chromium:bool=False, page_text:Optional[PageText]=None, text_owners:tuple[Control, ...]=()):
        try:
            # Build cached control if caching is enabled
            if not hasattr(node, '_is_cached') and element_cache_req:
                node = CachedControlHelper.build_cached_control(node, element_cache_req)

            # Checks to skip the nodes that are not interactive
            is_offscreen = node.CachedIsOffscreen
            control_type_name = node.CachedControlTypeName
            # class_name = node.CachedClassName
            semantic_added = False
            is_interactive = False

            if page_text is not None and control_type_name == "TextControl":
                # A piece of the page's text. It has no children.
                page_text.add(node, text_owners, current_semantic_node)
                return

            # A provider can hand back a child whose RuntimeId equals one of its own
            # ancestors (seen with an expanded Edge <select>), which sends this recursion
            # around in circles. The element budget cannot catch that: a cyclic pane
            # appends no output nodes, so it never consumes budget and never trips the
            # limit — the walk just runs until RecursionError, and Snapshot never returns.
            # This sits after the property reads above so stale elements keep taking the
            # established dead-element path instead of failing on a missing accessor.
            runtime_id = _runtime_identity(node)
            if runtime_id is not None:
                if ancestor_runtime_ids is not None and runtime_id in ancestor_runtime_ids:
                    logger.warning(
                        "[Tree] Cutting cyclic UIA branch in '%s': element %s repeats an "
                        "ancestor's RuntimeId",
                        window_name,
                        runtime_id,
                    )
                    return
                ancestor_runtime_ids = (ancestor_runtime_ids or frozenset()) | {runtime_id}

            # Patterns, words, selections and _dom_correction() need calls into the program.
            # When the time is up, only what is in the cache is read.
            may_call = not self.element_budget.out_of_time()

            # Scrollable check
            if scrollable_nodes is not None and may_call:
                if (control_type_name not in (INTERACTIVE_CONTROL_TYPE_NAMES|INFORMATIVE_CONTROL_TYPE_NAMES)) and not is_offscreen:
                    try:
                        scroll_pattern:ScrollPattern=node.GetCachedPattern(PatternId.ScrollPattern, True)
                        box = node.CachedBoundingRectangle
                        # Scroll with its label goes to a point in it, which has to be on screen:
                        # a window can reach past the edge, and a frame past its page.
                        clip_box = self.dom_bounding_box if is_browser and is_dom else window_bounding_box
                        visible_box = self.iou_bounding_box(clip_box, box)
                        if scroll_pattern and scroll_pattern.VerticallyScrollable and visible_box.width > 0:
                            x,y=random_point_within_bounding_box(visible_box,scale_factor=0.8)
                            center = Center(x=x,y=y)
                            name = node.CachedName
                            automation_id = node.CachedAutomationId
                            localized_control_type = node.CachedLocalizedControlType
                            metadata:dict[str,Any]={}
                            metadata['has_focused']=node.CachedHasKeyboardFocus
                            metadata['horizontal_scrollable']=scroll_pattern.HorizontallyScrollable
                            metadata['horizontal_scroll_percent']=round(scroll_pattern.HorizontalScrollPercent,2) if scroll_pattern.HorizontallyScrollable else 0
                            metadata['vertical_scrollable']=scroll_pattern.VerticallyScrollable
                            metadata['vertical_scroll_percent']=round(scroll_pattern.VerticalScrollPercent,2) if scroll_pattern.VerticallyScrollable else 0

                            sem_scroll_name = name.strip() or automation_id or localized_control_type.capitalize() or "''"
                            self.element_budget.try_consume()
                            scroll_node=ScrollElementNode(**{
                                'name':sem_scroll_name,
                                'control_type':localized_control_type.title(),
                                'bounding_box':BoundingBox(**{
                                    'left':box.left,
                                    'top':box.top,
                                    'right':box.right,
                                    'bottom':box.bottom,
                                    'width':box.width(),
                                    'height':box.height()
                                }),
                                'center':center,
                                'window_name':window_name,
                                'metadata':metadata
                            })
                            scrollable_nodes.append(scroll_node)
                            if current_semantic_node is not None and not is_dom:
                                current_semantic_node.add_child(SemanticNode(
                                    control_type=localized_control_type.title(),
                                    element_type='scrollable',
                                    name=sem_scroll_name,
                                    window_name=window_name,
                                    center=center,
                                    bounding_box=BoundingBox(
                                        left=box.left, top=box.top, right=box.right, bottom=box.bottom,
                                        width=box.width(), height=box.height()
                                    ),
                                    metadata=dict(metadata),
                                    element=scroll_node,
                                ))
                                semantic_added = True
                    except Exception:
                        pass

            # Interactive and Informative checks
            # Pre-calculate common properties
            is_control_element = node.CachedIsControlElement
            element_bounding_box = node.CachedBoundingRectangle
            width = element_bounding_box.width()
            height = element_bounding_box.height()
            area = width * height

            # Is Visible Check
            is_visible = (area > 0) and (not is_offscreen or control_type_name=="EditControl" or (control_type_name=="ListItemControl" and is_browser)) and is_control_element

            if is_visible:
                is_enabled = node.CachedIsEnabled
                if is_enabled:
                    # Determine is_keyboard_focusable
                    if control_type_name in set(['EditControl','ButtonControl','CheckBoxControl','RadioButtonControl','TabItemControl','ListItemControl']):
                        is_keyboard_focusable = True
                    else:
                        #Experimentally, ListItemControl is keyboard focusable
                        is_keyboard_focusable = node.CachedIsKeyboardFocusable

                    # Interactive Check
                    if interactive_nodes is not None:
                        is_interactive = False
                        if is_browser and control_type_name in set(['DataItemControl']) and not is_keyboard_focusable:
                            is_interactive = False
                        elif not is_browser and control_type_name == "ImageControl" and is_keyboard_focusable:
                            is_interactive = True
                        elif control_type_name in (INTERACTIVE_CONTROL_TYPE_NAMES|DOCUMENT_CONTROL_TYPE_NAMES):
                             # Role check
                             try:
                                role = node.GetCachedPropertyValue(PropertyId.LegacyIAccessibleRoleProperty)
                                is_role_interactive = AccessibleRoleNames.get(role, "Default") in INTERACTIVE_ROLES
                             except Exception:
                                is_role_interactive = False

                             # Image check
                             is_image = False
                             if control_type_name == 'ImageControl': # approximated
                                 localized = node.CachedLocalizedControlType
                                 if localized == 'graphic' or not is_keyboard_focusable:
                                     is_image = True

                             if is_role_interactive and (not is_image or is_keyboard_focusable):
                                 is_interactive = True

                        elif control_type_name == 'GroupControl':
                             if is_browser:
                                try:
                                    has_expand_collapse = node.GetCachedPropertyValue(PropertyId.ExpandCollapseExpandCollapseStateProperty)
                                    if has_expand_collapse in ExpandCollapseState:
                                        is_interactive = True
                                except Exception:
                                    pass

                                try:
                                    role = node.GetCachedPropertyValue(PropertyId.LegacyIAccessibleRoleProperty)
                                    is_role_interactive = AccessibleRoleNames.get(role, "Default") in INTERACTIVE_ROLES
                                except Exception:
                                    is_role_interactive = False

                                is_default_action = False
                                try:
                                    default_action = node.GetCachedPropertyValue(PropertyId.LegacyIAccessibleDefaultActionProperty)
                                    if default_action and default_action.title() in DEFAULT_ACTIONS:
                                        is_default_action = True
                                except Exception:
                                    pass

                                if is_role_interactive and (is_default_action or is_keyboard_focusable):
                                    is_interactive = True
                                
                        if isinstance(node,DocumentControl):
                            is_interactive=True

                        # An edit field scrolled out of view passes the visibility check above,
                        # which keeps edits that UIA reports off-screen. Clipped to its page or
                        # window and to the screen, its box is empty: its center would be (0,0),
                        # the top-left corner of the primary display, where Click and Type with
                        # its label would go. Leave out what has nothing on screen, as the IA2
                        # walk and the word nodes do.
                        if is_interactive:
                            clip_box = window_bounding_box
                            if is_browser and is_dom:
                                clip_box = self.dom_bounding_box
                            visible_box = self.iou_bounding_box(clip_box, element_bounding_box)
                            is_interactive = visible_box.width > 0 and visible_box.height > 0

                        if is_interactive:
                            is_focused = node.CachedHasKeyboardFocus
                            name = node.CachedName.strip()
                            localized_control_type = node.CachedLocalizedControlType
                            accelerator_key = node.CachedAcceleratorKey

                            metadata:dict[str,Any]={}
                            metadata['has_focused']=is_focused
                            if accelerator_key:
                                metadata['shortcut']=accelerator_key

                            word_elements: list[tuple[str, Rect]] = []

                            try:
                                help_text = node.CachedHelpText
                                if help_text:
                                    metadata['help_text']=help_text
                            except Exception:
                                pass

                            # Mark the selected radio button, tab or list/tree item. IsSelected is in
                            # the walk's cache request; elements without SelectionItem report its
                            # default, False.
                            try:
                                is_selected = node.GetCachedPropertyValue(PropertyId.SelectionItemIsSelectedProperty)
                                if is_selected is True:
                                    metadata['is_selected'] = True
                            except Exception:
                                pass

                            if isinstance(node,(ButtonControl,CheckBoxControl)):
                                try:
                                    toggle_state = node.GetCachedPropertyValue(PropertyId.ToggleToggleStateProperty)
                                    if toggle_state is not None:
                                        match toggle_state:
                                            case ToggleState.On:
                                                metadata['toggle_state'] = 'on'
                                            case ToggleState.Off:
                                                metadata['toggle_state'] = 'off'
                                            case _:
                                                pass
                                except Exception:
                                    pass

                            if isinstance(node,(EditControl,DocumentControl,ImageControl)):
                                is_password = False
                                try:
                                    is_password = bool(node.CachedIsPassword)
                                    if is_password:
                                        metadata['is_password']=True
                                except Exception:
                                    pass

                                try:
                                    value = node.GetCachedPropertyValue(PropertyId.LegacyIAccessibleValueProperty)
                                    metadata['value']=value.strip() if value else '(empty)'
                                    if may_call and not is_password and not is_dom and page_text is None:
                                        if node.CachedFrameworkId=="Qt":
                                            view=Rect(visible_box.left,visible_box.top,visible_box.right,visible_box.bottom)
                                            lines=text_in_view(node, view, self.element_budget.out_of_time)
                                            # The walk goes from the last element to the first, and the tree is
                                            # turned around when it is done
                                            word_elements=lines[::-1]
                                        else:
                                            words=node.GetAllWordBoundingBoxes(self.element_budget.out_of_time)
                                            for word,boxes in words:
                                                for box in boxes:
                                                    word_elements.append((word,box))
                                except Exception:
                                    pass

                                # Selection state, reported only when there is a real (non-empty)
                                # selection — a bare caret is the resting state of every focused
                                # field and would be noise on every node.
                                if may_call and not is_password:
                                    try:
                                        text_pattern = node.GetPattern(PatternId.TextPattern)
                                        if text_pattern is not None:
                                            selection = text_pattern.GetSelection()
                                            if selection:
                                                selected_range = selection[0]
                                                selected_text = selected_range.GetText()
                                                if selected_text:
                                                    metadata['selected_text'] = selected_text
                                                    document_range = text_pattern.DocumentRange
                                                    starts_at_doc_start = selected_range.CompareEndpoints(
                                                        TextPatternRangeEndpoint.Start, document_range, TextPatternRangeEndpoint.Start
                                                    ) == 0
                                                    ends_at_doc_end = selected_range.CompareEndpoints(
                                                        TextPatternRangeEndpoint.End, document_range, TextPatternRangeEndpoint.End
                                                    ) == 0
                                                    if starts_at_doc_start and ends_at_doc_end:
                                                        metadata['all_selected'] = True
                                    except Exception:
                                        pass

                            if isinstance(node,ComboBoxControl):
                                try:
                                    value = node.GetCachedPropertyValue(PropertyId.LegacyIAccessibleValueProperty)
                                    metadata['value']=value.strip() if value else '(empty)'
                                except Exception:
                                    pass
                                
                                try:
                                    control_state=node.GetCachedPropertyValue(PropertyId.ExpandCollapseExpandCollapseStateProperty)
                                    match control_state:
                                        case ExpandCollapseState.Expanded:
                                            metadata['expand_collapse_state']='expanded'
                                        case ExpandCollapseState.Collapsed:
                                            metadata['expand_collapse_state']='collapsed'
                                        case ExpandCollapseState.PartiallyExpanded:
                                            metadata['expand_collapse_state']='partially expanded'
                                        case _:
                                            pass
                                except Exception:
                                    pass

                                try:
                                    can_select_multiple=node.GetCachedPropertyValue(PropertyId.SelectionCanSelectMultipleProperty)
                                    metadata['can_select_multiple']=can_select_multiple
                                except Exception:
                                    pass

                                try:
                                    is_selection_required=node.GetCachedPropertyValue(PropertyId.SelectionIsSelectionRequiredProperty)
                                    metadata['is_selection_required']=is_selection_required
                                except Exception:
                                    pass

                                if may_call:
                                    try:
                                        selection_raw = node.GetCachedPropertyValue(PropertyId.SelectionSelectionProperty)
                                        selected_items = Control.CreateControlsFromRawElementArray(selection_raw)
                                        selected_names = [item.Name for item in selected_items if item.Name]
                                        if selected_names:
                                            metadata['selection'] = selected_names
                                    except Exception:
                                        pass

                            if isinstance(node, SliderControl):
                                try:
                                    value = node.GetCachedPropertyValue(PropertyId.RangeValueValueProperty)
                                    minimum = node.GetCachedPropertyValue(PropertyId.RangeValueMinimumProperty)
                                    maximum = node.GetCachedPropertyValue(PropertyId.RangeValueMaximumProperty)
                                    if value is not None:
                                        metadata['value'] = round(value, 2)
                                    if minimum is not None:
                                        metadata['min'] = round(minimum, 2)
                                    if maximum is not None:
                                        metadata['max'] = round(maximum, 2)
                                except Exception:
                                    pass

                            if is_browser and is_dom:
                                bounding_box=self.iou_bounding_box(self.dom_bounding_box,element_bounding_box)
                                center = bounding_box.get_center()
                                tree_node=TreeElementNode(**{
                                    'name':name,
                                    'control_type':localized_control_type.title(),
                                    'bounding_box':bounding_box,
                                    'center':center,
                                    'window_name':window_name,
                                    'metadata':metadata
                                })
                                self.element_budget.try_consume()
                                dom_interactive_nodes.append(tree_node)
                                if may_call:
                                    self._dom_correction(node, dom_interactive_nodes, window_name)
                                elif not name:
                                    dom_interactive_nodes.pop()
                                self._append_word_nodes(word_elements, self.dom_bounding_box, window_name, dom_interactive_nodes, is_chromium=is_chromium)
                            else:
                                bounding_box=self.iou_bounding_box(window_bounding_box,element_bounding_box)
                                center = bounding_box.get_center()
                                if name:
                                    tree_node=TreeElementNode(**{
                                        'name':name,
                                        'control_type':localized_control_type.title(),
                                        'bounding_box':bounding_box,
                                        'center':center,
                                        'window_name':window_name,
                                        'metadata':metadata
                                    })
                                    self.element_budget.try_consume()
                                    interactive_nodes.append(tree_node)
                                    if current_semantic_node is not None:
                                        current_semantic_node.add_child(SemanticNode(
                                            control_type=tree_node.control_type,
                                            element_type='interactive',
                                            name=tree_node.name,
                                            window_name=tree_node.window_name,
                                            center=tree_node.center,
                                            bounding_box=tree_node.bounding_box,
                                            metadata=dict(tree_node.metadata),
                                            element=tree_node,
                                        ))
                                        semantic_added = True
                                self._append_word_nodes(word_elements, window_bounding_box, window_name, interactive_nodes, current_semantic_node, is_chromium=is_chromium)

                    # Informative Check
                    if dom_informative_nodes is not None:
                         # is_element_text check
                         is_text = False
                         if control_type_name in INFORMATIVE_CONTROL_TYPE_NAMES:
                              # is_element_image check
                              is_image_check = False
                              if control_type_name == 'ImageControl':
                                   localized = node.CachedLocalizedControlType

                                   if not is_keyboard_focusable:
                                        if localized == 'graphic':
                                             is_image_check = True
                                        else:
                                             is_image_check = True
                                   elif localized == 'graphic':
                                        is_image_check = True

                              if not is_image_check:
                                  is_text = True

                         if is_text:
                             if is_browser and is_dom:
                                 name = node.CachedName
                                 self.element_budget.try_consume()
                                 dom_informative_nodes.append(TextElementNode(
                                     text=name.strip(),
                                     bounding_box=BoundingBox.from_bounding_rectangle(
                                         node.CachedBoundingRectangle
                                     ),
                                 ))

            # Semantic tree: promote named structural containers to tree nodes
            semantic_parent = current_semantic_node
            if (current_semantic_node is not None and not is_dom and not is_offscreen
                    and not semantic_added and control_type_name in STRUCTURAL_CONTROL_TYPE_NAMES):
                try:
                    struct_name = node.CachedName.strip()
                    if struct_name:
                        struct_node = SemanticNode(
                            control_type=node.CachedLocalizedControlType.title(),
                            element_type='structural',
                            name=struct_name,
                            window_name=window_name,
                        )
                        current_semantic_node.add_child(struct_node)
                        semantic_parent = struct_node
                except Exception:
                    pass

            # Phase 3: Cached Children Retrieval
            if self.element_budget.out_of_time():
                # The callers go on with the children they have, which are in the cache: one slow
                # call can bring hundreds of them and use up all the time.
                return
            children = CachedControlHelper.get_cached_children(node, children_cache_req)

            if page_text is not None:
                if (is_interactive and not isinstance(node, DocumentControl)) or is_clickable_part(node, text_owners):
                    text_owners = (*text_owners, node)
                if is_visible and not is_offscreen and not children and control_type_name in INTERACTIVE_CONTROL_TYPE_NAMES and not node.CachedIsPassword:
                    # Chromium has no elements for the text in most controls. What a field or a
                    # disabled button says is in no name that is listed.
                    page_text.add(node, text_owners, current_semantic_node)

            # Recursively traverse the tree the right to left for normal apps and for DOM traverse from left to right
            for child in (children if is_dom else reversed(children)):
                if self.element_budget.exhausted:
                    # Stop descending once the element budget is spent — this is what
                    # bounds traversal time on huge flat lists/grids (thousands of rows),
                    # not just the size of the appended node lists.
                    break
                try:
                    # Check if the child is a DOM element
                    if is_browser and child.CachedAutomationId=="RootWebArea":
                        bounding_box=child.CachedBoundingRectangle
                        if is_dom:
                            # The document of a frame in the page has this id too. Clip what is in
                            # it to the part of the frame that the page shows.
                            outer_box=self.dom_bounding_box
                            self.dom_bounding_box=self.iou_bounding_box(outer_box, bounding_box)
                        else:
                            self.dom_bounding_box=BoundingBox(left=bounding_box.left,top=bounding_box.top,
                            right=bounding_box.right,bottom=bounding_box.bottom,width=bounding_box.width(),
                            height=bounding_box.height())
                            self.page_box=self.dom_bounding_box
                        # Capture the plain ScrollElementNode immediately instead of keeping the
                        # live UIA Control on self.dom, so no COM reference outlives the walk.
                        dom_node=self._build_dom_node(child, self.dom_bounding_box)
                        # The page's own scroll position counts. If the page doesn't scroll, a frame
                        # that covers most of it stands in for it: a web app can run in one.
                        most=max(self._scroll_area(self._dom_node), self.page_box.width*self.page_box.height//2)
                        if not is_dom or self._scroll_area(dom_node)>most:
                            self._dom_node=dom_node
                        self._has_uia_dom=True
                        # enter DOM subtree
                        self.tree_traversal(child, window_bounding_box, window_name, is_browser, interactive_nodes, scrollable_nodes, dom_interactive_nodes, dom_informative_nodes, is_dom=True, is_dialog=is_dialog, element_cache_req=element_cache_req, children_cache_req=children_cache_req, current_semantic_node=None, ancestor_runtime_ids=ancestor_runtime_ids, is_chromium=is_chromium)
                        if is_dom:
                            # The page goes on after the frame
                            self.dom_bounding_box=outer_box
                    elif (is_chromium and page_text is None and child.CachedAutomationId=="RootWebArea"
                            and merge_word_nodes_enabled(is_chromium=True)
                            and (text_pattern:=child.GetPattern(PatternId.TextPattern))):
                        # The page of an Electron app: its text comes from its elements
                        app_text = PageText(text_pattern, self.element_budget.out_of_time)
                        page_cache_req = CacheRequestFactory.create_page_traversal_cache()
                        if getattr(children_cache_req, "leaves_out_offscreen", False) is True:
                            leave_out_offscreen(page_cache_req, self.element_budget.out_of_time)
                        self.tree_traversal(child, window_bounding_box, window_name, is_browser, interactive_nodes, scrollable_nodes, dom_interactive_nodes, dom_informative_nodes, is_dom=is_dom, is_dialog=is_dialog, element_cache_req=element_cache_req, children_cache_req=page_cache_req, current_semantic_node=semantic_parent, ancestor_runtime_ids=ancestor_runtime_ids, is_chromium=is_chromium, page_text=app_text)
                        for line in app_text.lines():
                            self._append_word_nodes([(line.text, line.rect)], window_bounding_box, window_name, interactive_nodes, line.parent, index=line.index)
                    # Check if the child is a dialog
                    elif isinstance(child,WindowControl):
                        if not child.CachedIsOffscreen:
                            if is_dom:
                                bounding_box=child.CachedBoundingRectangle
                                if bounding_box.width() > 0.8*self.page_box.width:
                                    # Because this window element covers the majority of the screen
                                    dom_interactive_nodes.clear()
                            else:
                                # Inline is_window_modal
                                is_modal = False
                                try:
                                    is_modal = child.GetCachedPropertyValue(PropertyId.WindowIsModalProperty)
                                except Exception:
                                    is_modal = False

                                if is_modal:
                                    interactive_nodes.clear()
                        # enter dialog subtree
                        self.tree_traversal(child, window_bounding_box, window_name, is_browser, interactive_nodes, scrollable_nodes, dom_interactive_nodes, dom_informative_nodes, is_dom=is_dom, is_dialog=True, element_cache_req=element_cache_req, children_cache_req=children_cache_req, current_semantic_node=semantic_parent, ancestor_runtime_ids=ancestor_runtime_ids, is_chromium=is_chromium, page_text=page_text, text_owners=text_owners)
                    else:
                        # normal non-dialog children
                        self.tree_traversal(child, window_bounding_box, window_name, is_browser, interactive_nodes, scrollable_nodes, dom_interactive_nodes, dom_informative_nodes, is_dom=is_dom, is_dialog=is_dialog, element_cache_req=element_cache_req, children_cache_req=children_cache_req, current_semantic_node=semantic_parent, ancestor_runtime_ids=ancestor_runtime_ids, is_chromium=is_chromium, page_text=page_text, text_owners=text_owners)
                except TypeError as e:
                    if not _is_comtypes_variant_ord_typeerror(e):
                        raise

                    logger.warning(
                        "Skipping UI element in '%s' due to comtypes VARIANT marshaling TypeError: %s",
                        window_name,
                        e,
                    )
                    continue
        except TypeError as e:
            if not _is_comtypes_variant_ord_typeerror(e):
                logger.error(f"Error in tree_traversal: {e}", exc_info=True)
                raise

            logger.warning(
                "Skipping subtree in '%s' due to comtypes VARIANT marshaling TypeError: %s",
                window_name,
                e,
            )
        except Exception as e:
            if is_uia_dead_element_error(e):
                logger.debug("Skipping dead UIA subtree in '%s': %s", window_name, e)
                return
            logger.error(f"Error in tree_traversal: {e}", exc_info=True)
            raise

    def app_name_correction(self,window_name:str)->str:
        match window_name:
            case "Progman":
                return "Desktop"
            case 'Shell_TrayWnd'|'Shell_SecondaryTrayWnd':
                return "Taskbar"
            case 'Microsoft.UI.Content.PopupWindowSiteBridge':
                return "Context Menu"
            case _:
                return window_name

    def get_nodes(self, handle: int, is_browser:bool=False, wait_time:float=0, use_dom:bool=False) -> tuple[list[TreeElementNode],list[ScrollElementNode],list[TextElementNode],Optional[SemanticNode]]:
        if use_dom and not is_browser:
            logger.debug("[Tree] Skipping non-browser window %s in use_dom mode", handle)
            return ([], [], [], None)
        if wait_time > 0:
            sleep(wait_time)
        try:
            node = ControlFromHandle(handle)
            if not node:
                 raise RuntimeError(f"Failed to create Control from window handle {handle:#x}")

            # Create fresh cache requests for this traversal session
            element_cache_req = CacheRequestFactory.create_tree_traversal_cache()
            element_cache_req.TreeScope = TreeScope.TreeScope_Element

            children_cache_req = CacheRequestFactory.create_tree_traversal_cache()
            children_cache_req.TreeScope = TreeScope.TreeScope_Element | TreeScope.TreeScope_Children

            window_bounding_box=node.BoundingRectangle

            interactive_nodes, dom_interactive_nodes, dom_informative_nodes, scrollable_nodes = [], [], [], []
            window_name=node.Name.strip()
            window_name=self.app_name_correction(window_name)

            window_sem_node = SemanticNode(
                control_type='Window',
                element_type='window',
                name=window_name,
                window_name=window_name,
            )
            # A browser's own controls (tabs, address bar, toolbar buttons, its dialogs) join the
            # tree like any app's. use_dom=True leaves them out and keeps the page alone.
            traversal_parent = None if is_browser and use_dom else window_sem_node

            # Class name, not is_window_browser(): that helper matches Firefox and
            # misses Electron apps such as VS Code, Cursor, Slack, and Discord.
            is_chromium = is_chromium_window(node)
            if is_chromium:
                leave_out_offscreen(children_cache_req, self.element_budget.out_of_time)
            self.tree_traversal(node, window_bounding_box, window_name, is_browser, interactive_nodes, scrollable_nodes, dom_interactive_nodes, dom_informative_nodes, is_dom=False, is_dialog=False, element_cache_req=element_cache_req, children_cache_req=children_cache_req, current_semantic_node=traversal_parent, is_chromium=is_chromium)

            # IA2 fallback: Firefox doesn't expose RootWebArea via UIA, so the traversal
            # above finds no DOM content. If this is a browser window and UIA gave us no
            # DOM, walk the IAccessible tree (MSAA / IA2) instead. A walk that ran out of
            # time may just not have reached the DOM.
            if is_browser and use_dom and not self.element_budget.timed_out and not getattr(self, '_has_uia_dom', False) and getattr(self, 'dom', None) is None:
                try:
                    window_box = BoundingBox(
                        left=window_bounding_box.left,
                        top=window_bounding_box.top,
                        right=window_bounding_box.right,
                        bottom=window_bounding_box.bottom,
                        width=window_bounding_box.width(),
                        height=window_bounding_box.height(),
                    )
                    ia2_t0 = perf_counter()
                    ia2_result = ia2_traversal.traverse_window(
                        hwnd=handle,
                        window_name=window_name,
                        window_bounding_box=window_box,
                        out_of_time=self.element_budget.out_of_time,
                    )
                    ia2_ms = (perf_counter() - ia2_t0) * 1000
                    if ia2_result:
                        # traverse_window() already walked the IAccessible tree, up to the
                        # deadline if there is one, so this can't bound traversal time — but
                        # it still caps how much of the result gets appended/serialized.
                        remaining = self.element_budget.remaining
                        capped_interactive = ia2_result.interactive_nodes[:remaining]
                        remaining_after_interactive = max(0, remaining - len(capped_interactive))
                        capped_informative = ia2_result.informative_nodes[:remaining_after_interactive]
                        if (
                            len(capped_interactive) < len(ia2_result.interactive_nodes)
                            or len(capped_informative) < len(ia2_result.informative_nodes)
                        ):
                            self.element_budget.truncated = True
                        self.element_budget.try_consume(len(capped_interactive) + len(capped_informative))
                        dom_interactive_nodes.extend(capped_interactive)
                        dom_informative_nodes.extend(capped_informative)
                        # Pin the bbox to the FIRST Firefox window walked (the active
                        # one — it's first in windows_handles). Subsequent windows
                        # contribute nodes but mustn't clobber the active window's bbox.
                        if not self.dom_is_ia2:
                            self.dom_bounding_box = ia2_result.dom_bounding_box or window_box
                            self.dom_is_ia2 = True
                        logger.info(
                            "IA2 fallback for '%s' produced %d interactive / %d informative nodes in %.1fms",
                            window_name,
                            len(ia2_result.interactive_nodes),
                            len(ia2_result.informative_nodes),
                            ia2_ms,
                        )
                except Exception as e:
                    logger.warning("IA2 fallback failed for '%s' (handle %#x): %s", window_name, handle, e)

            if self.element_budget.timed_out:
                self.element_budget.timed_out_window = window_name

            logger.debug(f'Window name:{window_name}')
            logger.debug(f'Interactive nodes:{len(interactive_nodes)}')
            if is_browser:
                logger.debug(f'DOM interactive nodes:{len(dom_interactive_nodes)}')
                logger.debug(f'DOM informative nodes:{len(dom_informative_nodes)}')
            logger.debug(f'Scrollable nodes:{len(scrollable_nodes)}')

            # tree_traversal visits reversed(children) for native apps — fix ordering now
            _reverse_children_order(window_sem_node)
            if is_browser:
                # The page comes from the flat DOM lists, in page order, after the browser's own
                # controls. The walk enters RootWebArea without a semantic parent.
                for n in dom_interactive_nodes:
                    window_sem_node.add_child(SemanticNode(
                        control_type=n.control_type,
                        element_type='interactive',
                        name=n.name,
                        window_name=n.window_name,
                        center=n.center,
                        bounding_box=n.bounding_box,
                        metadata=dict(n.metadata),
                        element=n,
                    ))
                for text_node in dom_informative_nodes:
                    if text_node.text:
                        window_sem_node.add_child(SemanticNode(
                            control_type='Text',
                            element_type='informative',
                            name=text_node.text,
                            window_name=window_name,
                            bounding_box=text_node.bounding_box,
                        ))

            if use_dom:
                return (dom_interactive_nodes, scrollable_nodes, dom_informative_nodes, window_sem_node)
            else:
                interactive_nodes.extend(dom_interactive_nodes)
                return (interactive_nodes, scrollable_nodes, dom_informative_nodes, window_sem_node)
        except COMError as e:
            uia_exc = from_com_error(e)
            if isinstance(uia_exc, UIADeadElementError):
                logger.debug(f"Window {handle:#x} is no longer accessible (dead element)")
            else:
                logger.error(f"UIA error for handle {handle:#x}: {uia_exc}")
            raise uia_exc from e
        except Exception as e:
            logger.error(f"Error getting nodes for handle {handle}: {e}")
            raise

    def on_focus_change(self, sender: Any):
        """Handle focus change events."""
        # Debounce duplicate events
        current_time = perf_counter()
        element = Control.CreateControlFromElement(sender)
        runtime_id=element.GetRuntimeId()
        event_key = tuple(runtime_id)
        if hasattr(self, '_last_focus_event') and self._last_focus_event:
            last_key, last_time = self._last_focus_event
            if last_key == event_key and (current_time - last_time) < 1.0:
                return None
        self._last_focus_event = (event_key, current_time)

        try:
            logger.debug(f"[WatchDog] Focus changed to: '{element.Name}' ({element.ControlTypeName})")
        except Exception:
            pass
