"""Input tools — Click, Type, Scroll, Move, Shortcut, Wait, WaitFor."""

import json
import math
import re
import time
from collections.abc import Callable, Iterator
from typing import Annotated, Any, Literal

from mcp.types import ToolAnnotations
from windows_mcp.desktop.utils import (
    as_bool as _as_bool,
    normalize_text,
    normalize_window_title,
    remove_private_use_chars,
    repair_surrogates,
)
from windows_mcp.infrastructure import with_analytics
from windows_mcp.tree.host_process import host_exclusion_enabled
from windows_mcp.tree.views import ScrollElementNode, format_failed_windows_list
from fastmcp import Context
from pydantic import Field


WaitForCondition = Literal[
    "text_exists",
    "active_window",
    "window_exists",
    "window_closed",
    "element_exists",
    "element_enabled",
    "focused_element",
]

# Conditions answered from the titles of the visible top-level windows alone,
# without capturing the UI tree.
_WINDOW_TITLE_CONDITIONS = {"window_exists", "window_closed"}


def _resolve_label(desktop: Any, label: int) -> list[int]:
    """Resolve a UI element label to screen coordinates."""
    if desktop.desktop_state is None:
        raise ValueError("Desktop state is empty. Please call Snapshot first.")
    try:
        return list(desktop.get_coordinates_from_label(label))
    except Exception as e:
        raise ValueError(f"Failed to find element with label {label}: {e}")


def _validate_finite_number(value: object, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")


def _as_loc(value: list | str | None) -> list | None:
    """Coerce a JSON-stringified list back to a list.

    Claude Desktop strips anyOf schemas and the model serializes lists as
    strings (e.g. '[100, 200]'). Parsing here keeps the tools working.
    """
    if value is None or isinstance(value, list):
        return value
    return json.loads(value)


# One optional leading sign followed by decimal digits — exactly what int()
# accepts. `.lstrip("+-").isdigit()` used to strip *any* run of signs, so
# "+-5"/"--5" passed the check and then int() raised a confusing low-level
# error instead of the intended message; `.isdigit()` also accepts digits
# int() rejects (e.g. the superscript "²").
_SIGNED_INT_RE = re.compile(r"^[+-]?\d+$")


def _as_point(value: object, name: str) -> list[int]:
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f"{name} must be a list of exactly 2 integers [x, y]")
    parsed = []
    for item in value:
        if isinstance(item, bool):
            raise ValueError(f"{name} must contain integers, not booleans")
        if isinstance(item, int):
            parsed.append(item)
            continue
        if isinstance(item, str):
            stripped = item.strip()
            if _SIGNED_INT_RE.match(stripped):
                parsed.append(int(stripped))
                continue
        raise ValueError(f"{name} must contain exactly 2 integers")
    return parsed


def _text_matches(value: object | None, expected: str | None) -> bool:
    if expected is None:
        return True
    if value is None:
        return False
    wanted = normalize_text(expected)
    if not wanted.strip():
        # Only whitespace or characters that normalize_text drops, such as one icon.
        return expected in str(value)
    return wanted in normalize_text(str(value))


def _metadata_text_matches(metadata: dict[str, object], expected: str | None) -> bool:
    return any(_text_matches(value, expected) for value in metadata.values())


# The metadata of a node that is text. The rest is its state (focus, toggle, scroll
# position, slider range), where a wait for "off" or "100" found a match.
_TEXT_METADATA = ("value", "selected_text", "selection", "help_text", "shortcut", "url")


def _iter_node_text(node: Any) -> Iterator[object]:
    """Yield the text of a node, without its control type and state."""
    # The tree names a scroll area without a name after its type, such as "Pane" or "List".
    unnamed = (
        isinstance(node, ScrollElementNode) and node.name.casefold() == node.control_type.casefold()
    )
    if not unnamed:
        yield node.name
    metadata = getattr(node, "metadata", {})
    for key in _TEXT_METADATA:
        value = metadata.get(key)
        # The tree writes "(empty)" for a field without text.
        if value is not None and value != "(empty)":
            yield value


def _iter_nodes(desktop_state: Any) -> Iterator[Any]:
    tree_state = getattr(desktop_state, "tree_state", None)
    if tree_state is None:
        return
    yield from getattr(tree_state, "interactive_nodes", [])
    yield from getattr(tree_state, "scrollable_nodes", [])


