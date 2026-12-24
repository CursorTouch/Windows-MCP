"""Regression tests for #584: a timeout ended programs the command only started.

When PowerShell did not stop within the grace period after CTRL_BREAK, the
timeout path ran ``taskkill /T``. That also ended programs the script had
started to run on their own: a GUI program or a ``Start-Process`` console
program (which gets a console of its own). Only PowerShell and the console
programs it was running, with their descendants, end now.
"""

import io
import logging
import os
import signal
import subprocess
import sys
import threading
import time
import uuid
from collections.abc import Iterator
from pathlib import Path

import psutil
import pytest
import pywintypes
import win32api
import win32con
import win32process

from windows_mcp.powershell import PowerShellExecutor
from windows_mcp.powershell import utils

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows process trees")

PYTHON = sys._base_executable
PYTHONW = os.path.join(os.path.dirname(PYTHON), "pythonw.exe")
needs_pythonw = pytest.mark.skipif(
    not os.path.exists(PYTHONW), reason="needs pythonw.exe as a GUI program"
)


def _tagged(tag: str) -> list[psutil.Process]:
    found = []
    # process_iter() keeps a process that has ended. If a new program gets its PID, the
    # program's is_running() is False and kill() does nothing (#820).
    psutil.process_iter.cache_clear()
    for process in psutil.process_iter(["cmdline"]):
        try:
            if tag in " ".join(process.info["cmdline"] or []):
                found.append(process)
        except psutil.Error:
            pass
    return found


def _kill_tagged(tag: str) -> None:
    for process in _tagged(tag):
        try:
            process.kill()
        except psutil.Error:
            pass


@pytest.fixture
def tag() -> Iterator[str]:
    """A marker to find the test's processes by command line, and clean them up."""
    marker = f"wmcp584-{uuid.uuid4().hex}"
    yield marker
    _kill_tagged(marker)


def _sleeper(tag: str, name: str, ignore_break: bool = False, ready: Path | None = None) -> str:
    """Python code that sleeps and carries a findable marker.

    It sleeps for longer than any test takes, also on a busy machine, where one
    look for the marker can take half a minute. The ``tag`` fixture ends it.
    ``ready`` is a file it writes its PID to once it runs.
    """
    code = "import os, pathlib, signal, time; "
    if ignore_break:
        code += "signal.signal(signal.SIGBREAK, signal.SIG_IGN); "
    if ready is not None:
        code += f"pathlib.Path({str(ready)!r}).write_text(str(os.getpid())); "
    return code + f"time.sleep(600)  # {tag}-{name}"


def _alive(tag: str, name: str) -> bool:
    return any(p.is_running() for p in _tagged(f"{tag}-{name}"))


class _Programs:
    """The programs that a command starts, with a handle to each.

    Each one writes its PID to a file, so it isn't looked up by its command line, which
    Windows may refuse to read (#820). A handle still gives the exit code after the end.
    """

    def __init__(self, folder: Path) -> None:
        self.files = {name: folder / name for name in ("start-process", "gui", "waited")}
        self._handles = {}
        self._stop = threading.Event()

    def __enter__(self) -> None:
        """Open the handles while the command runs."""
        self.end()
        for file in self.files.values():
            file.unlink(missing_ok=True)
        self._stop.clear()
        self._thread = threading.Thread(target=self._open_handles)
        self._thread.start()

    def __exit__(self, *args: object) -> None:
        self._stop.set()
        self._thread.join()

    def _open_handles(self) -> None:
        missing = dict(self.files)
        while missing and not self._stop.wait(0.05):
            for name, file in list(missing.items()):
                pid = file.read_text() if file.exists() else ""
                if not pid:
                    continue
                del missing[name]
                access = win32con.PROCESS_QUERY_LIMITED_INFORMATION | win32con.PROCESS_TERMINATE
                try:
                    handle = win32api.OpenProcess(access, False, int(pid))
                    created = win32process.GetProcessTimes(handle)["CreationTime"]
                except pywintypes.error:
                    continue  # It has just ended. The others still need a handle.
                # Don't watch, and later end, another program that got the PID since then.
                if created.timestamp() < file.stat().st_mtime:
                    self._handles[name] = handle

    def started_before(self, moment: float) -> bool:
        return all(f.exists() and f.stat().st_mtime < moment for f in self.files.values())

    def state(self, name: str) -> str:
        if name not in self._handles:
            return "ended before the test could open a handle"
        code = win32process.GetExitCodeProcess(self._handles[name])
        if code == win32con.STILL_ACTIVE:
            return "running"
        # 15: psutil's kill(). 0xffffffff: Stop-Process. 0xc0000005 and the like: a crash.
        return f"ended with exit code {code & 0xFFFFFFFF:#x} ({code})"

    def end(self) -> None:
        for handle in self._handles.values():
            try:
                win32api.TerminateProcess(handle, 1)
            except pywintypes.error:
                pass  # It has ended already.
        self._handles = {}


