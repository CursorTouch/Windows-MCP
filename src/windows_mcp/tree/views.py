from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


_ACTION_MAP: dict[str, str] = {
    "edit": "fill",
    "check box": "toggle",
    "checkbox": "toggle",
    "combo box": "select",
    "combobox": "select",
    "slider": "slide",
    "radio button": "select",
    "document": "scroll",
}


def _action_for(control_type: str) -> str:
    return _ACTION_MAP.get(control_type.lower(), "click")


def _escape_line_breaks(text: str) -> str:
    return text.replace("\r", "\\r").replace("\n", "\\n")


# Same preview length as the Clipboard tool's confirmation. The walk stores the whole
# selection, so without a cap a long one would be printed into the tree in full.
_SELECTION_PREVIEW_CHARS = 100


def _selection_preview(text: str) -> str:
    if len(text) > _SELECTION_PREVIEW_CHARS:
        text = text[:_SELECTION_PREVIEW_CHARS] + "..."
    # A selection can span lines; escape the breaks so it stays on its element's tree line.
    return _escape_line_breaks(text)


def _node_meta_str(metadata: dict[str, Any]) -> str:
    parts = []
    if metadata.get("has_focused"):
        parts.append("focused")
    if metadata.get("is_password"):
        parts.append("password")
    value = metadata.get("value")
    # Compare against None rather than testing truthiness: a slider sitting at its
    # minimum reports value 0.0, which is falsy, so a plain `if value` silently hides
    # the value of every zeroed volume/brightness/zoom control.
    if value is not None and value not in ("", "(empty)"):
        parts.append(f'value:"{value}"')
    # Range bounds are meaningless for most controls but essential for a slider -- without
    # them an agent knows the current value yet has no idea how far it can be moved.
    minimum, maximum = metadata.get("min"), metadata.get("max")
    if minimum is not None and maximum is not None:
        parts.append(f"range:{minimum}-{maximum}")
    # The walk records a text selection only when something is really selected, never a
    # bare caret. Showing it lets an agent check what Ctrl+A or a Shift+arrow selection
    # covers before typing over it; a whole-document selection reads as "all".
    selected_text = metadata.get("selected_text")
    if metadata.get("all_selected"):
        parts.append("selected:all")
    elif selected_text:
        parts.append(f'selected:"{_selection_preview(selected_text)}"')
    # The chosen radio button, tab or list/tree item; without the flag it reads exactly
    # like the options next to it.
    if metadata.get("is_selected"):
        parts.append("selected")
    toggle = metadata.get("toggle_state")
    if toggle:
        parts.append(f"toggle:{toggle}")
    state = metadata.get("expand_collapse_state")
    if state:
        parts.append(f"state:{state}")
    shortcut = metadata.get("shortcut")
    if shortcut:
        parts.append(f"shortcut:{shortcut}")
    if not parts:
        return ""
    return "  " + "  ".join(f"[{p}]" for p in parts)


def _scroll_meta_str(metadata: dict[str, Any]) -> str:
    parts = []
    if metadata.get("has_focused"):
        parts.append("focused")
    if metadata.get("vertical_scrollable"):
        pct = metadata.get("vertical_scroll_percent", 0)
        parts.append(f"v:{pct}%")
    if metadata.get("horizontal_scrollable"):
        pct = metadata.get("horizontal_scroll_percent", 0)
        parts.append(f"h:{pct}%")
    if not parts:
        return ""
    return "  " + "  ".join(f"[{p}]" for p in parts)


def _render_tree(nodes: list, meta_fn) -> str:
    windows: dict[str, list] = {}
    for node in nodes:
        windows.setdefault(node.window_name, []).append(node)

    lines = []
    for window_name, window_nodes in windows.items():
        lines.append(f'window "{window_name}"')
        for i, node in enumerate(window_nodes):
            connector = "└──" if i == len(window_nodes) - 1 else "├──"
            coords = node.center.to_string()
            ctrl = node.control_type.lower()
            name = node.name
            action = _action_for(ctrl)
            meta = meta_fn(node.metadata)
            lines.append(f'{connector} {coords} {ctrl} "{name}"  [action: {action}]{meta}')
        lines.append("")
    return "\n".join(lines).rstrip()


def _truncation_note(element_limit: int) -> str:
    return (
        f"... [truncated: reached the {element_limit}-element capture limit — "
        "some elements were not visited. Narrow the view (filter by window, scroll to "
        "the area of interest, use_dom=True for a browser page), pass a larger "
        "max_tree_elements on the next Snapshot, or raise WINDOWS_MCP_MAX_TREE_ELEMENTS "
        "for every capture.]"
    )


def _format_failed_window(handle: int, failed_windows: dict[int, str]) -> str:
    name = failed_windows.get(handle, "")
    if name:
        return f'"{_escape_line_breaks(name)}" (handle {handle})'
    return f"handle {handle}"


def format_failed_windows_list(failed_handles: list[int], failed_windows: dict[int, str]) -> str:
    count = len(failed_handles)
    noun = "window" if count == 1 else "windows"
    listed = ", ".join(_format_failed_window(h, failed_windows) for h in failed_handles)
    return f"{count} {noun} failed UI Automation capture ({listed})"