def _iter_text_sources(desktop_state: Any, window_name: str | None = None) -> Iterator[object]:
    """Yield the strings a text_exists condition may match.

    With window_name, the search is scoped to that window: its title and the nodes
    it owns. Without it, every title and node is a source, as before. The scope
    matters because the default tree walk only covers the focused window, so a
    text_exists aimed at a background window could not otherwise match its nodes.
    """
    active_window = getattr(desktop_state, "active_window", None)
    windows = [
        window
        for window in [active_window, *getattr(desktop_state, "windows", [])]
        if window is not None
    ]
    matching_windows = [
        window
        for window in windows
        if window_name is None or _window_name_matches(window.name, window_name)
    ]

    for window in matching_windows:
        yield window.name

    tree_state = getattr(desktop_state, "tree_state", None)
    if tree_state is None:
        return

    for node in _iter_nodes(desktop_state):
        if window_name is not None and not _window_name_matches(
            getattr(node, "window_name", ""), window_name
        ):
            continue
        yield from _iter_node_text(node)
        yield node.window_name

    # The tree capture walked the matching windows (get_state scopes it to
    # tree_window_name), so the DOM belongs to one of them. A scope that matched
    # no window must not be satisfied by the default walk's browser page text.
    if window_name is not None and not matching_windows:
        return
    for node in getattr(tree_state, "dom_informative_nodes", []):
        yield getattr(node, "text", "")


def _window_name_matches(actual: object | None, expected: str | None) -> bool:
    if expected is None:
        return True
    if actual is None:
        return False
    return normalize_window_title(expected) in normalize_window_title(str(actual))


def _node_matches(node: Any, text: str | None, window_name: str | None) -> bool:
    metadata: dict[str, object] = getattr(node, "metadata", {})
    return (
        _text_matches(getattr(node, "name", ""), text)
        or _text_matches(getattr(node, "control_type", ""), text)
        or _metadata_text_matches(metadata, text)
    ) and _window_name_matches(getattr(node, "window_name", ""), window_name)


def _matches_wait_condition(
    desktop_state: Any,
    condition: WaitForCondition,
    text: str | None,
    window_name: str | None,
) -> tuple[bool, str]:
    if condition == "text_exists":
        for source in _iter_text_sources(desktop_state, window_name):
            if _text_matches(source, text):
                return True, f"text {text!r} appeared"
        return False, f"text {text!r} was absent"

    if condition == "active_window":
        expected = window_name or text
        active_window = getattr(desktop_state, "active_window", None)
        if active_window is None and getattr(desktop_state, "active_window_is_host", False) is True:
            return False, (
                "active window was not listed: it belongs to the program that launched this server"
            )
        active_name = active_window.name if active_window else ""
        if _window_name_matches(active_name, expected):
            return True, f"active window matched {active_name!r}"
        return False, f"active window was {active_name!r}"

    if condition in {"element_exists", "element_enabled"}:
        for node in _iter_nodes(desktop_state):
            if _node_matches(node, text, window_name):
                return True, f"element matched {getattr(node, 'name', '')!r}"
        return False, "matching element was absent"

    if condition == "focused_element":
        for node in _iter_nodes(desktop_state):
            metadata = getattr(node, "metadata", {})
            if metadata.get("has_focused") and _node_matches(node, text, window_name):
                return True, f"focused element matched {getattr(node, 'name', '')!r}"
        return False, "matching focused element was absent"

    raise ValueError(f"Unsupported WaitFor condition: {condition}")


def _matches_window_title_condition(
    titles: list[str], condition: WaitForCondition, expected: str
) -> tuple[bool, str]:
    matching = [title for title in titles if _window_name_matches(title, expected)]
    # The title list leaves these windows out, so the answer must not deny them.
    host_note = (
        " (the windows of the program that launched this server are not checked)"
        if host_exclusion_enabled()
        else ""
    )
    if condition == "window_exists":
        if matching:
            return True, f"window {matching[0]!r} is open"
        return False, f"no window titled {expected!r} was open{host_note}"
    if not matching:
        return True, f"no window titled {expected!r} is open{host_note}"
    return False, f"window {matching[0]!r} was still open"


