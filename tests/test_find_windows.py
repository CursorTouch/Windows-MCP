"""window= accepts a handle, a process ID, a process name or a title, with small mistakes."""

import pytest

from windows_mcp.desktop.views import Status
from windows_mcp.desktop.window_list import WindowInfo, find_windows
from windows_mcp.tree.views import BoundingBox


def _window(handle: int, title: str, process_name: str, pid: int, **changes) -> WindowInfo:
    values = {
        "handle": handle,
        "title": title,
        "class_name": "AppClass",
        "process_id": pid,
        "process_name": process_name,
        "status": Status.NORMAL,
        "bounding_box": BoundingBox(left=0, top=0, right=800, bottom=600, width=800, height=600),
    }
    return WindowInfo(**values | changes)


SMALL_BOX = BoundingBox(left=0, top=0, right=300, bottom=200, width=300, height=200)
DIALOG = _window(301, "Preferences", "vlc.exe", 30, owner=300, bounding_box=SMALL_BOX)
PLAYER = _window(300, "Song.flac - VLC media player", "vlc.exe", 30)
EDITOR = _window(400, "new 1 - Notepad++ [Administrator]", "notepad++.exe", 40)
CALCULATOR = _window(500, "Rechner", "CalculatorApp.exe", 50)
WINDOWS = [DIALOG, PLAYER, EDITOR, CALCULATOR]


@pytest.mark.parametrize(
    ("target", "window"),
    [
        (400, EDITOR),
        ("400", EDITOR),
        ("0x190", EDITOR),
        (40, EDITOR),
        ("notepad++.exe", EDITOR),
        ("Notepad", EDITOR),
        ("notpad++", EDITOR),
        ("VLC", PLAYER),
        ("preferences", DIALOG),
        ("vlc media player", PLAYER),
        ("rechner", CALCULATOR),
        ("calculator", CALCULATOR),
        ("Calculatr App", CALCULATOR),
    ],
)
def test_target_finds_the_window(target: int | str, window: WindowInfo) -> None:
    assert find_windows(target, WINDOWS)[0] is window


@pytest.mark.parametrize("target", ["", "  ", "...", "photoshop", 999, "999", "0x999"])
def test_target_without_a_window(target: int | str) -> None:
    assert find_windows(target, WINDOWS) == []


@pytest.mark.parametrize("target", ["notepad++.exe", "Notepad++", "NOTEPAD.EXE", "notepad"])
def test_exact_process_name_wins_before_punctuation_is_removed(target: str) -> None:
    plain = _window(401, "notes.txt", "notepad.exe", 41, is_foreground=True)
    expected = EDITOR if "++" in target else plain

    assert find_windows(target, [plain, EDITOR]) == [expected]


def test_a_closed_handle_is_not_looked_up_as_a_title() -> None:
    log = _window(600, "Crash at 0xdead", "viewer.exe", 60)

    assert find_windows("0xdead", [log]) == []
    log.title = "Measurement 12345"
    assert find_windows(12345, [log]) == []


def test_a_number_can_be_a_whole_title() -> None:
    game = _window(600, "2048", "game.exe", 60)

    assert find_windows("2048", [*WINDOWS, game]) == [game]
    assert find_windows("300", [_window(700, "300", "film.exe", 70), *WINDOWS])[0] is PLAYER


def test_the_main_window_comes_before_dialogs_menus_and_minimized_windows() -> None:
    menu = _window(302, "", "vlc.exe", 30, is_menu=True, owner=300)
    minimized = _window(303, "Playlist", "vlc.exe", 30, status=Status.MINIMIZED)

    found = find_windows("vlc", [menu, DIALOG, minimized, PLAYER])

    assert [window.handle for window in found] == [300, 301, 302, 303]


def test_the_window_with_the_focus_comes_first_among_equals() -> None:
    first = _window(1, "a.txt - Editor", "editor.exe", 9)
    second = _window(2, "b.txt - Editor", "editor.exe", 9, is_foreground=True)

    assert find_windows("editor", [first, second])[0] is second
