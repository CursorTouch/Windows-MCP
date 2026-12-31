"""While Windows asks for administrator rights (UAC), the answers say so."""

import subprocess
from unittest.mock import MagicMock

import pytest

import windows_mcp.__main__ as main_module
from windows_mcp.desktop import control, control_win32
from windows_mcp.desktop.service import Desktop
from windows_mcp.powershell import service as powershell_service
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
    assert control_win32.missing_desktop_reason() is None


def test_a_uac_question_is_named(no_desktop) -> None:
    no_desktop.append((1, 20, "consent.exe", None))
    assert "administrator rights (UAC)" in control_win32.missing_desktop_reason()


def test_a_uac_question_of_another_session_does_not_count(no_desktop) -> None:
    no_desktop.append((2, 20, "consent.exe", None))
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


def test_powershell_timeout_mentions_uac_when_desktop_is_hidden(no_desktop, monkeypatch) -> None:
    no_desktop.append((1, 20, "consent.exe", None))
    monkeypatch.setattr(
        powershell_service,
        "run_with_graceful_timeout",
        MagicMock(side_effect=subprocess.TimeoutExpired(cmd="pwsh", timeout=5)),
    )
    message, status = powershell_service.PowerShellExecutor().execute_command(
        "Start-Process cmd -Verb RunAs -Wait", timeout=5
    )
    assert status == powershell_service.COMMAND_TIMED_OUT
    assert "(UAC)" in message


def test_app_launch_without_window_mentions_uac_when_desktop_is_hidden(
    no_desktop, monkeypatch
) -> None:
    no_desktop.append((1, 20, "consent.exe", None))
    desktop = object.__new__(Desktop)
    monkeypatch.setattr(desktop, "get_controls_handles", lambda: set())
    monkeypatch.setattr(desktop, "launch_app", lambda name: ("", 0, 1234))
    monkeypatch.setattr(desktop, "_wait_for_launched_window", lambda *args: None)
    monkeypatch.setattr(desktop, "_host_windows_suffix", lambda: "")
    message = desktop.app(mode="launch", name="regedit")
    assert "window not detected yet" in message
    assert "(UAC)" in message


def test_a_failed_lookup_never_raises(no_desktop, monkeypatch) -> None:
    lookup = MagicMock(side_effect=OSError("access denied"))
    monkeypatch.setattr(control_win32.win32ts, "WTSEnumerateProcesses", lookup)
    assert control_win32.missing_desktop_reason() is None
