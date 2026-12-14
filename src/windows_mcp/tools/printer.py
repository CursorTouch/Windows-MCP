"""Printer tool — printers, drivers, ports and queues."""

from __future__ import annotations

import logging

from fastmcp import Context
from fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations
from windows_mcp.infrastructure import with_analytics

from windows_mcp.printer import service
from windows_mcp.printer.api import PrinterError

logger = logging.getLogger(__name__)


def register(mcp, *, get_desktop, get_analytics):
    @mcp.tool(
        name="Printer",
        description="Manage printers and queues. Modes: list, info, add, modify, delete, default, drivers, ports, jobs, and job to cancel, pause, resume or restart one by id. Writes need administrator rights and exact names. Status is decoded; driver installation is not supported.",
        annotations=ToolAnnotations(
            title="Printer",
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=False,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "Printer-Tool")
    def printer_tool(
        mode: str = "list",
        name: str = "",
        driver: str = "",
        port: str = "",
        comment: str | None = None,
        location: str | None = None,
        job_id: int = 0,
        action: str = "",
        max: int = 50,
        ctx: Context = None,
    ) -> str:
        try:
            return service.run(
                mode=mode,
                name=name,
                driver=driver,
                port=port,
                comment=comment,
                location=location,
                job_id=job_id,
                action=action,
                max_jobs=max,
            )
        except PrinterError as exc:
            raise ToolError(str(exc)) from exc
        except ValueError as exc:
            raise ToolError(str(exc)) from exc
        except OSError as exc:  # pragma: no cover - only when winspool is unavailable
            logger.warning("Printer support unavailable", exc_info=True)
            raise ToolError(f"Printer support is unavailable on this system: {exc}") from exc
