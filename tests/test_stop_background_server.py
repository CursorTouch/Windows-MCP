"""install --force and uninstall stop the server itself, not only its scheduled task.

"schtasks /End" ends conhost.exe, which the task starts. The cmd.exe and the server under it
keep running, and the server keeps its port. The processes here are real and are started like
the task starts them, but no task is registered: a fake "schtasks /End" ends conhost.exe.
"""

import socket
import subprocess
import sys
import time
from contextlib import suppress
from pathlib import Path
from unittest.mock import Mock

import psutil
import pytest
from click.testing import CliRunner

import windows_mcp.__main__ as cli

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Task Scheduler")

SERVER = """
import pathlib, socket, subprocess, sys, time
listener = socket.create_server(("127.0.0.1", 0))
# With a console of its own, as it could not start while the shared one goes away.
app = subprocess.Popen(
    ["ping", "-n", "60", "127.0.0.1"],
    stdout=subprocess.DEVNULL,
    creationflags=subprocess.CREATE_NO_WINDOW,
)
port_file = pathlib.Path(sys.argv[1])
port_file.with_suffix(".tmp").write_text(f"{listener.getsockname()[1]} {app.pid}")
port_file.with_suffix(".tmp").rename(port_file)
time.sleep(60)
"""


def _is_listening(port: int) -> bool:
    try:
        socket.create_connection(("127.0.0.1", port), timeout=1).close()
    except OSError:
        return False
    return True


class BackgroundServer:
    task_exists = True

    def __init__(self, folder: Path):
        program = folder / "server.py"
        program.write_text(SERVER, encoding="utf-8")
        port_file = folder / "port.txt"
        args = [sys.executable, str(program), str(port_file)]
        cli._START_SCRIPT_PATH.write_text(cli._build_start_script(args), encoding="utf-8")
        self.conhost = subprocess.Popen(
            f"conhost.exe {cli._headless_task_argument(str(cli._START_SCRIPT_PATH))}",
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        deadline = time.monotonic() + 30
        while not port_file.exists():
            assert time.monotonic() < deadline, "the stand-in server did not start"
            time.sleep(0.05)
        self.port, app_pid = map(int, port_file.read_text().split())
        self.app = psutil.Process(app_pid)
        self.processes = psutil.Process(self.conhost.pid).children(recursive=True)

    def schtasks(self, *args: str) -> Mock:
        if args[0] == "/Delete":
            self.listening_at_delete = _is_listening(self.port)
            self.task_exists = False
        if args[0] == "/End" and not self.task_exists:
            return Mock(returncode=1, stdout="", stderr="")
        if args[0] == "/End":
            self.conhost.kill()
            self.conhost.wait(10)
        if args[0] == "/Run":
            self.listening_at_run = _is_listening(self.port)
        return Mock(returncode=0, stdout="", stderr="")


@pytest.fixture
def server(monkeypatch, tmp_path):
    folder = tmp_path / "profile folder"
    folder.mkdir()
    monkeypatch.setattr(cli, "CONFIG_DIR", folder)
    monkeypatch.setattr(cli, "_START_SCRIPT_PATH", folder / "start-server.cmd")
    monkeypatch.setattr(cli, "_register_task_powershell", lambda *args: Mock(returncode=0))
    server = BackgroundServer(folder)
    monkeypatch.setattr(cli, "_schtasks", server.schtasks)
    yield server
    for process in server.processes:
        with suppress(psutil.NoSuchProcess):
            process.kill()
    server.conhost.kill()
    server.conhost.wait(10)


def test_forced_install_frees_the_port_before_the_new_server_starts(server):
    result = CliRunner().invoke(cli.main, ["install", "--force"])

    assert result.exit_code == 0, result.output
    assert server.listening_at_run is False
    assert server.app.is_running(), "a program that the server opened was closed"


def test_uninstall_stops_the_server(server):
    result = CliRunner().invoke(cli.main, ["uninstall"])

    assert result.exit_code == 0, result.output
    assert "Stopped the running server." in result.output
    assert not _is_listening(server.port)
    assert server.app.is_running(), "a program that the server opened was closed"
    # Once the task is deleted, "schtasks /End" can't end its conhost.exe any more.
    assert server.conhost.poll() is not None
    # Run through the server's own PowerShell tool, the command loses its output with it.
    assert server.listening_at_delete


def test_uninstall_stops_a_server_whose_task_already_ended(server, monkeypatch):
    server.conhost.kill()
    server.conhost.wait(10)
    monkeypatch.setattr(cli, "_schtasks", lambda *args: Mock(returncode=1, stdout="", stderr=""))

    result = CliRunner().invoke(cli.main, ["uninstall"])

    assert "Stopped the running server." in result.output
    assert not _is_listening(server.port)


def test_other_command_prompts_keep_running(server):
    """Only the cmd.exe that runs the start script counts, not one that mentions it."""
    other = subprocess.Popen(
        f'cmd.exe /c "echo {cli._START_SCRIPT_PATH} >nul & ping -n 30 127.0.0.1 >nul"',
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    try:
        CliRunner().invoke(cli.main, ["uninstall"])
        assert other.poll() is None
    finally:
        for process in [*psutil.Process(other.pid).children(recursive=True), other]:
            process.kill()


def test_server_that_cannot_be_stopped_is_reported(server, monkeypatch):
    def denied(self):
        raise psutil.AccessDenied(self.pid)

    with monkeypatch.context() as patch:
        patch.setattr(psutil.Process, "kill", denied)
        patch.setattr(cli, "_STOP_TIMEOUT", 0.2)
        result = CliRunner().invoke(cli.main, ["uninstall"])

    assert "Stopped the running server." not in result.output
    assert "Could not stop the running server" in result.output