def _validate_wait_for_args(
    condition: str,
    text: str | None,
    window_name: str | None,
    timeout: float,
    interval: float,
) -> WaitForCondition:
    _validate_finite_number(timeout, "timeout")
    _validate_finite_number(interval, "interval")

    normalized = condition.strip().lower().replace("-", "_")
    aliases = {
        "text": "text_exists",
        "window": "active_window",
        "window_open": "window_exists",
        "window_gone": "window_closed",
        "element": "element_exists",
        "enabled": "element_enabled",
        "focused": "focused_element",
    }
    normalized = aliases.get(normalized, normalized)
    valid_conditions = {
        "text_exists",
        "active_window",
        "window_exists",
        "window_closed",
        "element_exists",
        "element_enabled",
        "focused_element",
    }
    if normalized not in valid_conditions:
        raise ValueError(
            "condition must be one of: text_exists, active_window, window_exists, "
            "window_closed, element_exists, element_enabled, focused_element"
        )

    if timeout <= 0 or timeout > 120:
        raise ValueError("timeout must be greater than 0 and at most 120 seconds")
    if interval <= 0 or interval > 5:
        raise ValueError("interval must be greater than 0 and at most 5 seconds")

    if normalized == "text_exists" and not text:
        raise ValueError("text is required when condition is text_exists")
    if normalized == "active_window" and not (text or window_name):
        raise ValueError("text or window_name is required when condition is active_window")
    if normalized in _WINDOW_TITLE_CONDITIONS and not (text or window_name):
        raise ValueError(f"text or window_name is required when condition is {normalized}")
    if normalized in {"element_exists", "element_enabled"} and not (text or window_name):
        raise ValueError(
            "text or window_name is required when condition is element_exists or element_enabled"
        )

    return normalized


