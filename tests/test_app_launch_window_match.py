"""App(mode="launch") must not take another program's window for the one it launched.

A window counted as the launched one as soon as its title contained the name, also inside
another word: launching Word was reported as done because of a "Password reset" page, and
what was typed next went there. No real window is touched here: the windows, the clock and
the launch are made up.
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


def _launch(
    monkeypatch, name: str, before: list[str], after: list[str], file_name: str = "other.exe"
) -> tuple[str, str | None]:
    """Launch *name* and return the answer and the title of the window it was about.

    *before* and *after* are the titles of the open windows, front first. The windows
    change to *after* at the third look, as an app needs a moment to open its window.
    Windows outside a browser belong to the process *file_name*.
    """
    handles = {title: handle for handle, title in enumerate(dict.fromkeys(before + after), 1)}
    ticks, looks = count(), count()
    now = SimpleNamespace(titles=before)
    found: list[int] = []

    def get_windows(self):
        now.titles = after if next(looks) >= 2 else before
        return [
            SimpleNamespace(name=t, handle=handles[t], is_browser=t.endswith("Google Chrome"))
            for t in now.titles
        ], set()

    monkeypatch.setattr(service, "perf_counter", lambda: next(ticks) * 0.3)
    monkeypatch.setattr(service, "sleep", lambda _seconds: None)
    monkeypatch.setattr(service.win32gui, "GetForegroundWindow", lambda: handles[now.titles[0]])
    monkeypatch.setattr(Desktop, "get_windows", get_windows)
    open_before = [handles[title] for title in before]
    monkeypatch.setattr(Desktop, "get_controls_handles", lambda self: open_before)
    monkeypatch.setattr(Desktop, "launch_app", lambda self, name: ("", 0, 0))
    monkeypatch.setattr(Desktop, "_window_pid", staticmethod(lambda handle: handle))
    browsers = {handle for title, handle in handles.items() if title.endswith("Google Chrome")}
    monkeypatch.setattr(
        service,
        "_window_process_name",
        lambda handle: "chrome.exe" if handle in browsers else file_name,
    )
    wait = Desktop._wait_until_foreground
    monkeypatch.setattr(
        Desktop,
        "_wait_until_foreground",
        lambda self, handle: found.append(handle) or wait(self, handle),
    )

    answer = Desktop.__new__(Desktop).app("launch", name=name)
    return answer, next((title for title, handle in handles.items() if handle in found), None)


@pytest.mark.parametrize(
    ("name", "open_window", "new_window"),
    [
        ("Word", "Password reset - Google Chrome", "Document1 - Word"),
        ("Word", "Word tips - Google Chrome", "Document1 - Word"),
        ("Notepad", "*new 1 - Notepad++", "Untitled - Notepad"),
        ("Excel", "Excel course.txt - Notepad", "Book1 - Excel"),
        ("Paint", "Paint colours - Google Chrome", "Untitled - Paint"),
        # The title does not contain the name as it was written.
        ("Microsoft Word", "Inbox - Outlook", "Document1 - Word"),
        ("VS Code", "Inbox - Outlook", "Welcome - Visual Studio Code"),
        ("Microsoft Edge", "Inbox - Outlook", "New tab - Personal - Microsoft\u200b Edge"),
    ],
)
def test_launch_waits_for_the_window_of_the_program(
    monkeypatch, name: str, open_window: str, new_window: str
) -> None:
    answer, window = _launch(monkeypatch, name, [open_window], [new_window, open_window])

    assert window == new_window
    assert answer.endswith(" launched.")


def test_launch_is_not_reported_as_done_because_of_another_window(monkeypatch) -> None:
    page = "Word tips - Google Chrome"

    answer, window = _launch(monkeypatch, "Word", [page], [page])

    assert window is None
    assert answer == "Launching Word sent, but window not detected yet."


def test_a_program_that_brings_back_its_open_window_is_found(monkeypatch) -> None:
    page, app = "Inbox - Outlook", "Adobe Photoshop 2026"

    answer, window = _launch(monkeypatch, "Photoshop", [page, app], [app, page])

    assert (answer, window) == ("Photoshop launched.", app)


def test_a_program_that_is_already_in_front_is_found_at_once(monkeypatch) -> None:
    app = "Letter.docx - Word"

    assert _launch(monkeypatch, "Word", [app], [app]) == ("Word launched.", app)


@pytest.mark.parametrize(
    ("name", "title", "file_name"),
    [
        ("Photoshop", "Adobe Photoshop 2026", "Photoshop.exe"),
        ("Adobe Photoshop", "Adobe Photoshop 2026", "Photoshop.exe"),
        ("OBS", "OBS 32.0.1 - Profile: Untitled - Scenes: Untitled", "obs64.exe"),
        ("Docker", "Docker Desktop - Free plan", "Docker Desktop.exe"),
        ("Telegram", "Telegram (5)", "Telegram.exe"),
    ],
)
def test_a_title_that_goes_on_after_the_name_is_known_by_its_process(
    monkeypatch, name: str, title: str, file_name: str
) -> None:
    page = f"{name} tips - Google Chrome"

    assert _launch(monkeypatch, name, [title, page], [title, page], file_name) == (
        f"{name.title()} launched.",
        title,
    )
    assert _launch(monkeypatch, name, [page], [page], file_name)[1] is None


def test_another_program_with_the_name_in_its_title_does_not_count(monkeypatch) -> None:
    project = "main.py - Visual Studio Code"

    answer, window = _launch(monkeypatch, "Visual Studio", [project], [project], "Code.exe")

    assert window is None
    assert answer == "Launching Visual Studio sent, but window not detected yet."


def test_a_new_window_behind_the_old_one_is_reported(monkeypatch) -> None:
    page = "Password reset - Google Chrome"

    answer, window = _launch(monkeypatch, "Word", [page], [page, "Document1 - Word"])

    assert window == "Document1 - Word"
    assert "not in the foreground" in answer
