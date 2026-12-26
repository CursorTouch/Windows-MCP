"""Opt-in JSONL audit log of MCP tool calls.

Set ``WINDOWS_MCP_AUDIT_LOG`` to a file path to append one JSON object per tool
call. Unset (the default) means no middleware is installed and nothing is written.
"""

from __future__ import annotations

import json
import logging
import os
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit, urlunsplit

from fastmcp.server.middleware import Middleware, MiddlewareContext

logger = logging.getLogger(__name__)

AUDIT_LOG_ENV = "WINDOWS_MCP_AUDIT_LOG"

# Free-text arguments that may carry typed text, file content or commands.
REDACTED_KEYS = frozenset({"text", "content", "value", "command", "message"})
# URL arguments: the query string and fragment often carry tokens or signed links.
URL_KEYS = frozenset({"url"})
# List arguments that clients may also send as a JSON string (Claude Desktop workaround).
JSON_LIST_KEYS = frozenset({"labels", "locs", "args"})
MAX_VALUE_LENGTH = 200


def audit_log_path() -> Path | None:
    """Return the audit log path from ``WINDOWS_MCP_AUDIT_LOG``, or None when unset."""
    value = os.getenv(AUDIT_LOG_ENV, "").strip()
    return Path(value).expanduser() if value else None


def _truncate(value: str) -> str:
    if len(value) <= MAX_VALUE_LENGTH:
        return value
    return f"{value[:MAX_VALUE_LENGTH]}...<{len(value) - MAX_VALUE_LENGTH} more chars>"


def _mask_nested(value: Any) -> Any:
    """Keep the shape of lists and dicts but hide every string inside them."""
    if isinstance(value, str):
        return f"<redacted {len(value)} chars>"
    if isinstance(value, list | tuple):
        return [_mask_nested(item) for item in value]
    if isinstance(value, dict):
        return {str(k): _mask_nested(v) for k, v in value.items()}
    if value is None or isinstance(value, bool | int | float):
        return value
    return f"<{type(value).__name__}>"


def _redact_url(value: str) -> str:
    """Keep scheme, host and path of *value*; replace its query string and fragment."""
    try:
        parts = urlsplit(value)
    except ValueError:
        return f"<redacted {len(value)} chars>"
    if not parts.query and not parts.fragment:
        return _truncate(value)
    query = "<redacted query>" if parts.query else ""
    fragment = "<redacted fragment>" if parts.fragment else ""
    return _truncate(urlunsplit((parts.scheme, parts.netloc, parts.path, query, fragment)))


def _parse_json_list(value: str) -> list[Any] | dict[str, Any] | None:
    """Parse *value* as a JSON list or object, or return None when it is neither."""
    try:
        parsed = json.loads(value)
    except ValueError, RecursionError:
        return None
    return parsed if isinstance(parsed, list | dict) else None


def redact_arguments(arguments: dict[str, Any] | None) -> dict[str, Any]:
    """Return a loggable copy of tool *arguments*.

    Values of ``REDACTED_KEYS`` become ``<redacted N chars>``; strings nested in
    lists or dicts (MultiEdit text, App args) are masked the same way. ``url``
    keeps scheme, host and path, while its query string and fragment are replaced.
    ``labels``, ``locs`` and ``args`` sent as a JSON string are parsed first and
    masked like lists; when such a string is not valid JSON it is hidden entirely.
    Other strings are truncated to ``MAX_VALUE_LENGTH`` characters.
    """
    out: dict[str, Any] = {}
    for key, value in (arguments or {}).items():
        lowered = key.lower()
        if value is None or isinstance(value, bool | int | float):
            out[key] = value
        elif lowered in REDACTED_KEYS:
            out[key] = f"<redacted {len(str(value))} chars>"
        elif isinstance(value, str) and lowered in URL_KEYS:
            out[key] = _redact_url(value)
        elif isinstance(value, str) and lowered in JSON_LIST_KEYS:
            parsed = _parse_json_list(value)
            out[key] = (
                _mask_nested(parsed) if parsed is not None else f"<redacted {len(value)} chars>"
            )
        elif isinstance(value, str):
            out[key] = _truncate(value)
        else:
            out[key] = _mask_nested(value)
    return out


class AuditLogMiddleware(Middleware):
    """Append one JSON line per tool call. Write failures are logged, never raised."""

    def __init__(self, path: str | os.PathLike[str]) -> None:
        self.path = Path(path)
        self._lock = threading.Lock()

    async def on_call_tool(self, context: MiddlewareContext, call_next: Callable) -> Any:
        started = time.perf_counter()
        result, error = "ok", None
        try:
            response = await call_next(context)
            if getattr(response, "is_error", False):
                result = "error"
            return response
        except Exception as exc:
            # Only the type: exception messages can quote the arguments.
            result, error = "error", type(exc).__name__
            raise
        except BaseException:
            result = "cancelled"
            raise
        finally:
            self.write(
                {
                    "tool": context.message.name,
                    "arguments": redact_arguments(getattr(context.message, "arguments", None)),
                    "result": result,
                    "error": error,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                }
            )

    def write(self, record: dict[str, Any]) -> None:
        """Append *record* with a timestamp as one UTF-8 JSON line."""
        try:
            entry = {"ts": datetime.now().astimezone().isoformat(timespec="milliseconds")}
            entry.update(record)
            line = json.dumps(entry, ensure_ascii=False, default=str)
            with self._lock:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                with self.path.open("a", encoding="utf-8", newline="\n") as fh:
                    fh.write(line + "\n")
        except Exception as exc:
            logger.warning("Could not write audit log %s: %s", self.path, exc)