def register(
    mcp: Any,
    *,
    get_desktop: Callable[[], Any],
    get_analytics: Callable[[], Any],
) -> None:
    @mcp.tool(
        name="Click",
        description=(
            "Performs mouse clicks at specified coordinates [x, y] or passing a UI element's label/id. "
            "Supports button types: 'left' for selection/activation, 'right' for context menus, 'middle'. "
            "Supports clicks: 0=hover only (no click), 1=single click (select/focus), 2=double click (open/activate). "
            "Provide either loc or label."
        ),
        annotations=ToolAnnotations(
            title="Click",
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "Click-Tool", run_sync_in_thread=False)
    def click_tool(
        loc: list[int] | str | None = None,
        label: int | None = None,
        button: Literal["left", "right", "middle"] = "left",
        clicks: int = 1,
        ctx: Context = None,
    ) -> str:
        desktop = get_desktop()
        loc = _as_loc(loc)
        if loc is None and label is None:
            raise ValueError("Either loc or label must be provided.")
        # For a negative count Desktop.click() made one left click, or no right or
        # middle click, and the reply began with "None".
        if clicks < 0:
            raise ValueError("clicks must be 0 or more")
        if label is not None:
            loc = _resolve_label(desktop, label)
        if len(loc) != 2:
            raise ValueError("Location must be a list of exactly 2 integers [x, y]")
        x, y = loc[0], loc[1]
        warning = desktop.click(loc=loc, button=button, clicks=clicks)
        num_clicks = {0: "Hover", 1: "Single", 2: "Double", 3: "Triple"}
        answer = f"{num_clicks.get(clicks, f'{clicks}x')} {button} clicked at ({x},{y})."
        # A click at a disabled window is dropped by Windows, so say what blocked it.
        return f"{answer} {warning}" if warning else answer

    @mcp.tool(
        name="Type",
        description="Types text at specified coordinates [x, y] or passing a UI element's label/id. Set clear=True to clear existing text first (Home, Shift+End, Backspace; never Ctrl+A, which many apps treat as 'mark every record'), False to append. The answer says how the field was cleared and what it reads back when the field exposes its text, and warns when focus moved away while typing (e.g. a message box took the keystrokes). If the field reads back without the typed text (wrong characters or nothing arrived), Type fails with an error and does not press Enter. Set press_enter=True to submit after typing. Set caret_position to 'start' or 'end' to type at the beginning or end of the field (Home/End; Ctrl+Home/Ctrl+End when the clicked field is a document or a native multi-line edit box, so the whole text rather than the clicked line), or 'idle' (default) to type where the click put the caret. Provide either loc or label. clear and press_enter accept only true or false. An empty text types nothing, so combine it with clear=True to just empty a field.",
        annotations=ToolAnnotations(
            title="Type",
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "Type-Tool", run_sync_in_thread=False)
    def type_tool(
        text: str,
        loc: list[int] | str | None = None,
        label: int | None = None,
        clear: bool | str = False,
        caret_position: Literal["start", "idle", "end"] = "idle",
        press_enter: bool | str = False,
        ctx: Context = None,
    ) -> str:
        desktop = get_desktop()
        loc = _as_loc(loc)
        clear = _as_bool(clear, "clear")
        press_enter = _as_bool(press_enter, "press_enter")
        if loc is None and label is None:
            raise ValueError("Either loc or label must be provided.")
        if label is not None:
            loc = _resolve_label(desktop, label)
        if len(loc) != 2:
            raise ValueError("Location must be a list of exactly 2 integers [x, y]")
        x, y = loc[0], loc[1]
        note = desktop.type(
            loc=loc,
            text=text,
            caret_position=caret_position,
            clear=clear,
            press_enter=press_enter,
        )
        result = f"Typed {text} at ({x},{y})."
        return f"{result} {note}" if isinstance(note, str) and note else result

    @mcp.tool(
        name="Scroll",
        description="Scrolls at coordinates [x, y], a UI element's label/id, or current mouse position if loc=None. Type: vertical (default) or horizontal. Direction: up/down for vertical, left/right for horizontal. wheel_times controls amount (1 wheel ≈ 3-5 lines). Use for navigating long content, lists, and web pages.",
        annotations=ToolAnnotations(
            title="Scroll",
            readOnlyHint=False,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "Scroll-Tool", run_sync_in_thread=False)
    def scroll_tool(
        loc: list[int] | str | None = None,
        label: int | None = None,
        type: Literal["horizontal", "vertical"] = "vertical",
        direction: Literal["up", "down", "left", "right"] = "down",
        wheel_times: int = 1,
        ctx: Context = None,
    ) -> str:
        desktop = get_desktop()
        loc = _as_loc(loc)
        if label is not None:
            loc = _resolve_label(desktop, label)
        if loc and len(loc) != 2:
            raise ValueError("Location must be a list of exactly 2 integers [x, y]")
        desktop.scroll(loc, type, direction, wheel_times)
        # The conditional used to cover the whole message, so a scroll at the
        # mouse position (loc=None) answered with an empty string.
        where = f"({loc[0]},{loc[1]})" if loc else "the current mouse position"
        return f"Scrolled {type} {direction} by {wheel_times} wheel times at {where}."

    @mcp.tool(
        name="Move",
        description=(
            "Moves mouse cursor to coordinates [x, y] or passing a UI element's label/id. "
            "Set drag=True to perform a drag-and-drop operation from the current mouse position "
            "to the target coordinates, or provide from_loc=[x, y] to make the drag explicit-start "
            "and atomic in one tool call. Optional duration controls bounded intermediate movement. "
            "Default (drag=False) is a simple cursor move (hover). "
            "Drag uses synthesized mouse input, which XAML shell surfaces such as Start menu "
            "tiles and pinned taskbar buttons ignore: there the drag does nothing even though "
            "the call succeeds, so use their context-menu commands (for example Move to front) "
            "instead and check the result with a Screenshot. "
            "Provide either loc or label."
        ),
        annotations=ToolAnnotations(
            title="Move",
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "Move-Tool", run_sync_in_thread=False)
    def move_tool(
        loc: list[int] | str | None = None,
        label: int | None = None,
        drag: bool | str = False,
        from_loc: list[int] | str | None = None,
        duration: float | int | str | None = None,
        ctx: Context = None,
    ) -> str:
        desktop = get_desktop()
        loc = _as_loc(loc)
        from_loc = _as_loc(from_loc)
        drag = _as_bool(drag, "drag")
        if loc is None and label is None:
            raise ValueError("Either loc or label must be provided.")
        if label is not None:
            loc = _resolve_label(desktop, label)
        if not isinstance(loc, list) or len(loc) != 2:
            raise ValueError("loc must be a list of exactly 2 integers [x, y]")
        if from_loc is not None and (not isinstance(from_loc, list) or len(from_loc) != 2):
            raise ValueError("from_loc must be a list of exactly 2 integers [x, y]")
        has_drag_only_options = any(
            value is not None
            for value in (
                from_loc,
                duration,
            )
        )
        if has_drag_only_options and not drag:
            raise ValueError("from_loc and duration require drag=True")
        if drag:
            loc = _as_point(loc, "loc")
            if from_loc is not None:
                from_loc = _as_point(from_loc, "from_loc")
        x, y = loc[0], loc[1]
        if drag:
            result = desktop.drag(
                loc,
                from_loc=from_loc,
                duration=duration,
            )
            start_x, start_y = result["start"]
            effective_duration = result["duration"]
            if effective_duration is None:
                return f"Dragged from ({start_x},{start_y}) to ({x},{y})."
            return (
                f"Dragged from ({start_x},{start_y}) to ({x},{y}) "
                f"over {effective_duration:.3f} seconds."
            )
        else:
            desktop.move(loc)
            return f"Moved the mouse pointer to ({x},{y})."

    @mcp.tool(
        name="Shortcut",
        description='Executes keyboard shortcuts using key combinations separated by +. Examples: "ctrl+c" (copy), "ctrl+v" (paste), "alt+tab" (switch apps), "win+r" (Run dialog), "win" (Start menu), "ctrl+shift+esc" (Task Manager). Use for quick actions and system commands.',
        annotations=ToolAnnotations(
            title="Shortcut",
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "Shortcut-Tool")
    def shortcut_tool(shortcut: str, ctx: Context = None):
        get_desktop().shortcut(shortcut)
        return f"Pressed {shortcut}."

    @mcp.tool(
        name="Wait",
        description="Pauses execution for a non-negative duration in seconds, including fractional seconds. Use when waiting for: applications to launch/load, UI animations to complete, page content to render, dialogs to appear, or between rapid actions. Helps ensure UI is ready before next interaction.",
        annotations=ToolAnnotations(
            title="Wait",
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "Wait-Tool")
    def wait_tool(
        duration: Annotated[float, Field(ge=0, allow_inf_nan=False)], ctx: Context = None
    ) -> str:
        time.sleep(duration)
        seconds = str(duration).removesuffix(".0")
        return f"Waited for {seconds} seconds."

    @mcp.tool(
        name="WaitFor",
        description=(
            "Waits until a UI condition is satisfied, polling the Windows accessibility tree "
            "inside the tool to avoid repeated Snapshot calls. Conditions: text_exists, "
            "active_window, window_exists, window_closed, element_exists, element_enabled, "
            "focused_element. window_exists and window_closed match the title of any visible "
            "top-level window, dialogs and message boxes included, so window_closed confirms "
            "that a dialog went away after OK. Provide text and/or window_name depending on "
            "the condition. Set use_dom=True for browser DOM text."
        ),
        annotations=ToolAnnotations(
            title="WaitFor",
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "WaitFor-Tool", run_sync_in_thread=False)
    def wait_for_tool(
        condition: str,
        text: str | None = None,
        window_name: str | None = None,
        timeout: float = 10.0,
        interval: float = 0.25,
        use_dom: bool | str = False,
        ctx: Context = None,
    ) -> str:
        normalized = _validate_wait_for_args(
            condition=condition,
            text=text,
            window_name=window_name,
            timeout=timeout,
            interval=interval,
        )
        desktop = get_desktop()
        use_dom_bool = _as_bool(use_dom, "use_dom")
        started_at = time.monotonic()
        deadline = started_at + timeout
        attempts = 0
        last_detail = "condition was not evaluated"
        # The window-title conditions capture no tree, so a timeout has no failed windows to name.
        desktop_state = None

        while True:
            attempts += 1
            if normalized in _WINDOW_TITLE_CONDITIONS:
                matched, last_detail = _matches_window_title_condition(
                    desktop.visible_window_titles(), normalized, window_name or text
                )
            else:
                scope_window_name = None
                if window_name and normalized in {
                    "text_exists",
                    "element_exists",
                    "element_enabled",
                    "focused_element",
                }:
                    scope_window_name = window_name
                desktop_state = desktop.get_state(
                    use_vision=False,
                    use_dom=use_dom_bool,
                    use_ui_tree=True,
                    use_annotation=False,
                    walk_tree=normalized != "active_window",
                    tree_deadline=deadline,
                    tree_window_name=scope_window_name,
                )
                matched, last_detail = _matches_wait_condition(
                    desktop_state=desktop_state,
                    condition=normalized,
                    text=text,
                    window_name=window_name,
                )
            if matched:
                elapsed = time.monotonic() - started_at
                return (
                    f"WaitFor condition '{normalized}' satisfied after "
                    f"{elapsed:.2f}s and {attempts} attempt(s): {last_detail}."
                )

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                tree_state = getattr(desktop_state, "tree_state", None)
                if getattr(tree_state, "timed_out", False):
                    window = tree_state.timed_out_window
                    in_window = f" in window {window!r}" if window else ""
                    last_detail += (
                        " in the part of the UI that the last capture could read before time "
                        f"ran out{in_window}; try a longer timeout"
                    )
                failed_handles = getattr(tree_state, "failed_handles", None) or []
                failed_suffix = ""
                if failed_handles:
                    failed_windows = getattr(tree_state, "failed_windows", None) or {}
                    summary = format_failed_windows_list(failed_handles, failed_windows)
                    failed_suffix = f" ({repair_surrogates(remove_private_use_chars(summary))})"
                raise TimeoutError(
                    f"Timed out after {timeout:.2f}s waiting for '{normalized}': "
                    f"{last_detail}{failed_suffix}."
                )
            time.sleep(min(interval, remaining))
