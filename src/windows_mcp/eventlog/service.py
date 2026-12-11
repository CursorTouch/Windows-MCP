"""Turn Windows event log queries into compact text for a model.

The win32 layer is ``api``; this module owns the query language (a small set of
filters compiled to XPath), the XML parsing and the output format. The format is
deliberately one line per event: newlines in a message become spaces, so twenty
events are twenty lines that a model can scan instead of a block of wrapped text.
"""

from __future__ import annotations

import re
import unicodedata
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone

from windows_mcp.eventlog import api

_NS = {"e": "http://schemas.microsoft.com/win/2004/08/events/event"}

#: level name -> the highest Windows level it includes.
LEVEL_THRESHOLD = {
    "critical": 1,
    "error": 2,
    "warning": 3,
    "information": 4,
    "info": 4,
    "verbose": 5,
    "logalways": 0,
}

LEVEL_LETTER = {1: "C", 2: "E", 3: "W", 4: "I", 5: "V", 0: "A"}

#: How many events a count will walk before reporting "at least".
COUNT_CAP = 100_000

_DEFAULT_MAX = 20
_MAX_ALLOWED = 1000
_DEFAULT_MAX_CHARS = 400


@dataclass(frozen=True)
class EventRecord:
    time: str
    level: int
    event_id: int
    provider: str
    message: str | None
    data: tuple[str, ...]


def level_threshold(value: str) -> int | None:
    """Map a level name to the Windows level it includes, e.g. error -> 2."""
    name = value.strip().lower()
    if not name:
        return None
    if name not in LEVEL_THRESHOLD:
        options = "critical, error, warning, information (info), verbose, logalways"
        raise ValueError(f"level must be one of: {options}")
    return LEVEL_THRESHOLD[name]


def parse_since(value: str) -> int | None:
    """Return the age in milliseconds for '15m', '2h', '3d' or an ISO timestamp."""
    text = value.strip()
    if not text:
        return None
    match = re.fullmatch(r"(\d+)\s*([smhd])", text, re.IGNORECASE)
    if match:
        amount = int(match.group(1))
        unit = match.group(2).lower()
        seconds = {"s": 1, "m": 60, "h": 3600, "d": 86400}[unit] * amount
        return seconds * 1000
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(
            "since must be a duration like 15m, 2h or 3d, or an ISO timestamp "
            "such as 2026-12-11T17:00:00Z"
        ) from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    delta = datetime.now(timezone.utc) - parsed
    return max(0, int(delta.total_seconds() * 1000))


def build_xpath(
    *,
    level: int | None = None,
    since_ms: int | None = None,
    provider: str = "",
    event_id: int = 0,
    xpath: str = "",
) -> str:
    """Compile the filters into an XPath the event log understands.

    An explicit *xpath* wins over the convenience filters, so a caller can pass a
    query the tool does not model rather than being forced through them.
    """
    if xpath.strip():
        return xpath.strip()

    conditions: list[str] = []
    if level is not None:
        conditions.append(f"Level<={level}")
    if event_id:
        conditions.append(f"EventID={event_id}")
    if provider:
        if '"' in provider and "'" in provider:
            raise ValueError("provider must not contain both kinds of quote")
        quoted = f'"{provider}"' if '"' not in provider else f"'{provider}'"
        conditions.append(f"Provider[@Name={quoted}]")
    if since_ms is not None:
        conditions.append(f"TimeCreated[timediff(@SystemTime) <= {since_ms}]")
    if not conditions:
        return "*"
    return "*[System[" + " and ".join(conditions) + "]]"


def _timestamp(raw: str) -> str:
    """Render a SystemTime as compact UTC, dropping sub-second precision."""
    if not raw:
        return "unknown"
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        parsed = parsed.astimezone(timezone.utc)
        return parsed.strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return raw


