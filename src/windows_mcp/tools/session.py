"""Session tool — lock the workstation and minimize all windows."""

from __future__ import annotations

import logging
from typing import Literal

from fastmcp import Context
from fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations
from windows_mcp.infrastructure import with_analytics

from windows_mcp.session import service
from windows_mcp.session.api import SessionError

logger = logging.getLogger(__name__)

DESCRIPTION = (
    "Control the interactive Windows session. Modes: status reports the session id, user, "
    "connection state and input desktop; lock locks the workstation, which then needs the "
    "user's password to unlock; minimize_all minimizes every open window like Show desktop. "
    "status is read-only; lock and minimize_all change the desktop."
)


def register(mcp, *, get_desktop, get_analytics):
    @mcp.tool(
        name="Session",
        description=DESCRIPTION,
        annotations=ToolAnnotations(
            title="Session",
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "Session-Tool")
    def session_tool(
        mode: Literal["status", "lock", "minimize_all"] = "status", ctx: Context = None
    ) -> str:
        try:
            return service.run(mode=mode)
        except SessionError as exc:
            raise ToolError(str(exc)) from exc
        except ValueError as exc:
            raise ToolError(str(exc)) from exc
        except OSError as exc:  # pragma: no cover - only when the APIs are unavailable
            logger.warning("Session support unavailable", exc_info=True)
            raise ToolError(f"Session support is unavailable on this system: {exc}") from exc
