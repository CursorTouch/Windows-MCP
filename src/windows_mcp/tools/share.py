"""Share tool — SMB shares and network drive mappings."""

from __future__ import annotations

import logging

from fastmcp import Context
from fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations
from windows_mcp.desktop.utils import as_bool
from windows_mcp.infrastructure import with_analytics

from windows_mcp.share import service
from windows_mcp.share.api import ShareError

logger = logging.getLogger(__name__)


def register(mcp, *, get_desktop, get_analytics):
    @mcp.tool(
        name="Share",
        description="Manage SMB shares and network drives. Modes: list, info, add, modify, delete (local shares, administrator), mappings (connected and remembered), mount and unmount an SMB UNC or WebDAV URL to a drive letter. Mounts belong to the logon session; WebDAV needs the WebClient service.",
        annotations=ToolAnnotations(
            title="Share",
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=True,
        ),
    )
    @with_analytics(get_analytics(), "Share-Tool")
    def share_tool(
        mode: str = "list",
        name: str = "",
        path: str = "",
        remark: str | None = None,
        max_users: int = 0,
        drive: str = "",
        remote: str = "",
        user: str = "",
        password: str = "",
        persistent: bool | str = False,
        ctx: Context = None,
    ) -> str:
        try:
            return service.run(
                mode=mode,
                name=name,
                path=path,
                remark=remark,
                max_users=max_users,
                drive=drive,
                remote=remote,
                user=user,
                password=password,
                persistent=as_bool(persistent, "persistent"),
            )
        except ShareError as exc:
            raise ToolError(str(exc)) from exc
        except ValueError as exc:
            raise ToolError(str(exc)) from exc
        except OSError as exc:  # pragma: no cover - only when netapi32 is unavailable
            logger.warning("Share support unavailable", exc_info=True)
            raise ToolError(f"Share support is unavailable on this system: {exc}") from exc
