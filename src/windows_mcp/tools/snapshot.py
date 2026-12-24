"""Snapshot and Screenshot tools — desktop state capture."""

import logging

from fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations
from windows_mcp.desktop.utils import as_bool as _as_bool
from windows_mcp.desktop.utils import as_int_list as _as_int_list
from windows_mcp.infrastructure import with_analytics
from fastmcp import Context

from windows_mcp.tools._snapshot_helpers import (
    _as_region,
    capture_desktop_state,
    build_snapshot_response,
)
from windows_mcp.desktop.screenshot_file import save_screenshot

logger = logging.getLogger(__name__)

# Populated by register(); exposed for backward-compatible test imports.
state_tool = None
screenshot_tool = None


def _as_tree_budget(value: int | str | None) -> int | None:
    """Coerce Snapshot's max_tree_elements; None keeps the configured limit."""
    if value is None:
        return None
    if isinstance(value, str) and not value.strip():
        return None
    if isinstance(value, (bool, float)):
        raise ToolError("max_tree_elements must be a positive integer")
    try:
        budget = int(value)
    except (TypeError, ValueError) as exc:
        raise ToolError("max_tree_elements must be a positive integer") from exc
    if budget < 1:
        raise ToolError("max_tree_elements must be at least 1")
    return budget


def register(mcp, *, get_desktop, get_analytics):
    global state_tool, screenshot_tool
    @mcp.tool(
        name='Snapshot',
        description="Screenshot plus the window list and interactive elements with labels and coordinates. Keywords: screenshot, screen capture, see screen, observe, inspect, UI elements. use_vision=True adds the image with annotation boxes (use_annotation=False leaves them out); use_ui_tree=False skips element extraction for speed; window (a handle, process ID, process name or title, for example window=\"vlc\") captures only that window with its open menus, also when it is covered, leaves out elements that a click cannot reach, and cannot be combined with display or region; a minimized window stays minimized and may return no image; display counts from zero; region=[left, top, right, bottom] narrows the capture and takes precedence over display (an invalid or out-of-bounds region raises an error); with display or region, a browser window is read only when it is the topmost app window there (or with use_dom=True), and other browser windows are only listed; width_reference_line and height_reference_line overlay a grid for spatial reasoning; use_dom=True returns browser page text instead of browser UI; save_path (absolute path, or a directory for a timestamped name) also writes a PNG, turns on use_vision and never overwrites an existing file; max_tree_elements sets the UI-tree element limit for this capture only (capped at 2,000, or the configured WINDOWS_MCP_MAX_TREE_ELEMENTS when higher; the next Snapshot uses the configured limit again). Use Screenshot when the image alone is enough.",
        annotations=ToolAnnotations(
            title="Snapshot",
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
        # A UI tree can pass 50,000 characters, where Claude Code saves a tool result
        # to a file instead of showing it. Element ids are only useful inline. 100,000
        # characters stays near Claude Code's default 25,000-token output cap.
        meta={"anthropic/maxResultSizeChars": 100_000},
    )
    @with_analytics(get_analytics(), "State-Tool", run_sync_in_thread=False)
    def _state_tool(
        use_vision: bool | str = False,
        use_dom: bool | str = False,
        use_annotation: bool | str = True,
        use_ui_tree: bool | str = True,
        width_reference_line: int | None = None,
        height_reference_line: int | None = None,
        display: list[int] | str | None = None,
        region: list[int] | str | None = None,
        window: int | str | None = None,
        save_path: str | None = None,
        max_tree_elements: int | str | None = None,
        ctx: Context = None,
    ):
        tree_budget = _as_tree_budget(max_tree_elements)
        try:
            capture_result = capture_desktop_state(
                get_desktop(),
                use_vision=_as_bool(use_vision, "use_vision") or bool(save_path),
                use_dom=_as_bool(use_dom, "use_dom"),
                use_annotation=_as_bool(use_annotation, "use_annotation"),
                use_ui_tree=_as_bool(use_ui_tree, "use_ui_tree"),
                width_reference_line=width_reference_line,
                height_reference_line=height_reference_line,
                display=_as_int_list(display, "display"),
                region=_as_region(region),
                tool_name="Snapshot tool",
                max_tree_elements=tree_budget,
                window=window,
            )
        except Exception as e:
            logger.warning(
                "Snapshot failed with display=%s region=%s use_vision=%s use_dom=%s",
                display,
                region,
                use_vision if 'use_vision' in locals() else None,
                use_dom if 'use_dom' in locals() else None,
                exc_info=True,
            )
            return [f'Error capturing desktop state: {str(e)}. Please try again.']

        saved_path = None
        if save_path:
            try:
                saved_path = save_screenshot(capture_result["screenshot_bytes"], save_path)
            except (OSError, ValueError) as e:
                return [f"Error saving screenshot: {e}"]

        return build_snapshot_response(
            capture_result, include_ui_details=True, saved_path=saved_path
        )

    @mcp.tool(
        name='Screenshot',
        description="Fast screenshot with cursor position and window summary, without UI tree extraction. Keywords: screenshot, screen capture, see screen, observe. window (a handle, process ID, process name or title, for example window=\"vlc\") captures only that window with its open menus, also when it is covered, and cannot be combined with display or region; a minimized window stays minimized and may return no image. display counts from zero, region is [left, top, right, bottom] and takes precedence over display, and save_path works as in Snapshot. The returned image may be downscaled and starts at the captured area's top-left corner, so scale image coordinates before clicking.",
        annotations=ToolAnnotations(
            title="Screenshot",
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "Screenshot-Tool")
    def _screenshot_tool(
        use_annotation: bool | str = False,
        width_reference_line: int | None = None,
        height_reference_line: int | None = None,
        display: list[int] | str | None = None,
        region: list[int] | str | None = None,
        window: int | str | None = None,
        save_path: str | None = None,
        ctx: Context = None,
    ):
        try:
            capture_result = capture_desktop_state(
                get_desktop(),
                use_vision=True,
                use_dom=False,
                use_annotation=_as_bool(use_annotation, "use_annotation"),
                use_ui_tree=False,
                width_reference_line=width_reference_line,
                height_reference_line=height_reference_line,
                display=_as_int_list(display, "display"),
                region=_as_region(region),
                tool_name="Screenshot tool",
                window=window,
            )
        except Exception as e:
            logger.warning(
                "Screenshot failed with display=%s region=%s",
                display,
                region,
                exc_info=True,
            )
            return [f'Error capturing screenshot: {str(e)}. Please try again.']

        saved_path = None
        if save_path:
            try:
                saved_path = save_screenshot(capture_result["screenshot_bytes"], save_path)
            except (OSError, ValueError) as e:
                return [f"Error saving screenshot: {e}"]

        return build_snapshot_response(
            capture_result,
            include_ui_details=False,
            saved_path=saved_path,
            ui_detail_note="UI Tree: Skipped for fast screenshot-only capture. Call Snapshot when you need interactive or scrollable elements.",
        )

    state_tool = _state_tool
    screenshot_tool = _screenshot_tool
