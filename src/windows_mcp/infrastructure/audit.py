"""Opt-in JSONL audit log of MCP tool calls.

Set ``WINDOWS_MCP_AUDIT_LOG`` to a file path to append one JSON object per tool
call. Unset (the default) means no middleware is installed and nothing is written.

Set ``WINDOWS_MCP_AUDIT_LOG_MAX_BYTES`` to rotate the file before it grows past that
size, keeping ``WINDOWS_MCP_AUDIT_LOG_BACKUP_COUNT`` old files (``.1`` is the newest).
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit, urlunsplit

from fastmcp.server.middleware import Middleware, MiddlewareContext

logger = logging.getLogger(__name__)

AUDIT_LOG_ENV = "WINDOWS_MCP_AUDIT_LOG"
AUDIT_LOG_MAX_BYTES_ENV = "WINDOWS_MCP_AUDIT_LOG_MAX_BYTES"
AUDIT_LOG_BACKUP_COUNT_ENV = "WINDOWS_MCP_AUDIT_LOG_BACKUP_COUNT"
DEFAULT_BACKUP_COUNT = 3
MAX_BACKUP_COUNT = 100

# Free-text arguments that may carry typed text, file content or commands.
REDACTED_KEYS = frozenset({"text", "content", "value", "command", "message"})
# URL arguments: credentials, the query string and the fragment often carry secrets.
URL_KEYS = frozenset({"url"})
# List arguments that clients may also send as a JSON string (Claude Desktop workaround).
JSON_LIST_KEYS = frozenset({"labels", "locs", "args"})
# MultiEdit entries and how many leading items are positions, not typed text:
# locs is [x, y, text] and labels is [label, text]. MultiSelect uses the same keys for
# coordinates ([x, y]) and plain label ids, which hold no typed text and stay visible.
TEXT_ENTRY_POSITIONS = {"locs": 2, "labels": 1}
MAX_VALUE_LENGTH = 200


def audit_log_path() -> Path | None:
    """Return the audit log path from ``WINDOWS_MCP_AUDIT_LOG``, or None when unset."""
    value = os.getenv(AUDIT_LOG_ENV, "").strip()
    return Path(value).expanduser() if value else None


def _rotation_settings() -> tuple[int, int]:
    """Return (max bytes, backup count) from the environment; max bytes 0 means no rotation."""
    try:
        max_bytes = int(os.getenv(AUDIT_LOG_MAX_BYTES_ENV, "").strip() or 0)
        backup_count = int(
            os.getenv(AUDIT_LOG_BACKUP_COUNT_ENV, "").strip() or DEFAULT_BACKUP_COUNT
        )
        if max_bytes >= 0 and 1 <= backup_count <= MAX_BACKUP_COUNT:
            return max_bytes, backup_count
    except ValueError:
        pass
    logger.warning(
        "Audit log rotation disabled: %s must be an integer >= 0 and %s an integer from 1 to %d",
        AUDIT_LOG_MAX_BYTES_ENV,
        AUDIT_LOG_BACKUP_COUNT_ENV,
        MAX_BACKUP_COUNT,
    )
    return 0, DEFAULT_BACKUP_COUNT


@contextmanager
def _audit_file_lock(path: Path) -> Iterator[bool]:
    """Serialize writers in this Windows session. False means append without rotating."""
    if os.name != "nt":
        yield True
        return

    import win32event

    # Each stdio client starts its own server. All writers need the same mutex
    # even when rotation is off, since concurrent appends can overwrite a line.
    key = os.path.normcase(os.path.abspath(path))
    name = hashlib.sha256(os.fsencode(key)).hexdigest()
    mutex = win32event.CreateMutex(None, False, f"Local\\windows-mcp-audit-{name}")
    try:
        result = win32event.WaitForSingleObject(mutex, 1000)
        if result == win32event.WAIT_TIMEOUT:
            logger.warning("Audit log lock timed out for %s, appending without rotation", path)
            yield False
            return
        # Windows also grants ownership when the previous writer exited while holding it.
        try:
            yield True
        finally:
            win32event.ReleaseMutex(mutex)
    finally:
        mutex.Close()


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


def _mask_text(value: Any) -> Any:
    """Hide one typed text, keeping its length when it is a string."""
    if isinstance(value, str):
        return f"<redacted {len(value)} chars>"
    return "<redacted>"


def _mask_entry_text(entry: list[Any] | tuple[Any, ...], positions: int) -> list[Any]:
    """Mask one MultiEdit entry: keep its *positions* leading items, hide the rest."""
    return [
        _mask_nested(item) if index < positions else _mask_text(item)
        for index, item in enumerate(entry)
    ]


def _mask_text_entries(value: Any, positions: int) -> Any:
    """Mask *value* like `_mask_nested`, and also hide unquoted text in MultiEdit entries.

    A MultiEdit entry is a list with more than *positions* items (``locs`` is
    [x, y, text], ``labels`` is [label, text]); the items after the positions are typed
    text, so a number sent there (for example a PIN) is replaced as well. MultiSelect
    sends coordinates as [x, y] in ``locs`` and plain ids in ``labels``; those lists hold
    no typed text and stay visible.
    """
    if isinstance(value, dict):
        return {str(k): _mask_text_entries(v, positions) for k, v in value.items()}
    if not isinstance(value, list | tuple):
        return _mask_nested(value)
    if not any(isinstance(item, list | tuple | dict) for item in value):
        if positions == 1:
            # A flat list of ids (MultiSelect labels), not a list of [label, text] entries.
            return _mask_nested(value)
        if len(value) > positions:
            # A single [x, y, text] entry sent without the outer list.
            return _mask_entry_text(value, positions)
    masked = []
    for item in value:
        if isinstance(item, list | tuple) and len(item) > positions:
            masked.append(_mask_entry_text(item, positions))
        else:
            masked.append(_mask_text_entries(item, positions))
    return masked


def _redact_url(value: str) -> str:
    """Keep scheme, host and path of *value*; replace credentials, query string and fragment."""
    try:
        parts = urlsplit(value)
    except ValueError:
        return f"<redacted {len(value)} chars>"
    login, _, host = parts.netloc.rpartition("@")
    if not login and not parts.query and not parts.fragment:
        return _truncate(value)
    netloc = f"<redacted login>@{host}" if login else host
    query = "<redacted query>" if parts.query else ""
    fragment = "<redacted fragment>" if parts.fragment else ""
    return _truncate(urlunsplit((parts.scheme, netloc, parts.path, query, fragment)))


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
    keeps scheme, host and path, while credentials, query string and fragment are
    replaced. ``labels``, ``locs`` and ``args`` sent as a JSON string are parsed first
    and masked like lists; when such a string is not valid JSON it is hidden entirely.
    In MultiEdit ``locs`` ([x, y, text]) and ``labels`` ([label, text]) the typed text
    is hidden even when it is an unquoted number.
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
            if parsed is None:
                out[key] = f"<redacted {len(value)} chars>"
            elif lowered in TEXT_ENTRY_POSITIONS:
                out[key] = _mask_text_entries(parsed, TEXT_ENTRY_POSITIONS[lowered])
            else:
                out[key] = _mask_nested(parsed)
        elif isinstance(value, str):
            out[key] = _truncate(value)
        elif lowered in TEXT_ENTRY_POSITIONS:
            out[key] = _mask_text_entries(value, TEXT_ENTRY_POSITIONS[lowered])
        else:
            out[key] = _mask_nested(value)
    return out


class AuditLogMiddleware(Middleware):
    """Append one JSON line per tool call. Write failures are logged, never raised."""

    def __init__(self, path: str | os.PathLike[str]) -> None:
        self.path = Path(path)
        self._lock = threading.Lock()
        self._max_bytes, self._backup_count = _rotation_settings()

    async def on_call_tool(self, context: MiddlewareContext, call_next: Callable) -> Any:
        started = time.perf_counter()
        result, error = "ok", None
        try:
            response = await call_next(context)
            if getattr(response, "is_error", False):
                result = "error"
            return response
        except Exception as exc:
            # Only the type: exception messages can quote the arguments. FastMCP wraps
            # tool exceptions in a ToolError, so prefer the original exception's type.
            result, error = "error", type(exc.__cause__ or exc).__name__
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

    def _backup_path(self, index: int) -> Path:
        return self.path.with_name(f"{self.path.name}.{index}")

    def _rotate_if_needed(self, incoming: int) -> None:
        """Rotate a non-empty log that *incoming* more bytes would push past the limit."""
        if not self._max_bytes:
            return
        try:
            try:
                size = self.path.stat().st_size
            except FileNotFoundError:
                return
            if not size or size + incoming <= self._max_bytes:
                return
            # Shift only up to the first free slot, so that retrying after a failed
            # rotation (for example a file locked by a reader) does not drop more backups.
            slot = 1
            while slot < self._backup_count and self._backup_path(slot).exists():
                slot += 1
            for index in range(slot, 1, -1):
                os.replace(self._backup_path(index - 1), self._backup_path(index))
            os.replace(self.path, self._backup_path(1))
        except OSError as exc:
            logger.warning("Could not rotate audit log %s: %s", self.path, exc)

    def write(self, record: dict[str, Any]) -> None:
        """Append *record* with a timestamp as one UTF-8 JSON line, rotating first if needed."""
        try:
            entry = {"ts": datetime.now().astimezone().isoformat(timespec="milliseconds")}
            entry.update(record)
            line = json.dumps(entry, ensure_ascii=False, default=str)
            data = (line + "\n").encode("utf-8")
            with self._lock, _audit_file_lock(self.path) as can_rotate:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                if can_rotate:
                    self._rotate_if_needed(len(data))
                with self.path.open("ab") as fh:
                    fh.write(data)
        except Exception as exc:
            logger.warning("Could not write audit log %s: %s", self.path, exc)
