"""Process(mode="kill") by name must find a program that got the PID of an earlier process.

psutil.process_iter() remembers the processes of the previous call. Windows gives the PID of
a process that has ended to a new one, and psutil then returned what it remembered: the old
name, and a kill() that does nothing. So the program kept running, and the answer was that
no such process was found.
"""

import os
import shutil
import subprocess
import sys
import uuid
from collections.abc import Iterator
from pathlib import Path

import psutil
import pytest

from windows_mcp.process.service import kill_process

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows process names")


@pytest.fixture
def program(tmp_path: Path) -> Iterator[subprocess.Popen]:
    """A running program with a name that no other process has."""
    path = tmp_path / f"wmcp-{uuid.uuid4().hex}.exe"
    shutil.copy(os.environ["COMSPEC"], path)
    # cmd.exe waits for input as long as the pipe is open.
    process = subprocess.Popen(
        [path],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    yield process
    process.kill()
    process.communicate()


def _remember_earlier_process(monkeypatch: pytest.MonkeyPatch, pid: int, name: str) -> None:
    """Leave psutil as it is when *pid* belonged to an earlier process during the last call."""

    class EarlierProcess(psutil.Process):
        def name(self) -> str:
            return name

        def __eq__(self, other: object) -> bool:
            return False  # psutil compares the start times, and this one started earlier.

    process = psutil.Process
    psutil.process_iter.cache_clear()
    with monkeypatch.context() as patch:
        patch.setattr(psutil, "Process", lambda p: (EarlierProcess if p == pid else process)(p))
        list(psutil.process_iter())
    assert {p.pid: p.info["name"] for p in psutil.process_iter(["name"])}[pid] == name


@pytest.mark.parametrize("same_name", [False, True])
def test_program_with_a_reused_pid_is_ended(
    program: subprocess.Popen, monkeypatch: pytest.MonkeyPatch, same_name: bool
) -> None:
    name = Path(program.args[0]).name
    _remember_earlier_process(monkeypatch, program.pid, name if same_name else "earlier.exe")

    assert kill_process(name=name) == f"Terminated: {name} (PID {program.pid})"
    program.wait(timeout=10)


def test_program_is_not_ended_under_the_name_of_an_earlier_process(
    program: subprocess.Popen, monkeypatch: pytest.MonkeyPatch
) -> None:
    earlier = f"earlier-{uuid.uuid4().hex}.exe"
    _remember_earlier_process(monkeypatch, program.pid, earlier)

    assert kill_process(name=earlier) == f'No process matching "{earlier}" found.'
    assert program.poll() is None