@pytest.fixture
def programs(tmp_path: Path) -> Iterator[_Programs]:
    programs = _Programs(tmp_path)
    yield programs
    programs.end()


@needs_pythonw
def test_gui_programs_are_told_apart_from_console_programs() -> None:
    gui = subprocess.Popen([PYTHONW, "-c", "import time; time.sleep(5)"])
    console = subprocess.Popen(
        [PYTHON, "-c", "import time; time.sleep(5)"], creationflags=subprocess.CREATE_NO_WINDOW
    )
    try:
        assert utils._is_gui_program(psutil.Process(gui.pid))
        assert not utils._is_gui_program(psutil.Process(console.pid))
    finally:
        gui.kill()
        console.kill()


@needs_pythonw
def test_timeout_keeps_programs_started_to_run_on_their_own(
    tag: str, programs: _Programs, caplog: pytest.LogCaptureFixture
) -> None:
    # PowerShell keeps waiting for the program that ignores CTRL_BREAK, so the
    # force kill after the 2 s grace period runs.
    detached = _sleeper(tag, "start-process", ready=programs.files["start-process"])
    detached = utils.ps_quote(f'"{detached}"')
    gui = _sleeper(tag, "gui", ready=programs.files["gui"])
    waited = _sleeper(tag, "waited", ignore_break=True, ready=programs.files["waited"])
    command = (
        f"Start-Process '{PYTHON}' -ArgumentList '-c', {detached} -WindowStyle Hidden; "
        f"& '{PYTHONW}' -c {utils.ps_quote(gui)}; "
        f"Start-Sleep -Milliseconds 500; "
        f"& '{PYTHON}' -c {utils.ps_quote(waited)}"
    )
    # A failure shows this log, with the programs that kill_command_tree() left running.
    caplog.set_level(logging.DEBUG, logger=utils.logger.name)

    # On a busy machine the programs may need longer than the timeout to start
    # (#820). Nothing was tested then, so try again with more time.
    for timeout in (3, 15, 45):
        timeout_at = time.time() + timeout
        started = time.monotonic()
        with programs:
            output, status = PowerShellExecutor.execute_command(command, timeout=timeout)
            elapsed = time.monotonic() - started
        if programs.started_before(timeout_at):
            break
        _kill_tagged(tag)
    else:
        pytest.fail(f"PowerShell did not start the programs in time: {output}")
    time.sleep(0.5)

    assert "timed out" in output, output
    if elapsed < timeout + 2:
        pytest.skip("PowerShell ended on CTRL_BREAK, so the force kill did not run")
    assert programs.state("start-process") == "running", "Start-Process program was ended"
    assert programs.state("gui") == "running", "GUI program was ended"
    assert programs.state("waited") != "running", "console program the command ran survived"


