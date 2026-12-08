"""VANATOR-internal read-only tools that tell VANATOR's permission checkpoint what an action
would touch. VANATOR calls them itself before asking the user; it never offers them to agents.
"""

from typing import Any

from mcp.types import ToolAnnotations
from fastmcp import Context
import win32con
import win32gui

from windows_mcp.infrastructure import with_analytics
from windows_mcp.tools.input import _as_loc, _as_point, _resolve_label
from windows_mcp.tree.service import _window_process_name
import windows_mcp.uia as uia

# Element names can hold document text; the checkpoint needs only a prefix for wording rules.
_NAME_LIMIT = 200

RESOLVE_APP_DESCRIPTION = (
    "VANATOR internal. Resolve a Start Menu name exactly (case-insensitive) without launching it. "
    "Returns exact {name, app_id, executable} or null, ambiguous (the name maps to several apps), "
    "and closest (the fuzzy match a plain launch would pick)."
)

RESOLVE_TARGET_DESCRIPTION = (
    "VANATOR internal. Describe what an action would touch without acting: the foreground "
    "window, the element and window under each point (labels resolve through the last Snapshot, "
    "as the input tools do), and the window a window_name would match."
)


def _window_info(handle: int) -> dict[str, Any] | None:
    if not handle:
        return None
    try:
        title = win32gui.GetWindowText(handle)
    except Exception:
        title = ""
    return {"process": _window_process_name(handle), "title": title, "handle": int(handle)}


def _describe_point(desktop: Any, x: int, y: int) -> dict[str, Any]:
    root = 0
    try:
        root = win32gui.GetAncestor(win32gui.WindowFromPoint((x, y)), win32con.GA_ROOT)
    except Exception:
        pass
    window = _window_info(root) or {"process": None, "title": None}
    element_name = None
    control_type = None
    is_password = False
    try:
        control = uia.ControlFromPoint(x, y)
    except Exception:
        control = None
    if control is not None:
        try:
            element_name = (control.Name or "")[:_NAME_LIMIT]
        except Exception:
            pass
        try:
            control_type = control.ControlTypeName
        except Exception:
            pass
        is_password = bool(desktop._is_password(control))
    return {
        "loc": [x, y],
        "process": window["process"],
        "window_title": window["title"],
        "element_name": element_name,
        "control_type": control_type,
        "is_password": is_password,
    }


def resolve_target(
    desktop: Any,
    loc: list[int] | str | None = None,
    label: int | None = None,
    locs: list[list[int]] | str | None = None,
    labels: list[int] | str | None = None,
    window_name: str | None = None,
) -> dict[str, Any]:
    points: list[list[int]] = []
    if label is not None:
        points.append(_resolve_label(desktop, label))
    elif (single := _as_loc(loc)) is not None:
        points.append(_as_point(single, "loc"))
    for value in _as_loc(labels) or []:
        points.append(_resolve_label(desktop, int(value)))
    for index, value in enumerate(_as_loc(locs) or []):
        points.append(_as_point(value, f"locs[{index}]"))

    window = None
    if window_name is not None:
        found, _ = desktop._find_window_by_name(window_name, refresh_state=True)
        if found is not None:
            window = {
                "title": found.name,
                "process": _window_process_name(found.handle),
                "handle": int(found.handle),
            }

    return {
        "foreground": _window_info(win32gui.GetForegroundWindow()),
        "points": [_describe_point(desktop, int(x), int(y)) for x, y in points],
        "window": window,
    }


def register(mcp, *, get_desktop, get_analytics):
    @mcp.tool(
        name="VanatorResolveApp",
        description=RESOLVE_APP_DESCRIPTION,
        annotations=ToolAnnotations(
            title="VanatorResolveApp",
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "VanatorResolveApp-Tool", run_sync_in_thread=False)
    def resolve_app_tool(name: str, ctx: Context = None) -> dict:
        if not name.strip():
            raise ValueError("name must not be empty")
        return get_desktop().resolve_start_menu_app(name)

    @mcp.tool(
        name="VanatorResolveTarget",
        description=RESOLVE_TARGET_DESCRIPTION,
        annotations=ToolAnnotations(
            title="VanatorResolveTarget",
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "VanatorResolveTarget-Tool", run_sync_in_thread=False)
    def resolve_target_tool(
        loc: list[int] | str | None = None,
        label: int | None = None,
        locs: list[list[int]] | str | None = None,
        labels: list[int] | str | None = None,
        window_name: str | None = None,
        ctx: Context = None,
    ) -> dict:
        return resolve_target(get_desktop(), loc, label, locs, labels, window_name)
