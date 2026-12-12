"""Service tool — Windows service control."""

from __future__ import annotations

import logging

from fastmcp import Context
from fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations
from windows_mcp.infrastructure import with_analytics

from windows_mcp.service import service
from windows_mcp.service.api import ServiceError

logger = logging.getLogger(__name__)


def register(mcp, *, get_desktop, get_analytics):
    @mcp.tool(
        name="Service",
        description="Manage Windows services. Modes: list (name, display name and state; filter and state narrow it), info (start type, binary, account, dependencies, description, pid), start, stop, restart, pause and resume, set (start type, display name, description), install (binary path, start type, account) and uninstall. Writing modes need the admin endpoint. A disabled service cannot start until set makes it demand or auto.",
        annotations=ToolAnnotations(
            title="Service",
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "Service-Tool")
    def service_tool(
        mode: str = "list",
        name: str = "",
        filter: str = "",
        state: str = "all",
        max: int = 100,
        binary_path: str = "",
        display_name: str = "",
        start_type: str = "",
        account: str = "",
        password: str = "",
        description: str = "",
        ctx: Context = None,
    ) -> str:
        try:
            return service.run(
                mode=mode,
                name=name,
                filter_text=filter,
                state=state,
                limit=max,
                binary_path=binary_path,
                display_name=display_name,
                start_type=start_type,
                account=account,
                password=password,
                description=description,
            )
        except ServiceError as exc:
            raise ToolError(str(exc)) from exc
        except ValueError as exc:
            raise ToolError(str(exc)) from exc
        except OSError as exc:  # pragma: no cover - only when advapi32 is unavailable
            logger.warning("Service support unavailable", exc_info=True)
            raise ToolError(f"Service support is unavailable on this system: {exc}") from exc