@needs_pythonw
def test_descendants_of_a_waited_for_program_end_with_it(tag: str) -> None:
    # A console program the command runs may start GUI helpers (a test runner
    # starting a headless browser); those are part of its work and end with it.
    # The shell stands in for PowerShell: it runs the runner in its own
    # console and waits for it, as PowerShell does for a console program.
    helper = _sleeper(tag, "helper")
    runner = (
        "import subprocess, time; "
        f"subprocess.Popen([r'{PYTHONW}', '-c', {helper!r}]); "
        f"time.sleep(60)  # {tag}-runner"
    )
    shell_code = f"import subprocess; subprocess.Popen([r'{PYTHON}', '-c', {runner!r}]).wait()"
    shell = subprocess.Popen([PYTHON, "-c", shell_code], creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        deadline = time.monotonic() + 10
        while not _alive(tag, "helper"):
            assert time.monotonic() < deadline, "helper did not start"
            time.sleep(0.1)

        utils.kill_command_tree(shell.pid)
        time.sleep(0.5)

        assert not _alive(tag, "runner")
        assert not _alive(tag, "helper")
    finally:
        shell.kill()


def test_missing_process_is_ignored() -> None:
    finished = subprocess.Popen([PYTHON, "-c", "pass"], creationflags=subprocess.CREATE_NO_WINDOW)
    finished.wait()
    utils.kill_command_tree(finished.pid)


@pytest.mark.parametrize("post_kill_times_out", [False, True])
def test_force_kill_preserves_original_timeout_exception(
    monkeypatch: pytest.MonkeyPatch, post_kill_times_out: bool
) -> None:
    cmd = ["pwsh", "-Command", "Start-Sleep 60"]
    killed_pids: list[int] = []
    signals: list[int] = []

    class FakePopen:
        def __init__(self, args, **kwargs) -> None:
            self.args = args
            self.pid = 424242
            self.stdin = None
            self.stdout = io.BytesIO(b"partial stdout")
            self.stderr = io.BytesIO(b"partial stderr")
            self._wait_calls = 0

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def send_signal(self, sig: int) -> None:
            signals.append(sig)

        def wait(self, timeout: float | None = None) -> int:
            self._wait_calls += 1
            if self._wait_calls in (1, 2):
                raise subprocess.TimeoutExpired(self.args, timeout)
            if post_kill_times_out:
                raise subprocess.TimeoutExpired(self.args, timeout)
            return 1

    monkeypatch.setattr(utils.subprocess, "Popen", FakePopen)
    monkeypatch.setattr(utils, "kill_command_tree", killed_pids.append)
    monkeypatch.setattr(utils, "check_pid_exists", lambda pid: True)

    with pytest.raises(subprocess.TimeoutExpired) as exc_info:
        utils.run_with_graceful_timeout(cmd, capture_output=True, timeout=12.5, grace_period=0.5)

    exc = exc_info.value
    assert exc.cmd == cmd
    assert exc.timeout == 12.5
    assert exc.stdout == b"partial stdout"
    assert exc.stderr == b"partial stderr"
    assert exc.__cause__ is None
    assert exc.__suppress_context__ is True
    assert any(
        "killed after failing to exit gracefully within 0.5 seconds" in n for n in exc.__notes__
    )
    assert signals == [signal.CTRL_BREAK_EVENT]
    assert killed_pids == [424242]


def test_graceful_ctrl_break_preserves_original_timeout_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cmd = ["pwsh", "-Command", "Start-Sleep 60"]
    killed_pids: list[int] = []
    signals: list[int] = []

    class FakePopen:
        def __init__(self, args, **kwargs) -> None:
            self.args = args
            self.pid = 424243
            self.stdin = None
            self.stdout = io.BytesIO(b"graceful stdout")
            self.stderr = io.BytesIO(b"")
            self._wait_calls = 0

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def send_signal(self, sig: int) -> None:
            signals.append(sig)

        def wait(self, timeout: float | None = None) -> int:
            self._wait_calls += 1
            if self._wait_calls == 1:
                raise subprocess.TimeoutExpired(self.args, timeout)
            return 0

    monkeypatch.setattr(utils.subprocess, "Popen", FakePopen)
    monkeypatch.setattr(utils, "kill_command_tree", killed_pids.append)

    with pytest.raises(subprocess.TimeoutExpired) as exc_info:
        utils.run_with_graceful_timeout(cmd, capture_output=True, timeout=12.5, grace_period=0.5)

    exc = exc_info.value
    assert exc.cmd == cmd
    assert exc.timeout == 12.5
    assert exc.stdout == b"graceful stdout"
    assert exc.stderr == b""
    assert any("graceful CTRL_BREAK shutdown" in n for n in exc.__notes__)
    assert signals == [signal.CTRL_BREAK_EVENT]
    assert killed_pids == []
