"""While Windows asks for administrator rights (UAC), the answers say so."""

import itertools
import subprocess
import threading
import time
from unittest.mock import MagicMock

import pytest

import windows_mcp.__main__ as main_module
from windows_mcp.desktop import control, control_win32, service
from windows_mcp.desktop.service import Desktop
from windows_mcp.powershell import COMMAND_TIMED_OUT, PowerShellExecutor
from windows_mcp.powershell import service as powershell
from windows_mcp.tools import snapshot


@pytest.fixture
def no_desktop(monkeypatch):
    """The normal desktop is not on screen. Returns the list of processes to fill."""
    processes = [(1, 10, "explorer.exe", None)]
    monkeypatch.setattr(control_win32, "_interactive_desktop", lambda: False)
    monkeypatch.setattr(control_win32.win32ts, "ProcessIdToSessionId", lambda pid: 1)
    monkeypatch.setattr(control_win32.win32ts, "WTSEnumerateProcesses", lambda: processes)
    return processes


def test_there_is_no_reason_while_the_desktop_is_on_screen(monkeypatch) -> None:
    monkeypatch.setattr(control_win32, "_interactive_desktop", lambda: True)
    assert control_win32.uac_reason() is None
    assert control_win32.missing_desktop_reason() is None


def test_a_uac_question_is_named(no_desktop) -> None:
    no_desktop.append((1, 20, "consent.exe", None))
    reason = control_win32.missing_desktop_reason()
    assert reason is not None
    assert "administrator rights (UAC)" in reason
    assert "go on afterwards" in reason


def test_a_uac_question_of_another_session_does_not_count(no_desktop) -> None:
    no_desktop.append((2, 20, "consent.exe", None))
    assert control_win32.uac_reason() is None
    assert "locked or disconnected" in control_win32.missing_desktop_reason()


def test_the_status_of_a_refused_call_names_the_question(no_desktop, monkeypatch) -> None:
    no_desktop.append((1, 20, "consent.exe", None))
    owner = control.ControlCoordinator()
    monkeypatch.setattr(owner, "_watch", lambda: owner._stop.wait())
    monkeypatch.setattr(control, "_interactive_desktop", lambda: False)
    owner.start()
    try:
        with pytest.raises(control.ControlBlocked) as error:
            owner.begin_call("Click")
        assert "(UAC)" in error.value.status["reason"]
    finally:
        owner.stop()


async def test_screenshot_names_the_question_instead_of_try_again(no_desktop, monkeypatch) -> None:
    no_desktop.append((1, 20, "consent.exe", None))
    failure = MagicMock(side_effect=OSError("screen grab failed"))
    monkeypatch.setattr(snapshot, "capture_desktop_state", failure)
    monkeypatch.setattr(main_module, "desktop", MagicMock())
    (answer,) = await main_module.screenshot_tool()
    assert "(UAC)" in answer and "Please try again" not in answer


async def test_snapshot_adds_warning_when_uac_hides_desktop(no_desktop, monkeypatch) -> None:
    no_desktop.append((1, 20, "consent.exe", None))
    monkeypatch.setattr(
        snapshot, "capture_desktop_state", MagicMock(return_value={"screenshot_bytes": b""})
    )
    monkeypatch.setattr(
        snapshot, "build_snapshot_response", MagicMock(return_value=["Desktop state"])
    )
    monkeypatch.setattr(main_module, "desktop", MagicMock())
    (answer,) = await main_module.state_tool()
    assert answer.startswith("Warning: ")
    assert "(UAC)" in answer
    assert "Desktop state" in answer


async def test_snapshot_error_names_the_question_instead_of_try_again(
    no_desktop, monkeypatch
) -> None:
    no_desktop.append((1, 20, "consent.exe", None))
    failure = MagicMock(side_effect=OSError("capture failed"))
    monkeypatch.setattr(snapshot, "capture_desktop_state", failure)
    monkeypatch.setattr(main_module, "desktop", MagicMock())
    (answer,) = await main_module.state_tool()
    assert "(UAC)" in answer and "Please try again" not in answer


def test_a_failed_lookup_never_raises(no_desktop, monkeypatch) -> None:
    lookup = MagicMock(side_effect=OSError("access denied"))
    monkeypatch.setattr(control_win32.win32ts, "WTSEnumerateProcesses", lookup)
    assert control_win32.uac_reason() is None
    assert "locked or disconnected" in control_win32.missing_desktop_reason()


