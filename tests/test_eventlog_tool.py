"""EventLog: query building, XML parsing, formatting and dispatch.

The Win32 layer is exercised live on Windows at the bottom; everything above it
runs from fixtures so the shapes stay stable without a real event log.
"""

from __future__ import annotations

import asyncio
import os
from datetime import datetime, timedelta, timezone

import pytest
from fastmcp.exceptions import ToolError

from windows_mcp.eventlog import service
from windows_mcp.eventlog.api import ChannelInfo, EventLogError, EventRaw
from windows_mcp.tools import eventlog as eventlog_tool

EVENT_XML = """<Event xmlns="http://schemas.microsoft.com/win/2004/08/events/event">
  <System>
    <Provider Name="Service Control Manager" Guid="{555908d1-a6d7-4695-8e1e-26931d2012f4}"/>
    <EventID>7034</EventID>
    <Level>2</Level>
    <TimeCreated SystemTime="2026-12-11T17:26:37.4063573Z"/>
    <Channel>System</Channel>
    <Computer>shinobi-win</Computer>
  </System>
  <EventData>
    <Data Name="param1">spice-webdavd</Data>
    <Data Name="param2">1</Data>
  </EventData>
</Event>"""

DATA_ONLY_XML = """<Event xmlns="http://schemas.microsoft.com/win/2004/08/events/event">
  <System>
    <Provider Name="Contoso Agent"/>
    <EventID>9</EventID>
    <Level>3</Level>
    <TimeCreated SystemTime="2026-12-11T17:00:00.0000000Z"/>
  </System>
  <EventData><Data>first</Data><Data>second</Data></EventData>
</Event>"""


class TestParseSince:
    @pytest.mark.parametrize(
        ("text", "expected"),
        [("15m", 900_000), ("2h", 7_200_000), ("3d", 259_200_000), ("30s", 30_000)],
    )
    def test_durations_become_milliseconds(self, text, expected):
        assert service.parse_since(text) == expected

    def test_an_iso_timestamp_becomes_its_age(self):
        stamp = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()

        age = service.parse_since(stamp)

        assert 290_000 <= age <= 310_000

    def test_blank_means_no_filter(self):
        assert service.parse_since("  ") is None

    def test_garbage_is_rejected(self):
        with pytest.raises(ValueError):
            service.parse_since("yesterday")


class TestLevelThreshold:
    @pytest.mark.parametrize(
        ("name", "level"),
        [("critical", 1), ("error", 2), ("warning", 3), ("info", 4), ("information", 4)],
    )
    def test_names_map_to_windows_levels(self, name, level):
        assert service.level_threshold(name) == level

    def test_blank_means_no_filter(self):
        assert service.level_threshold("") is None

    def test_unknown_names_are_rejected(self):
        with pytest.raises(ValueError):
            service.level_threshold("bad")


class TestBuildXpath:
    def test_no_filter_queries_everything(self):
        assert service.build_xpath() == "*"

    def test_level_includes_lower_levels(self):
        assert service.build_xpath(level=2) == "*[System[Level<=2]]"

    def test_since_uses_the_ms_difference(self):
        assert (
            service.build_xpath(since_ms=7_200_000)
            == "*[System[TimeCreated[timediff(@SystemTime) <= 7200000]]]"
        )

    def test_provider_and_event_id_are_combined(self):
        assert (
            service.build_xpath(provider="Service Control Manager", event_id=7034)
            == '*[System[EventID=7034 and Provider[@Name="Service Control Manager"]]]'
        )

    def test_provider_with_a_double_quote_uses_single_quotes(self):
        assert 'Provider[@Name=\'A"B\']' in service.build_xpath(provider='A"B')

    def test_provider_with_both_quotes_is_rejected(self):
        with pytest.raises(ValueError):
            service.build_xpath(provider="A\"B'C")

    def test_an_explicit_xpath_wins(self):
        assert service.build_xpath(level=2, xpath="*[System[(EventID=1)]]") == "*[System[(EventID=1)]]"