def _failed_capture_note(failed_handles: list[int], failed_windows: dict[int, str]) -> str:
    summary = format_failed_windows_list(failed_handles, failed_windows)
    return (
        f"... [incomplete: {summary} — elements from unresponsive or busy windows are "
        "omitted. Retry once the window finishes loading, raise "
        "WINDOWS_MCP_UIA_TRANSACTION_TIMEOUT_MS, or set WINDOWS_MCP_EXCLUDE_PROCESSES "
        "to skip it.]"
    )


def _time_limit_note(window: str, unread_windows: dict[int, str]) -> str:
    where = f' while reading "{_escape_line_breaks(window)}"' if window else ""
    unread = [
        _format_failed_window(h, unread_windows) for h, name in unread_windows.items() if name
    ]
    if len(unread) < len(unread_windows):
        unread.append("unlisted windows such as menus or the taskbar")
    not_read = f" Not read: {', '.join(unread)}." if unread else ""
    return (
        f"... [incomplete: time ran out{where}, so elements can be missing.{not_read} Another "
        "Snapshot would start over. Call Screenshot to see the screen without the UI tree, or "
        'bring the window you need to the front with the App tool (mode="switch"), because that '
        "one is read first. WINDOWS_MCP_EXCLUDE_PROCESSES skips a slow program, and "
        "WINDOWS_MCP_MAX_TREE_SECONDS allows more time if the client waits that long.]"
    )


def _covered_windows_note(covered_windows: dict[int, str]) -> str:
    listed = ", ".join(_format_failed_window(h, covered_windows) for h in covered_windows)
    return (
        f"... [not read: {listed} — completely hidden behind other windows. Bring a window to "
        'the front with the App tool (mode="switch") to get its elements.]'
    )


def _background_browsers_note(background_browsers: dict[int, str]) -> str:
    listed = ", ".join(_format_failed_window(h, background_browsers) for h in background_browsers)
    return (
        f"... [not read: {listed} — a browser that is not in front, because reading it would "
        "slow it down until it is restarted. To get its elements, set use_dom=True (web page "
        'only), bring it to the front with the App tool (mode="switch"), or set a region= '
        "in which it is in front.]"
    )


# ---------------------------------------------------------------------------
# Semantic tree — full parent-child hierarchy (Option B)
# ---------------------------------------------------------------------------

@dataclass
class SemanticNode:
    """A node in the semantic UI tree.

    element_type is one of:
      'desktop'     — synthetic root
      'window'      — top-level window
      'structural'  — named container (toolbar, group, pane, …)
      'interactive' — actionable element with (x,y) coords
      'scrollable'  — scrollable region with (x,y) coords
    """
    control_type: str
    element_type: str
    name: str = ""
    window_name: str = ""
    center: Optional["Center"] = None
    bounding_box: Optional["BoundingBox"] = None
    metadata: dict[str, Any] = field(default_factory=dict)
    children: list["SemanticNode"] = field(default_factory=list)
    # The interactive_nodes or scrollable_nodes entry this node stands for: its place in
    # those lists is the label the tree shows.
    element: "TreeElementNode | ScrollElementNode | None" = field(
        default=None, repr=False, compare=False
    )

    def add_child(self, child: "SemanticNode") -> None:
        self.children.append(child)


def _format_semantic_node(node: SemanticNode, label: int | None = None) -> str:
    ctrl = node.control_type.lower()
    name = node.name
    if node.element_type == "window":
        return f'window "{name}"'
    if node.element_type == "structural":
        return f'{ctrl} "{name}"'
    if node.element_type in ("interactive", "scrollable"):
        coords = node.center.to_string() if node.center else "(?)"
        action = _action_for(ctrl)
        meta = _node_meta_str(node.metadata) if node.element_type == "interactive" else _scroll_meta_str(node.metadata)
        label_str = f"[#{label}] " if label is not None else ""
        return f'{label_str}{coords} {ctrl} "{name}"  [action: {action}]{meta}'
    return f'{ctrl} "{name}"'


def _render_semantic_node(
    node: SemanticNode, lines: list[str], prefix: str, is_last: bool, labels: dict[int, int]
) -> None:
    if node.element_type == "desktop":
        lines.append("desktop")
    else:
        connector = "└── " if is_last else "├── "
        label = labels.get(id(node.element)) if node.element is not None else None
        # A name or value can span lines too (a multi-line field's text, say); escape the
        # breaks so each element keeps one tree line.
        lines.append(
            f"{prefix}{connector}{_escape_line_breaks(_format_semantic_node(node, label))}"
        )

    if not node.children:
        return

    extension = "    " if is_last else "│   "
    new_prefix = prefix + extension
    for i, child in enumerate(node.children):
        _render_semantic_node(child, lines, new_prefix, i == len(node.children) - 1, labels)


def _prune_structural(node: SemanticNode) -> bool:
    """Remove structural nodes that ended up with no children. Returns True = keep."""
    node.children = [c for c in node.children if _prune_structural(c)]
    if node.element_type == "structural" and not node.children:
        return False
    return True


