import subprocess
from pathlib import Path
from unittest.mock import Mock

from click.testing import CliRunner
import pytest

from windows_mcp.__main__ import main
import windows_mcp.__main__ as cli


def test_resolve_program_uses_running_interpreter(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli.sys, "executable", "C:\\Tools\\python.exe")

    assert cli._resolve_program() == ["C:\\Tools\\python.exe", "-m", "windows_mcp"]


def test_install_writes_start_script_and_creates_task(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    runner = CliRunner()
    monkeypatch.setattr(cli, "CONFIG_DIR", tmp_path)
    start_script = tmp_path / "start server.cmd"
    monkeypatch.setattr(cli, "_START_SCRIPT_PATH", start_script)
    monkeypatch.setattr(cli.sys, "executable", "C:\\Program Files\\Python\\python.exe")

    calls: list[tuple[str, ...]] = []
    registrations: list[tuple[str, str]] = []

    def fake_schtasks(*args: str) -> Mock:
        calls.append(args)
        if args[:2] == ("/Query", "/TN"):
            return Mock(
                returncode=1,
                stdout="",
                stderr="ERROR: The system cannot find the file specified.",
            )
        return Mock(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(cli, "_schtasks", fake_schtasks)
    monkeypatch.setattr(
        cli,
        "_register_task_powershell",
        lambda task_name, script_path: (
            registrations.append((task_name, script_path))
            or Mock(returncode=0, stdout="", stderr="")
        ),
    )

    result = runner.invoke(
        main,
        ["install", "--transport", "sse", "--host", "127.0.0.1", "--port", "9000"],
    )

    assert result.exit_code == 0, result.output
    script = start_script.read_text(encoding="utf-8")
    assert (
        '"C:\\Program Files\\Python\\python.exe" -m windows_mcp serve --transport sse '
        "--host 127.0.0.1 --port 9000"
    ) in script
    assert '1>>"' in script
    assert '2>>"' in script
    assert registrations == [(cli._TASK_NAME, str(start_script))]
    assert ("/Run", "/TN", cli._TASK_NAME) in calls


def test_forced_install_stops_the_running_server_first(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Deleting a task does not stop its program, which would keep the port and old settings."""
    start_script = tmp_path / "start-server.cmd"
    start_script.write_text("old", encoding="utf-8")
    monkeypatch.setattr(cli, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(cli, "_START_SCRIPT_PATH", start_script)
    calls: list[str] = []
    script_at_end: list[str] = []

    def fake_schtasks(*args: str) -> Mock:
        calls.append(args[0])
        if args[0] == "/End":
            script_at_end.append(start_script.read_text(encoding="utf-8"))
        return Mock(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(cli, "_schtasks", fake_schtasks)
    monkeypatch.setattr(
        cli,
        "_register_task_powershell",
        lambda *args: calls.append("register") or Mock(returncode=0),
    )

    result = CliRunner().invoke(main, ["install", "--force"])

    assert result.exit_code == 0, result.output
    assert calls == ["/Query", "/End", "/Delete", "register", "/Run"]
    # cmd.exe reads a batch file while it runs, so the script may only change after the stop.
    assert script_at_end == ["old"]


def test_task_has_no_time_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    """Task Scheduler stops a task after 72 hours unless the limit is turned off."""
    commands: list[str] = []
    monkeypatch.setattr(
        cli, "_run_console_tool", lambda args: commands.append(args[-1]) or Mock(returncode=0)
    )
    cli._register_task_powershell("task", "C:\\start-server.cmd")
    settings = next(part for part in commands[0].split(";") if part.startswith("$set"))

    # Only builds the settings object; nothing is registered.
    result = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command"]
        + [f"{settings}; $set.ExecutionTimeLimit"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.stdout.strip() == "PT0S", result.stderr


def test_uninstall_removes_task_and_wrapper(monkeypatch, tmp_path):
    runner = CliRunner()
    start_script = tmp_path / "start-server.cmd"
    start_script.write_text("@echo off\n", encoding="utf-8")

    monkeypatch.setattr(cli, "_START_SCRIPT_PATH", start_script)

    calls = []

    def fake_schtasks(*args: str):
        calls.append(args)
        if args[:2] == ("/End", "/TN"):
            return Mock(returncode=0, stdout="", stderr="")
        return Mock(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(cli, "_schtasks", fake_schtasks)

    result = runner.invoke(main, ["uninstall"])

    assert result.exit_code == 0, result.output
    assert not start_script.exists()
    assert ("/End", "/TN", cli._TASK_NAME) in calls
    assert ("/Delete", "/TN", cli._TASK_NAME, "/F") in calls