def parse_event(xml: str, message: str | None) -> EventRecord:
    """Pull the fields a reader needs out of the rendered event XML."""
    root = ET.fromstring(xml)
    system = root.find("e:System", _NS)
    provider = ""
    event_id = 0
    level = 0
    created = ""
    data: list[str] = []
    if system is not None:
        provider_node = system.find("e:Provider", _NS)
        provider = (provider_node.get("Name") if provider_node is not None else "") or ""
        event_id = int(system.findtext("e:EventID", "0", _NS) or 0)
        level = int(system.findtext("e:Level", "0", _NS) or 0)
        created_node = system.find("e:TimeCreated", _NS)
        created = (created_node.get("SystemTime") if created_node is not None else "") or ""
    else:  # pragma: no cover - a provider that renders something unexpected
        provider_node = root.find(".//e:Provider", _NS)
        if provider_node is not None:
            provider = provider_node.get("Name") or ""

    for item in root.findall(".//e:EventData/e:Data", _NS):
        text = (item.text or "").strip()
        if not text:
            continue
        name = item.get("Name")
        data.append(f"{name}={text}" if name else text)

    return EventRecord(
        time=_timestamp(created),
        level=level,
        event_id=event_id,
        provider=provider,
        message=message,
        data=tuple(data),
    )


#: Formatting, control and surrogate characters carry no meaning in a log line and
#: cost tokens: Windows messages embed left-to-right marks in dates ("12/11/2026").
_STRIPPED_CATEGORIES = frozenset({"Cf", "Cc", "Cs"})


def _flatten(text: str) -> str:
    """Collapse whitespace and drop invisible characters so one event is one line."""
    collapsed = " ".join(text.split())
    return "".join(
        character
        for character in collapsed
        if unicodedata.category(character) not in _STRIPPED_CATEGORIES
    )


def format_event(record: EventRecord, max_chars: int = _DEFAULT_MAX_CHARS) -> str:
    """One compact line per event: time, level letter, id, provider, text."""
    letter = LEVEL_LETTER.get(record.level, "?")
    body = record.message or ("; ".join(record.data) if record.data else "")
    body = _flatten(body)
    if max_chars and len(body) > max_chars:
        body = body[: max_chars - 3].rstrip() + "..."
    provider = _flatten(record.provider) or "unknown"
    head = f"{record.time} {letter} {record.event_id} {provider}"
    return f"{head}: {body}" if body else head


def _filters(level: str, since: str, provider: str, event_id: int, xpath: str) -> str:
    parts = []
    if level.strip():
        parts.append(f"level<={level.strip().lower()}")
    if provider.strip():
        parts.append(f"provider={provider.strip()}")
    if event_id:
        parts.append(f"event_id={event_id}")
    if since.strip():
        parts.append(f"since={since.strip()}")
    if xpath.strip():
        parts.append("custom xpath")
    return ", ".join(parts)


def run_query(
    channel: str,
    *,
    level: str = "",
    since: str = "",
    provider: str = "",
    event_id: int = 0,
    xpath: str = "",
    max_events: int = _DEFAULT_MAX,
    max_chars: int = _DEFAULT_MAX_CHARS,
) -> str:
    """Return the newest matching events, one line each."""
    threshold = level_threshold(level)
    since_ms = parse_since(since)
    query = build_xpath(
        level=threshold, since_ms=since_ms, provider=provider, event_id=event_id, xpath=xpath
    )
    wanted = max_events + 1  # one extra tells us whether more remain, for free
    records = []
    for raw in api.iter_events(channel, query, wanted):
        try:
            records.append(parse_event(raw.xml, raw.message))
        except ET.ParseError:  # pragma: no cover - rendered XML should always parse
            continue
    # Record order is not reliably time order: an event written later can carry an
    # earlier SystemTime (a shutdown report written at the next boot). Sort so the
    # header's promise holds and so the *max* kept are the newest.
    records.sort(key=lambda record: record.time, reverse=True)
    more = len(records) > max_events
    rows = [format_event(record, max_chars=max_chars) for record in records[:max_events]]

    described = _filters(level, since, provider, event_id, xpath)
    if not rows:
        suffix = f" ({described})" if described else ""
        return f"{channel}: no events match{suffix}"
    header = f"{channel}: {len(rows)} events, newest first"
    if described:
        header += f" ({described})"
    if more:
        header += "; more available"
    return "\n".join([header, *rows])