def _reverse_children_order(node: SemanticNode) -> None:
    """Fix child ordering: tree_traversal visits reversed(children) so we reverse back."""
    node.children.reverse()
    for child in node.children:
        _reverse_children_order(child)


@dataclass
class TreeState:
    status: bool = True
    root_node: "TreeElementNode | None" = None
    dom_node: "ScrollElementNode | None" = None
    interactive_nodes: list["TreeElementNode"] = field(default_factory=list)
    scrollable_nodes: list["ScrollElementNode"] = field(default_factory=list)
    dom_informative_nodes: list["TextElementNode"] = field(default_factory=list)
    capture_sec: float = 0.0
    semantic_tree_root: "SemanticNode | None" = None
    truncated: bool = False
    element_limit: int = 0
    # The capture ended at its deadline. The window is the one it was reading, or empty if it
    # was between two windows. The unread windows are those it didn't get to, with an empty
    # title if Snapshot doesn't list them.
    timed_out: bool = False
    timed_out_window: str = ""
    unread_windows: dict[int, str] = field(default_factory=dict)
    failed_handles: list[int] = field(default_factory=list)
    failed_windows: dict[int, str] = field(default_factory=dict)
    covered_windows: dict[int, str] = field(default_factory=dict)
    background_browsers: dict[int, str] = field(default_factory=dict)

    def _capture_notes(self) -> list[str]:
        notes: list[str] = []
        if self.covered_windows:
            notes.append(_covered_windows_note(self.covered_windows))
        if self.background_browsers:
            notes.append(_background_browsers_note(self.background_browsers))
        if self.truncated:
            notes.append(_truncation_note(self.element_limit))
        if self.timed_out:
            notes.append(_time_limit_note(self.timed_out_window, self.unread_windows))
        if self.failed_handles:
            notes.append(_failed_capture_note(self.failed_handles, self.failed_windows))
        return notes

    def semantic_tree_to_string(self) -> str:
        notes = self._capture_notes()
        if not self.semantic_tree_root:
            text = "No elements"
        else:
            # Label N is interactive_nodes[N], and the scrollable nodes are numbered on after
            # them (Desktop.get_coordinates_from_label); the annotated screenshot draws the
            # same numbers on the interactive nodes. The tree lists elements in another order.
            elements = [*self.interactive_nodes, *self.scrollable_nodes]
            labels = {id(element): label for label, element in enumerate(elements)}
            lines: list[str] = []
            _render_semantic_node(self.semantic_tree_root, lines, "", is_last=True, labels=labels)
            text = "\n".join(lines)
        if notes:
            text += "\n\n" + "\n\n".join(notes)
        return text

    def interactive_elements_to_string(self) -> str:
        if not self.interactive_nodes:
            return "No interactive elements"
        text = _render_tree(self.interactive_nodes, _node_meta_str)
        notes = self._capture_notes()
        if notes:
            text += "\n\n" + "\n\n".join(notes)
        return text

    def scrollable_elements_to_string(self) -> str:
        if not self.scrollable_nodes:
            return "No scrollable elements"
        text = _render_tree(self.scrollable_nodes, _scroll_meta_str)
        notes = self._capture_notes()
        if notes:
            text += "\n\n" + "\n\n".join(notes)
        return text


@dataclass
class BoundingBox:
    left: int
    top: int
    right: int
    bottom: int
    width: int
    height: int

    @classmethod
    def from_bounding_rectangle(cls, bounding_rectangle: Any) -> "BoundingBox":
        return cls(
            left=bounding_rectangle.left,
            top=bounding_rectangle.top,
            right=bounding_rectangle.right,
            bottom=bounding_rectangle.bottom,
            width=bounding_rectangle.width(),
            height=bounding_rectangle.height(),
        )

    def get_center(self) -> "Center":
        return Center(x=self.left + self.width // 2, y=self.top + self.height // 2)

    def xywh_to_string(self):
        return f"({self.left},{self.top},{self.width},{self.height})"

    def xyxy_to_string(self):
        x1, y1, x2, y2 = self.convert_xywh_to_xyxy()
        return f"({x1},{y1},{x2},{y2})"

    def convert_xywh_to_xyxy(self) -> tuple[int, int, int, int]:
        x1, y1 = self.left, self.top
        x2, y2 = self.left + self.width, self.top + self.height
        return x1, y1, x2, y2


@dataclass
class Center:
    x: int
    y: int

    def to_string(self) -> str:
        return f"({self.x},{self.y})"


@dataclass
class TreeElementNode:
    bounding_box: BoundingBox
    center: Center
    name: str = ""
    control_type: str = ""
    window_name: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def update_from_node(self, node: "TreeElementNode"):
        self.name = node.name
        self.control_type = node.control_type
        self.window_name = node.window_name
        self.bounding_box = node.bounding_box
        self.center = node.center
        self.metadata = node.metadata


@dataclass
class ScrollElementNode:
    name: str
    control_type: str
    window_name: str
    bounding_box: BoundingBox
    center: Center
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class TextElementNode:
    text: str
    bounding_box: BoundingBox | None = None


ElementNode = TreeElementNode | ScrollElementNode | TextElementNode
