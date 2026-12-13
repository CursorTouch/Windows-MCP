import sys
from unittest.mock import Mock

import pytest

if sys.platform != "win32":
    pytest.skip(reason="Desktop imports Windows-only pywin32 modules", allow_module_level=True)

from windows_mcp.desktop import service
from windows_mcp.desktop.service import Desktop

HANDLES_TO_PIDS = {12345: 6789, 55555: 6789, 999: 111}


@pytest.fixture
def launch_desktop(monkeypatch):
    desktop = Desktop.__new__(Desktop)
    desktop.launch_app = Mock(return_value=("", 0, 6789))

    window = Mock()
    window.Exists.return_value = True
    window.NativeWindowHandle = 12345
    monkeypatch.setattr(service.uia, "WindowControl", Mock(return_value=window))
    monkeypatch.setattr(service.win32gui, "GetForegroundWindow", lambda: 12345)
    monkeypatch.setattr(
        service.win32process,
        "GetWindowThreadProcessId",
        lambda handle: (0, HANDLES_TO_PIDS[handle]),
    )

    clock = {"elapsed": 0.0, "sleeps": []}

    def sleep(seconds):
        clock["sleeps"].append(seconds)
        clock["elapsed"] += seconds

    monkeypatch.setattr(service, "perf_counter", lambda: clock["elapsed"])
    monkeypatch.setattr(service, "sleep", sleep)
    return desktop, window, clock


def test_launch_reports_success_when_the_window_is_foreground(launch_desktop):
    desktop, _, clock = launch_desktop

    assert desktop.app("launch", name="Notepad") == "Notepad launched."
    assert clock["sleeps"] == []


def test_launch_reports_success_when_another_window_of_the_app_is_foreground(
    launch_desktop, monkeypatch
):
    desktop, _, _ = launch_desktop
    # WindowControl(ProcessId) found handle 12345, but the app's window 55555 is in front.
    monkeypatch.setattr(service.win32gui, "GetForegroundWindow", lambda: 55555)

    assert desktop.app("launch", name="Notepad") == "Notepad launched."


def test_launch_reports_when_the_window_opens_behind_the_foreground(launch_desktop, monkeypatch):
    desktop, _, clock = launch_desktop
    monkeypatch.setattr(service.win32gui, "GetForegroundWindow", lambda: 999)

    response = desktop.app("launch", name="Notepad")

    assert response == "Notepad launched, but it is not in the foreground."
    assert 1.0 <= clock["elapsed"] <= 1.05


def test_launch_waits_for_a_delayed_foreground(launch_desktop, monkeypatch):
    desktop, _, clock = launch_desktop
    foreground = Mock(side_effect=[0, 999, 12345])
    monkeypatch.setattr(service.win32gui, "GetForegroundWindow", foreground)

    assert desktop.app("launch", name="Notepad") == "Notepad launched."
    assert foreground.call_count == 3
    assert 0 < clock["elapsed"] < 1.0


def test_launch_without_a_pid_checks_the_title_matched_window(launch_desktop, monkeypatch):
    desktop, window, _ = launch_desktop
    desktop.launch_app.return_value = ("", 0, 0)
    monkeypatch.setattr(service.win32gui, "GetForegroundWindow", lambda: 999)

    response = desktop.app("launch", name="Notepad")

    assert response == "Notepad launched, but it is not in the foreground."
    assert service.uia.WindowControl.call_args.kwargs.get("RegexName")


def test_launch_keeps_the_not_detected_message_when_no_window_appears(launch_desktop):
    desktop, window, clock = launch_desktop
    window.Exists.return_value = False

    assert desktop.app("launch", name="Notepad") == (
        "Launching Notepad sent, but window not detected yet."
    )
    assert clock["sleeps"] == []


def test_launch_still_reports_success_when_the_window_vanishes_before_the_check(
    launch_desktop, monkeypatch
):
    desktop, _, _ = launch_desktop

    class VanishedWindow:
        def Exists(self, **kwargs):
            return True

        @property
        def NativeWindowHandle(self):
            raise RuntimeError("window closed")

    monkeypatch.setattr(service.uia, "WindowControl", Mock(return_value=VanishedWindow()))

    assert desktop.app("launch", name="Notepad") == "Notepad launched."