def run_count(
    channel: str,
    *,
    level: str = "",
    since: str = "",
    provider: str = "",
    event_id: int = 0,
    xpath: str = "",
) -> str:
    threshold = level_threshold(level)
    since_ms = parse_since(since)
    query = build_xpath(
        level=threshold, since_ms=since_ms, provider=provider, event_id=event_id, xpath=xpath
    )
    count, capped = api.count_events(channel, query, COUNT_CAP)
    described = _filters(level, since, provider, event_id, xpath)
    suffix = f" ({described})" if described else ""
    if capped:
        return f"{channel}: at least {count} events{suffix}"
    noun = "event" if count == 1 else "events"
    return f"{channel}: {count} {noun}{suffix}"


def run_channels(name: str = "", limit: int = 40) -> str:
    """List channels by record count, so the interesting ones are at the top."""
    needle = name.strip().casefold()
    found = [channel for channel in api.channels() if not needle or needle in channel.name.casefold()]
    total = len(found)
    found.sort(key=lambda channel: (-channel.records, channel.name.casefold()))
    shown = found[:limit]
    if not shown:
        return f"No channels matched {name!r}."
    header = f"{total} channel{'s' if total != 1 else ''}, most records first"
    if total > len(shown):
        header += f"; showing {len(shown)}, filter with name="
    rows = [
        f"{channel.records} {channel.last_write.strftime('%Y-%m-%dT%H:%M:%SZ') if channel.last_write else '-'} {channel.name}"
        for channel in shown
    ]
    return "\n".join([header, *rows])


def run_providers(name: str = "", limit: int = 40) -> str:
    needle = name.strip().casefold()
    found = sorted(
        (provider for provider in api.providers() if not needle or needle in provider.casefold()),
        key=str.casefold,
    )
    total = len(found)
    if not found:
        return f"No providers matched {name!r}."
    header = f"{total} provider{'s' if total != 1 else ''}"
    if total > limit:
        header += f"; showing {limit}, filter with name="
    return "\n".join([header, *found[:limit]])


MODES = {"query", "count", "channels", "providers"}
_ALIASES = {"events": "query", "logs": "query", "list": "channels"}


def _bounded(value: object, name: str, low: int, high: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if number < low or number > high:
        raise ValueError(f"{name} must be between {low} and {high}")
    return number


def run(
    mode: str = "query",
    channel: str = "System",
    level: str = "",
    since: str = "",
    provider: str = "",
    event_id: int | str = 0,
    xpath: str = "",
    name: str = "",
    max_events: int | str = _DEFAULT_MAX,
    max_chars: int | str = _DEFAULT_MAX_CHARS,
) -> str:
    """Dispatch a tool call. Raises ValueError or api.EventLogError on bad input."""
    normalized = (mode or "query").strip().lower().replace("-", "_")
    normalized = _ALIASES.get(normalized, normalized)
    if normalized not in MODES:
        raise ValueError("mode must be one of: query, count, channels, providers")

    limit = _bounded(max_events, "max", 1, _MAX_ALLOWED)
    chars = _bounded(max_chars, "max_chars", 40, 4000)

    if normalized == "channels":
        return run_channels(name=name, limit=limit)
    if normalized == "providers":
        return run_providers(name=name, limit=limit)

    target = (channel or "").strip()
    if not target:
        raise ValueError("channel is required for query and count; try mode=\"channels\"")
    try:
        event_id_value = int(event_id or 0)
    except (TypeError, ValueError) as exc:
        raise ValueError("event_id must be an integer") from exc
    if event_id_value < 0:
        raise ValueError("event_id must be 0 (no filter) or a positive event id")

    if normalized == "count":
        return run_count(
            target,
            level=level,
            since=since,
            provider=provider,
            event_id=event_id_value,
            xpath=xpath,
        )
    return run_query(
        target,
        level=level,
        since=since,
        provider=provider,
        event_id=event_id_value,
        xpath=xpath,
        max_events=limit,
        max_chars=chars,
    )
