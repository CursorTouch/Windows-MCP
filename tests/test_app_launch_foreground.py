"""App(mode="launch") must say when the new window did not come to the foreground (#732).

Windows can open a launched app behind the current foreground window. The launch used to
report "launched" as soon as a window existed, and the next Type or Click then reached
whatever was in front. Nothing here touches the real desktop: the window lookup, the
foreground window and the clock are stand-ins.
"""

import sys
from itertools import count
from types import SimpleNamespace

import pytest

if sys.platform == "win32":
    from windows_mcp.desktop import service
    from windows_mcp.desktop.service import Desktop
else:
    pytestmark = pytest.mark.skip(reason="Desktop imports Windows-only pywin32 modules")

APP_HANDLE = 1001
OTHER_HANDLE = 2002
APP_PID = 4321
OTHER_PID = 8765


class FakeWindow:
    def __init__(self, exists: bool, handle: int = APP_HANDLE) -> None:
        self._exists = exists
        self.NativeWindowHandle = handle

    def Exists(self, maxSearchSeconds: float = 0) -> bool:
        return self._exists


@pytest.fixture
def desktop(monkeypatch: pytest.MonkeyPatch):
    desktop = Desktop.__new__(Desktop)
    monkeypatch.setattr(desktop, "launch_app", lambda name: ("", 0, APP_PID))
    monkeypatch.setattr(desktop, "get_controls_handles", lambda: [OTHER_HANDLE])
    # A fake clock that moves on every read, so a window that never comes forward times out
    # at once instead of after a real second.
    ticks = count()
    monkeypatch.setattr(service, "perf_counter", lambda: next(ticks) * 0.3)
    monkeypatch.setattr(service, "sleep", lambda _seconds: None)
    pids = {APP_HANDLE: APP_PID, OTHER_HANDLE: OTHER_PID}
    monkeypatch.setattr(
        service.win32process, "GetWindowThreadProcessId", lambda handle: (0, pids[handle])
    )
    return desktop


def _foreground(monkeypatch: pytest.MonkeyPatch, *handles: int) -> None:
    """The foreground window on each successive read; the last one repeats."""
    reads = list(handles)
    monkeypatch.setattr(
        service.win32gui,
        "GetForegroundWindow",
        lambda: reads.pop(0) if len(reads) > 1 else reads[0],
    )


def _windows(monkeypatch: pytest.MonkeyPatch, by_pid: bool, by_name: bool = False) -> None:
    monkeypatch.setattr(service.uia, "WindowControl", lambda ProcessId: FakeWindow(by_pid))
    listed = [SimpleNamespace(name="Untitled - Notepad", handle=APP_HANDLE, is_browser=False)]
    monkeypatch.setattr(Desktop, "get_windows", lambda self: (listed if by_name else [], set()))


def test_launch_in_the_foreground_reports_launched(monkeypatch, desktop) -> None:
    _windows(monkeypatch, by_pid=True)
    _foreground(monkeypatch, APP_HANDLE)

    assert desktop.app("launch", name="notepad") == "Notepad launched."


def test_launch_behind_another_window_says_so_and_names_the_fix(monkeypatch, desktop) -> None:
    _windows(monkeypatch, by_pid=True)
    _foreground(monkeypatch, OTHER_HANDLE)

    result = desktop.app("launch", name="notepad")

    assert result.startswith("Notepad launched, but its window is not in the foreground.")
    assert 'App(mode="switch", name="notepad")' in result


def test_launch_that_reaches_the_foreground_a_moment_later_counts(monkeypatch, desktop) -> None:
    _windows(monkeypatch, by_pid=True)
    _foreground(monkeypatch, OTHER_HANDLE, OTHER_HANDLE, APP_HANDLE)

    assert desktop.app("launch", name="notepad") == "Notepad launched."


def test_another_window_of_the_launched_process_counts_as_foreground(monkeypatch, desktop) -> None:
    # A splash screen or first-run dialog of the app is in front; the app owns the foreground.
    _windows(monkeypatch, by_pid=True)
    monkeypatch.setattr(
        service.win32process,
        "GetWindowThreadProcessId",
        lambda handle: (0, APP_PID if handle in (APP_HANDLE, OTHER_HANDLE) else 1),
    )
    _foreground(monkeypatch, OTHER_HANDLE)

    assert desktop.app("launch", name="notepad") == "Notepad launched."


def test_launch_found_by_name_is_checked_too(monkeypatch, desktop) -> None:
    _windows(monkeypatch, by_pid=False, by_name=True)
    _foreground(monkeypatch, OTHER_HANDLE)

    assert "not in the foreground" in desktop.app("launch", name="notepad")


def test_no_window_keeps_the_existing_message_and_skips_the_foreground_check(
    monkeypatch, desktop
) -> None:
    _windows(monkeypatch, by_pid=False, by_name=False)
    _foreground(monkeypatch, OTHER_HANDLE)
    monkeypatch.setattr(
        desktop,
        "_wait_until_foreground",
        lambda handle: pytest.fail("the foreground is only checked once a window exists"),
    )

    assert (
        desktop.app("launch", name="notepad")
        == "Launching Notepad sent, but window not detected yet."
    )


def test_a_window_that_vanished_has_no_owner_to_match(monkeypatch, desktop) -> None:
    # The lookup raises once the window is gone; only the exact handle can then count, so a
    # different foreground window is reported as in front instead of raising.
    _windows(monkeypatch, by_pid=True)

    def owner(handle):
        raise service.win32gui.error(1400, "GetWindowThreadProcessId", "Invalid window handle.")

    monkeypatch.setattr(service.win32process, "GetWindowThreadProcessId", owner)
    _foreground(monkeypatch, OTHER_HANDLE)

    assert "not in the foreground" in desktop.app("launch", name="notepad")
