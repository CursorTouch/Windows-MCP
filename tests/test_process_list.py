"""Process(mode="list") must report measured CPU usage, even on its first call.

A process only reports the CPU time used since it started, so usage takes two
readings; a single pass listed every process at 0.0% and sort_by="cpu" ranked
them arbitrarily. On Windows, PID 0 (the
System Idle Process) reports idle time summed over all cores and topped every
CPU ranking once usage was measured.
"""

import itertools
import os
from types import SimpleNamespace

import psutil
import pytest

from windows_mcp.process import service, snapshot
from windows_mcp.process.service import list_processes
from windows_mcp.process.snapshot import ProcessSample


class FakeProcess:
    def __init__(self, pid: int, name: str, cpu: float, rss_mb: float = 10.0) -> None:
        self.pid = pid
        self.name = name
        self.cpu = cpu
        self.rss = int(rss_mb * 1024 * 1024)


def patch_processes(monkeypatch: pytest.MonkeyPatch, procs: list[FakeProcess]) -> None:
    """Let each snapshot come one second after the last, with the CPU time used since."""
    snapshots = itertools.count()
    ticks = itertools.count()

    def query_processes() -> dict[int, ProcessSample]:
        second = next(snapshots)
        return {p.pid: ProcessSample(p.name, 1, p.cpu / 100 * second, p.rss) for p in procs}

    monkeypatch.setattr(service, "query_processes", query_processes)
    monkeypatch.setattr(
        service, "time", SimpleNamespace(perf_counter=lambda: next(ticks), sleep=lambda _: None)
    )


@pytest.fixture
def processes(monkeypatch):
    procs = [
        FakeProcess(0, "System Idle Process", 2961.2, rss_mb=0),
        FakeProcess(100, "quiet.exe", 0.0, rss_mb=500),
        FakeProcess(200, "busy.exe", 97.5),
        FakeProcess(300, "some.exe", 12.0),
    ]
    patch_processes(monkeypatch, procs)
    return procs


def _rows(table: str) -> list[list[str]]:
    # Title, header and rule lines come first.
    return [line.split() for line in table.splitlines()[3:]]


def test_cpu_sort_measures_usage_on_the_first_call(processes):
    rows = _rows(list_processes(sort_by="cpu", limit=10))

    assert [row[:3] for row in rows] == [
        ["200", "busy.exe", "97.5%"],
        ["300", "some.exe", "12.0%"],
        ["100", "quiet.exe", "0.0%"],
    ]


def test_system_idle_process_is_not_listed(processes):
    for sort_by in ("cpu", "memory", "name"):
        assert "System Idle Process" not in list_processes(sort_by=sort_by, limit=10)


@pytest.mark.parametrize("limit", [0, -1, -2])
def test_limit_below_one_is_refused(processes: list[FakeProcess], limit: int) -> None:
    # limit=0 used to say "No processes found." with three processes running,
    # and limit=-1 listed all but the last one.
    with pytest.raises(ValueError, match="limit must be at least 1"):
        list_processes(sort_by="name", limit=limit)


def test_process_tool_reports_a_bad_limit_as_an_error(processes: list[FakeProcess]) -> None:
    # Raised, not returned, so the MCP result carries isError=true.
    import asyncio

    from fastmcp import FastMCP
    from fastmcp.exceptions import ToolError

    from windows_mcp.tools import process as process_tool

    mcp = FastMCP("t")
    process_tool.register(mcp, get_desktop=lambda: None, get_analytics=lambda: None)
    with pytest.raises(ToolError, match="limit must be at least 1"):
        asyncio.run(mcp.call_tool("Process", {"mode": "list", "limit": 0}))


def test_limit_one_lists_one_process(processes: list[FakeProcess]) -> None:
    assert _rows(list_processes(sort_by="name", limit=1)) == [
        ["200", "busy.exe", "97.5%", "10.0", "MB"]
    ]


@pytest.mark.parametrize(
    ("name", "limit", "title"),
    [
        (None, 2, "Processes (2 of 3 shown, raise limit to see more):"),
        (None, 3, "Processes (3 shown):"),
        ("busy", 1, "Processes (1 shown):"),
    ],
)
def test_title_says_when_the_limit_cut_the_list(
    processes: list[FakeProcess], name: str | None, limit: int, title: str
) -> None:
    assert list_processes(name=name, limit=limit).splitlines()[0] == title


def test_process_that_reused_a_pid_between_the_snapshots_is_skipped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snapshots = iter(
        [
            {1: ProcessSample("old.exe", 1, 9.0, 1), 2: ProcessSample("kept.exe", 1, 0.0, 1)},
            {
                1: ProcessSample("new.exe", 2, 0.1, 1),
                2: ProcessSample("kept.exe", 1, 0.0, 1),
                3: ProcessSample("started.exe", 2, 0.1, 1),
            },
        ]
    )
    monkeypatch.setattr(service, "query_processes", lambda: next(snapshots))
    monkeypatch.setattr(service, "CPU_SAMPLE_SECONDS", 0.001)

    assert [row[1] for row in _rows(list_processes())] == ["kept.exe"]


def test_listing_does_not_query_processes_one_by_one(monkeypatch: pytest.MonkeyPatch) -> None:
    # psutil reads the whole system again for each process it may not open, which
    # made a list of 429 processes take about 4 seconds.
    def fail(*args: object, **kwargs: object) -> None:
        pytest.fail("listed processes one at a time")

    calls: list[None] = []
    query_buffer = snapshot._query_buffer
    monkeypatch.setattr(psutil, "process_iter", fail)
    monkeypatch.setattr(psutil, "Process", fail)
    monkeypatch.setattr(snapshot, "_query_buffer", lambda: calls.append(None) or query_buffer())
    monkeypatch.setattr(service, "CPU_SAMPLE_SECONDS", 0.001)

    assert list_processes(limit=1).startswith("Processes (1 of ")
    assert len(calls) == 2


def test_snapshot_agrees_with_psutil() -> None:
    own = psutil.Process(os.getpid())
    sample = snapshot.query_processes()[own.pid]
    times = own.cpu_times()

    assert sample.name == own.name()
    assert sample.cpu_seconds == pytest.approx(times.user + times.system, abs=0.5)
    assert sample.rss == pytest.approx(own.memory_info().rss, rel=0.2)


def test_snapshot_grows_its_buffer_until_the_list_fits(monkeypatch: pytest.MonkeyPatch) -> None:
    sizes: list[int] = []
    create = snapshot.ctypes.create_string_buffer

    def small_first(size: int) -> object:
        sizes.append(size)
        return create(size)

    monkeypatch.setattr(snapshot, "_INITIAL_BUFFER_BYTES", 1024)
    monkeypatch.setattr(snapshot.ctypes, "create_string_buffer", small_first)

    assert os.getpid() in snapshot.query_processes()
    assert sizes[0] == 1024
    assert len(sizes) > 1
