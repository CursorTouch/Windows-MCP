"""Per-tool restriction of the ``mode`` argument."""

from __future__ import annotations

import copy
from typing import Any, Callable

from fastmcp.exceptions import ToolError
from fastmcp.server.middleware import Middleware, MiddlewareContext


class ModePermissions(Middleware):
    """Allow only the configured modes of each configured tool.

    Create it after the tools are registered and before any are excluded. Tool
    names match ignoring case and modes match exactly. An invalid configuration
    raises ``ValueError`` and leaves every tool unchanged. The advertised schemas
    are narrowed as well, but only as a hint: each call is checked here.
    """

    def __init__(self, mcp: Any, allowed_modes: dict[str, list[str]]) -> None:
        tools = {
            component.name.lower(): component
            for key, component in mcp.local_provider._components.items()
            if key.startswith("tool:")
        }
        # Lowercase tool name -> (allowed modes, whether the default mode is allowed).
        self._rules: dict[str, tuple[tuple[str, ...], bool]] = {}
        narrowed: list[tuple[Any, dict[str, Any]]] = []

        for name, modes in allowed_modes.items():
            key = name.lower()
            tool = tools.get(key)
            if tool is None:
                raise ValueError(f"Unknown tool in allowed modes: {name}")
            if key in self._rules:
                raise ValueError(f"Duplicate tool in allowed modes: {name}")
            parameters = copy.deepcopy(tool.parameters)
            schema = parameters.get("properties", {}).get("mode", {})
            available = schema.get("enum")
            if not available:
                raise ValueError(f"Tool {tool.name} has no modes to restrict")
            if not modes:
                raise ValueError(f"Allowed modes for {tool.name} must not be empty")
            unknown = [mode for mode in modes if mode not in available]
            if unknown:
                raise ValueError(
                    f"Unknown modes for {tool.name}: {', '.join(map(str, unknown))}. "
                    f"Available: {', '.join(available)}"
                )

            allowed = [mode for mode in available if mode in modes]
            schema["enum"] = allowed
            default_allowed = schema.get("default") in allowed
            if not default_allowed:
                schema.pop("default", None)
                required = parameters.setdefault("required", [])
                if "mode" not in required:
                    required.append("mode")
            # Keep the enforced rule independent of the mutable discovery schema.
            self._rules[key] = (tuple(allowed), default_allowed)
            narrowed.append((tool, parameters))

        for tool, parameters in narrowed:
            tool.parameters = parameters

    async def on_call_tool(self, context: MiddlewareContext, call_next: Callable) -> Any:
        name = context.message.name
        rule = self._rules.get(name.lower())
        if rule is not None:
            allowed, default_allowed = rule
            arguments = getattr(context.message, "arguments", None)
            if arguments is None:
                arguments = {}
            if not isinstance(arguments, dict):
                permitted = False
            elif "mode" in arguments:
                permitted = arguments["mode"] in allowed
            else:
                permitted = default_allowed
            if not permitted:
                # Never quote the arguments, which can hold sensitive values.
                raise ToolError(
                    f"{name} requires a mode allowed by the server configuration: "
                    f"{', '.join(allowed)}"
                )
        return await call_next(context)