class TestParseEvent:
    def test_system_fields_and_data_are_extracted(self):
        record = service.parse_event(EVENT_XML, "The service terminated unexpectedly.")

        assert record.time == "2026-12-11T17:26:37Z"
        assert record.level == 2
        assert record.event_id == 7034
        assert record.provider == "Service Control Manager"
        assert record.message == "The service terminated unexpectedly."
        assert record.data == ("param1=spice-webdavd", "param2=1")


class TestFormatEvent:
    def test_one_compact_line_per_event(self):
        record = service.parse_event(EVENT_XML, "Line one\nLine two")

        assert (
            service.format_event(record)
            == "2026-12-11T17:26:37Z E 7034 Service Control Manager: Line one Line two"
        )

    def test_messages_are_truncated(self):
        record = service.parse_event(EVENT_XML, "x" * 500)

        line = service.format_event(record, max_chars=50)

        assert line.endswith("...")
        assert len(line.split(": ", 1)[1]) == 50

    def test_invisible_characters_are_removed(self):
        record = service.parse_event(EVENT_XML, "12\u200e/11\u200e/2026\u200b done\x00")

        assert service.format_event(record).endswith(": 12/11/2026 done")

    def test_data_is_used_when_the_provider_has_no_message(self):
        record = service.parse_event(DATA_ONLY_XML, None)

        assert service.format_event(record).endswith("Contoso Agent: first; second")


class TestRunQuery:
    def _patch_iter(self, monkeypatch, events, seen=None):
        def fake(channel, xpath, limit):
            if seen is not None:
                seen.update(channel=channel, xpath=xpath, limit=limit)
            return iter(events)

        monkeypatch.setattr(service.api, "iter_events", fake)

    def test_rows_are_header_plus_one_line_each(self, monkeypatch):
        self._patch_iter(
            monkeypatch,
            [EventRaw(EVENT_XML, "service stopped"), EventRaw(EVENT_XML, "again")],
        )

        out = service.run_query("System", level="error", since="2h", max_events=5)

        lines = out.splitlines()
        assert lines[0] == "System: 2 events, newest first (level<=error, since=2h)"
        assert lines[1].startswith("2026-12-11T17:26:37Z E 7034 Service Control Manager: service")

    def test_events_are_sorted_by_time_not_record_order(self, monkeypatch):
        older = EVENT_XML.replace("17:26:37.4063573Z", "17:20:00.0000000Z")
        newer = EVENT_XML.replace("17:26:37.4063573Z", "17:40:00.0000000Z")
        self._patch_iter(monkeypatch, [EventRaw(older, "old"), EventRaw(newer, "new")])

        out = service.run_query("System", max_events=5)

        lines = out.splitlines()
        assert "T17:40:00Z" in lines[1]
        assert "T17:20:00Z" in lines[2]

    def test_one_extra_event_marks_more_available(self, monkeypatch):
        self._patch_iter(
            monkeypatch,
            [EventRaw(EVENT_XML, f"message {index}") for index in range(4)],
        )

        out = service.run_query("System", max_events=3)

        assert out.splitlines()[0] == "System: 3 events, newest first; more available"

    def test_the_query_fetches_one_past_the_limit(self, monkeypatch):
        seen = {}
        self._patch_iter(monkeypatch, [], seen)

        service.run_query("System", max_events=7)

        assert seen == {"channel": "System", "xpath": "*", "limit": 8}

    def test_no_matches_says_so_with_the_filters(self, monkeypatch):
        self._patch_iter(monkeypatch, [])

        assert (
            service.run_query("Application", level="warning")
            == "Application: no events match (level<=warning)"
        )


class TestRunCount:
    def test_a_count_is_one_line(self, monkeypatch):
        monkeypatch.setattr(service.api, "count_events", lambda channel, xpath, cap: (17, False))

        assert (
            service.run_count("System", level="error", since="24h")
            == "System: 17 events (level<=error, since=24h)"
        )

    def test_a_capped_count_says_at_least(self, monkeypatch):
        monkeypatch.setattr(service.api, "count_events", lambda channel, xpath, cap: (cap, True))

        assert service.run_count("System").startswith("System: at least ")

    def test_a_single_event_is_singular(self, monkeypatch):
        monkeypatch.setattr(service.api, "count_events", lambda channel, xpath, cap: (1, False))

        assert service.run_count("System") == "System: 1 event"


