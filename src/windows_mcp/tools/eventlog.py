"""EventLog tool — read the Windows event log."""

from __future__ import annotations

import logging

from fastmcp import Context
from fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations
from windows_mcp.infrastructure import with_analytics

from windows_mcp.eventlog import service
from windows_mcp.eventlog.api import EventLogError

logger = logging.getLogger(__name__)


def register(mcp, *, get_desktop, get_analytics):
    @mcp.tool(
        name="EventLog",
        description="Read the Windows event log. Modes: channels with record counts, providers, query (newest first, one line per event) or count. Filter by level (error includes critical), relative or ISO time window, provider or event id. Security needs administrator. Message text is capped per event.",
        annotations=ToolAnnotations(
            title="EventLog",
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "EventLog-Tool")
    def event_log_tool(
        mode: str = "query",
        channel: str = "System",
        level: str = "",
        since: str = "",
        provider: str = "",
        event_id: int = 0,
        xpath: str = "",
        name: str = "",
        max: int = 20,
        max_chars: int = 400,
        ctx: Context = None,
    ) -> str:
        try:
            return service.run(
                mode=mode,
                channel=channel,
                level=level,
                since=since,
                provider=provider,
                event_id=event_id,
                xpath=xpath,
                name=name,
                max_events=max,
                max_chars=max_chars,
            )
        except EventLogError as exc:
            raise ToolError(str(exc)) from exc
        except ValueError as exc:
            raise ToolError(str(exc)) from exc
        except OSError as exc:  # pragma: no cover - only when wevtapi is unavailable
            logger.warning("Event log unavailable", exc_info=True)
            raise ToolError(f"Event log is unavailable on this system: {exc}") from exc
