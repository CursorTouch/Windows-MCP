"""Keep an application-scoped session on explicit, existing windows."""

from copy import deepcopy
from typing import Any, Callable

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.middleware import Middleware, MiddlewareContext

_WINDOW_ACTIONS = ("switch", "resize", "minimize", "maximize", "restore")
_CAPTURE = {"Screenshot", "Snapshot"}
_OMIT = {
    "App": {"executable", "args", "cwd"},
    "Screenshot": {"save_path", "display", "region"},
    "Snapshot": {"save_path", "display", "region", "ocr", "ocr_language", "ocr_boxes"},
}


class ApplicationWindowGate(Middleware):
    """Reject global operations before desktop control. Desktop checks the resolved window."""

    async def on_call_tool(self, context: MiddlewareContext, call_next: Callable) -> Any:
        name = context.message.name
        if name == "ControlStatus":
            return await call_next(context)
        if name not in _OMIT:
            raise ToolError("This tool is unavailable in an application-scoped session")
        args = context.message.arguments or {}
        if name == "App" and args.get("mode") not in _WINDOW_ACTIONS:
            raise ToolError("App requires an existing-window action in this session")
        key = "window" if name in _CAPTURE else "name"
        if args.get(key) is None or not str(args[key]).strip():
            raise ToolError(f"{name} requires an explicit {key} in this session")
        for param in _OMIT[name]:
            if args.get(param) is not None:
                raise ToolError(f"{param} is unavailable in an application-scoped session")
        return await call_next(context)


def restrict_window_tools(mcp: FastMCP) -> None:
    """Narrow the remaining tools after normal selection and language settings."""
    mcp.instructions = (
        "Work only with existing windows of selected applications. Specify a window "
        "for each capture and a name for each App action. Use ControlStatus with "
        "release=true to hand the desktop back."
    )
    provider = mcp.local_provider
    for key, tool in list(provider._components.items()):
        if not key.startswith("tool:") or tool.name == "ControlStatus":
            continue
        if tool.name not in _OMIT:
            provider.remove_tool(tool.name)
            continue
        params = deepcopy(tool.parameters)
        properties = params["properties"]
        for field in _OMIT[tool.name]:
            properties.pop(field, None)
        required = params.setdefault("required", [])
        if tool.name == "App":
            properties["mode"] = {"type": "string", "enum": list(_WINDOW_ACTIONS)}
            required.append("mode")
            target = "name"
            tool.description = "Manage an existing window by process name, title, handle or PID."
        else:
            target = "window"
            tool.description = "Capture one window by process name, title, handle or PID. " + (
                "Includes UI elements." if tool.name == "Snapshot" else "Image only."
            )
        properties[target] = {"anyOf": [{"type": "integer"}, {"type": "string", "minLength": 1}]}
        required.append(target)
        tool.parameters = params