def test_a_command_that_waits_for_the_question_says_so(no_desktop, monkeypatch) -> None:
    no_desktop.append((1, 20, "consent.exe", None))
    timeout = MagicMock(side_effect=subprocess.TimeoutExpired(["powershell"], 5))
    monkeypatch.setattr(powershell, "run_with_graceful_timeout", timeout)
    message, status = PowerShellExecutor.execute_command("Start-Process x -Verb RunAs", 5)
    assert status == COMMAND_TIMED_OUT
    assert "timed out" in message and "(UAC)" in message


def test_powershell_timeout_stays_quiet_without_uac(no_desktop, monkeypatch) -> None:
    timeout = MagicMock(side_effect=subprocess.TimeoutExpired(["powershell"], 5))
    monkeypatch.setattr(powershell, "run_with_graceful_timeout", timeout)
    message, status = PowerShellExecutor.execute_command("Start-Sleep 60", 5)
    assert status == COMMAND_TIMED_OUT
    assert "(UAC)" not in message
    assert "locked or disconnected" not in message


def test_a_launched_program_that_waits_for_the_question_says_so(no_desktop, monkeypatch) -> None:
    no_desktop.append((1, 20, "consent.exe", None))
    desktop = Desktop.__new__(Desktop)
    monkeypatch.setattr(desktop, "get_controls_handles", lambda: [])
    monkeypatch.setattr(desktop, "launch_app", lambda name: ("", 0, 0))
    monkeypatch.setattr(desktop, "_wait_for_launched_window", lambda *args: None)
    answer = desktop.app("launch", name="setup")
    assert answer.startswith("Launching Setup sent.") and "(UAC)" in answer


def test_launch_answers_while_windows_waits_for_the_question(no_desktop, monkeypatch) -> None:
    # ShellExecuteEx does not return before somebody has answered.
    no_desktop.append((1, 20, "consent.exe", None))
    answered = threading.Event()
    monkeypatch.setattr(service.shell, "ShellExecuteEx", lambda **_: answered.wait(10))
    desktop = Desktop.__new__(Desktop)
    monkeypatch.setattr(desktop, "get_apps_from_start_menu", lambda: {"setup": r"C:\setup.exe"})
    monkeypatch.setattr(service, "find_app_name", lambda name, apps: "setup")
    try:
        answer, status, pid = desktop.launch_app("setup")
    finally:
        answered.set()
    assert answer.startswith("Launching Setup sent.") and "(UAC)" in answer
    assert (status, pid) == (1, 0)


def test_launch_stops_waiting_after_ten_seconds_without_uac(no_desktop, monkeypatch) -> None:
    answered = threading.Event()
    monkeypatch.setattr(service.shell, "ShellExecuteEx", lambda **_: answered.wait(10))
    monkeypatch.setattr(service, "_own_questions", lambda: [])
    ticks = itertools.chain([0.0], itertools.repeat(10.0))
    monkeypatch.setattr(service, "perf_counter", lambda: next(ticks))
    desktop = Desktop.__new__(Desktop)
    monkeypatch.setattr(desktop, "get_apps_from_start_menu", lambda: {"setup": r"C:\setup.exe"})
    monkeypatch.setattr(service, "find_app_name", lambda name, apps: "setup")
    try:
        answer, status, pid = desktop.launch_app("setup")
    finally:
        answered.set()
    assert (
        answer
        == "Launching Setup sent. Windows has not started it yet and may be asking something. Check Screenshot."
    )
    assert (status, pid) == (1, 0)


def test_a_question_of_the_shell_is_named_and_brought_to_the_front(monkeypatch) -> None:
    answered = threading.Event()
    monkeypatch.setattr(service.shell, "ShellExecuteEx", lambda **_: answered.wait(10))
    monkeypatch.setattr(service, "uac_reason", lambda: None)
    dialogs = itertools.chain([[]], itertools.repeat([700]))
    monkeypatch.setattr(service, "_own_questions", lambda: next(dialogs))
    to_front = MagicMock()
    monkeypatch.setattr(service.win32gui, "GetWindowText", lambda handle: "Security Warning")
    monkeypatch.setattr(service.win32gui, "SetWindowPos", to_front)
    try:
        answer = service._shell_execute(r"C:\setup.exe")
    finally:
        answered.set()
    assert isinstance(answer, str)
    assert "'Security Warning'" in answer
    assert to_front.call_args.args[:2] == (700, service.win32con.HWND_TOPMOST)


def test_the_question_of_an_earlier_launch_is_not_taken_for_its_own(monkeypatch) -> None:
    monkeypatch.setattr(service, "_own_questions", lambda: [700])
    monkeypatch.setattr(service, "uac_reason", lambda: None)
    started = {"hProcess": None}
    monkeypatch.setattr(service.shell, "ShellExecuteEx", lambda **_: time.sleep(0.5) or started)
    assert service._shell_execute(r"C:\second.exe") is started
