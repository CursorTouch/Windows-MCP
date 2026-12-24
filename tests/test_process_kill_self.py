"""Process(mode="kill") must not end the Windows-MCP server it runs in.

The server runs as python.exe. A virtual environment's python.exe is a launcher
that starts the real interpreter, also named python.exe, and ends it when it
exits. So name="python", the usual way to stop a stuck script, terminated the
server itself (or its launcher) along with the script: the call never got an
answer, and the matching processes after it in the list kept running.

No real process is touched: process_iter and Process are replaced by fakes.
"""

import psutil
import pytest

from windows_mcp.process import service
from windows_mcp.process.service import kill_process

SERVER = 9000
LAUNCHER = 8999


class FakeProcess:
    def __init__(self, pid: int, name: str, parents: list["FakeProcess"] | None = None) -> None:
        self.pid = pid
        self._name = name
        self._parents = parents or []
        self._attrs = {"pid": pid, "name": name}
        self.info: dict = {}
        self.calls: list[str] = []

    def name(self) -> str:
        return self._name

    def parents(self) -> list["FakeProcess"]:
        return self._parents

    def terminate(self) -> None:
        self.calls.append("terminate")

    def kill(self) -> None:
        self.calls.append("kill")


def fake_process_iter(procs):
    def process_iter(attrs=None, ad_value=None):
        for proc in procs:
            proc.info = {attr: proc._attrs[attr] for attr in attrs}
            yield proc

    process_iter.cache_clear = lambda: None
    return process_iter


@pytest.fixture
def processes(monkeypatch):
    explorer = FakeProcess(100, "explorer.exe")
    host = FakeProcess(200, "claude.exe", [explorer])
    launcher = FakeProcess(LAUNCHER, "python.exe", [host, explorer])
    server = FakeProcess(SERVER, "python.exe", [launcher, host, explorer])
    script = FakeProcess(9100, "python.exe", [explorer])
    procs = [explorer, host, launcher, server, script]
    by_pid = {proc.pid: proc for proc in procs}

    def process(pid=None):
        if pid is None:
            return server
        if pid not in by_pid:
            raise psutil.NoSuchProcess(pid)
        return by_pid[pid]

    monkeypatch.setattr(psutil, "process_iter", fake_process_iter(procs))
    monkeypatch.setattr(psutil, "Process", process)
    return procs


def _calls(procs) -> dict[int, list[str]]:
    return {proc.pid: proc.calls for proc in procs if proc.calls}


def test_server_pids_are_the_server_and_its_launcher(processes):
    assert service._server_pids() == {SERVER, LAUNCHER}


@pytest.mark.parametrize("force", [False, True])
def test_kill_by_name_spares_the_server(processes, force):
    result = kill_process(name="python", force=force)

    verb, call = ("Force killed", "kill") if force else ("Terminated", "terminate")
    assert result == (
        f"{verb}: python.exe (PID 9100)\n"
        "Skipped (runs this Windows-MCP server): "
        f"python.exe (PID {LAUNCHER}), python.exe (PID {SERVER})."
    )
    assert _calls(processes) == {9100: [call]}


def test_kill_by_name_matching_only_the_server(processes, monkeypatch):
    monkeypatch.setattr(
        psutil, "process_iter", fake_process_iter([p for p in processes if p.pid != 9100])
    )

    result = kill_process(name="python.exe")

    assert result == (
        "Skipped (runs this Windows-MCP server): "
        f"python.exe (PID {LAUNCHER}), python.exe (PID {SERVER}). "
        'No other process matching "python.exe" found.'
    )
    assert _calls(processes) == {}


@pytest.mark.parametrize("pid", [SERVER, LAUNCHER])
def test_kill_by_pid_refuses_the_server(processes, pid):
    result = kill_process(pid=pid, force=True)

    assert result == (
        f"PID {pid} runs this Windows-MCP server; ending it would end the server. "
        "Nothing was terminated."
    )
    assert _calls(processes) == {}


def test_other_processes_up_the_tree_can_still_be_killed(processes):
    result = kill_process(name="explorer")

    assert result == "Terminated: explorer.exe (PID 100)"
    assert _calls(processes) == {100: ["terminate"]}