class TestChannelsAndProviders:
    def _channels(self, monkeypatch):
        monkeypatch.setattr(
            service.api,
            "channels",
            lambda: iter(
                [
                    ChannelInfo("System", 18422, datetime(2026, 12, 11, 17, 31, 14, tzinfo=timezone.utc)),
                    ChannelInfo("Windows PowerShell", 0, None),
                    ChannelInfo("Security", 9001, datetime(2026, 12, 11, 17, 30, 2, tzinfo=timezone.utc)),
                ]
            ),
        )

    def test_channels_sort_by_record_count(self, monkeypatch):
        self._channels(monkeypatch)

        lines = service.run_channels().splitlines()

        assert lines[0] == "3 channels, most records first"
        assert lines[1] == "18422 2026-12-11T17:31:14Z System"
        assert lines[3] == "0 - Windows PowerShell"

    def test_a_name_filters_the_list(self, monkeypatch):
        self._channels(monkeypatch)

        assert service.run_channels(name="power") == (
            "1 channel, most records first\n0 - Windows PowerShell"
        )

    def test_a_limit_reports_how_many_were_hidden(self, monkeypatch):
        self._channels(monkeypatch)

        out = service.run_channels(limit=2)

        assert "showing 2" in out.splitlines()[0]

    def test_providers_are_sorted_and_filtered(self, monkeypatch):
        monkeypatch.setattr(
            service.api, "providers", lambda: iter(["Zeta", "Contoso", "Alpha"])
        )

        assert service.run_providers() == "3 providers\nAlpha\nContoso\nZeta"
        assert service.run_providers(name="co") == "1 provider\nContoso"


class TestDispatch:
    def test_an_alias_is_accepted(self, monkeypatch):
        monkeypatch.setattr(service, "run_channels", lambda name, limit: "channels")

        assert service.run(mode="list") == "channels"

    def test_an_unknown_mode_is_rejected(self):
        with pytest.raises(ValueError):
            service.run(mode="tail")

    def test_max_bounds_are_enforced(self):
        with pytest.raises(ValueError):
            service.run(mode="query", max_events=0)
        with pytest.raises(ValueError):
            service.run(mode="query", max_events=1001)

    def test_max_chars_bounds_are_enforced(self):
        with pytest.raises(ValueError):
            service.run(mode="query", max_chars=10)

    def test_a_negative_event_id_is_rejected(self):
        with pytest.raises(ValueError):
            service.run(mode="query", event_id=-1)

    def test_query_requires_a_channel(self):
        with pytest.raises(ValueError) as excinfo:
            service.run(mode="query", channel="  ")

        assert "mode=" in str(excinfo.value)


class TestTool:
    def test_a_service_error_becomes_a_tool_error(self, monkeypatch):
        def boom(**kwargs):
            raise EventLogError("Access denied reading channel 'Security'.", 5)

        monkeypatch.setattr(eventlog_tool.service, "run", boom)

        class FakeMCP:
            def __init__(self):
                self.tools = {}

            def tool(self, *, name, **kwargs):
                def decorator(func):
                    self.tools[name] = func
                    return func

                return decorator

        mcp = FakeMCP()
        eventlog_tool.register(mcp, get_desktop=lambda: None, get_analytics=lambda: None)

        with pytest.raises(ToolError):
            asyncio.run(mcp.tools["EventLog"](mode="query", channel="Security"))


@pytest.mark.skipif(os.name != "nt", reason="reads the real Windows event log")
class TestLive:
    def test_query_returns_at_most_the_limit(self):
        out = service.run_query("System", since="7d", max_events=2)

        assert out.splitlines()[0].startswith("System: ")
        assert len(out.splitlines()) <= 3

    def test_count_and_channels_work(self):
        assert service.run("count", channel="System", since="7d").startswith("System: ")
        assert "System" in service.run("channels", name="System", max_events=5)
