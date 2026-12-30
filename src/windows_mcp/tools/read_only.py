"""Read-only profile: only tools and modes that observe the desktop."""

from __future__ import annotations

import copy
from typing import Any, Callable

from fastmcp.exceptions import ToolError
from fastmcp.server.middleware import Middleware, MiddlewareContext

from windows_mcp.tools.mode_permissions import ModePermissions

# Positive lists, so a new tool or mode stays unavailable until it is added here.
# ControlStatus keeps its release argument: it only hands the desktop back.
_TOOLS = frozenset(
    {"ControlStatus", "DisplayInventory", "Screenshot", "Snapshot", "Wait", "WaitFor"}
)
_MODES = {
    "Clipboard": ("get",),
    "FileSystem": ("read", "list", "search", "info"),
    "Process": ("list",),
    "Registry": ("get", "list"),
}
_CAPTURE_TOOLS = frozenset({"Screenshot", "Snapshot"})


class ReadOnlyProfile(Middleware):
    """Refuse every call that is not on the read-only list.

    Create it after any configured ``ModePermissions``, whose narrowed modes it
    narrows further, and before any tools are excluded. It removes no tools: the
    caller keeps only those in ``enabled_tools``. Calls are checked here as well.
    """

    def __init__(self, mcp: Any) -> None:
        tools = {
            component.name: component
            for key, component in mcp.local_provider._components.items()
            if key.startswith("tool:")
        }
        rules: dict[str, list[str]] = {}
        for name in _MODES.keys() & tools.keys():
            schema = tools[name].parameters.get("properties", {}).get("mode", {})
            modes = [mode for mode in schema.get("enum", ()) if mode in _MODES[name]]
            # A tool configured with only writing modes has nothing left to offer.
            if modes:
                rules[name] = modes

        self.enabled_tools = frozenset((_TOOLS & tools.keys()) | rules.keys())
        self._modes = ModePermissions(mcp, rules)

        # The unrestricted versions also advertise write operations. Keep the
        # other hints intact, including whether a tool reaches outside the host.
        for name in rules:
            tool = tools[name]
            if tool.annotations is not None:
                tool.annotations = tool.annotations.model_copy(
                    update={"read_only_hint": True, "destructive_hint": False}
                )

        for name in _CAPTURE_TOOLS & tools.keys():
            parameters = copy.deepcopy(tools[name].parameters)
            parameters.get("properties", {}).pop("save_path", None)
            tools[name].parameters = parameters

    async def on_call_tool(self, context: MiddlewareContext, call_next: Callable) -> Any:
        name = context.message.name
        # Never quote the call, which can hold sensitive values.
        if name not in self.enabled_tools:
            raise ToolError("This tool is not available in the read-only profile")
        if name in _CAPTURE_TOOLS:
            arguments = getattr(context.message, "arguments", None) or {}
            if not isinstance(arguments, dict) or arguments.get("save_path") is not None:
                raise ToolError("save_path is not available in the read-only profile")
        return await self._modes.on_call_tool(context, call_next)
