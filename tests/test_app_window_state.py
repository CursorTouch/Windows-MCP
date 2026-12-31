"""App modes minimize, maximize and restore."""

from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import win32con
from fastmcp import Client, FastMCP
from fastmcp.exceptions import ToolError

from windows_mcp.desktop import service
from windows_mcp.desktop.service import Desktop
from windows_mcp.desktop.views import Status
from windows_mcp.desktop.window_list import WindowInfo
from windows_mcp.tools import app
from windows_mcp.tree.views import BoundingBox

NORMAL, MAXIMIZED, MINIMIZED = Status.NORMAL, Status.MAXIMIZED, Status.MINIMIZED


def _window(title: str, handle: int, is_foreground: bool = False) -> WindowInfo:
    return WindowInfo(
        title=title,
        class_name="AppClass",
        process_name=f"app{handle}.exe",
        is_foreground=is_foreground,
        status=Status.NORMAL,
        bounding_box=BoundingBox(left=0, top=0, right=800, bottom=600, width=800, height=600),
        handle=handle,
        process_id=handle,
    )


EDITOR, PLAYER = (
    _window("Untitled - Notepad", 100, is_foreground=True),
    _window("Media Player", 200),
)


@pytest.fixture
def desktop(monkeypatch: pytest.MonkeyPatch) -> Desktop:
    """A Desktop with two windows. *delay* is how often the old state is read after a command."""
    desktop = Desktop.__new__(Desktop)
    desktop.desktop_state = None
    desktop.get_windows = Mock(return_value=([], set()))  # UI Automation is not needed.
    desktop.windows = [EDITOR, PLAYER]
    desktop.states = {100: NORMAL, 200: NORMAL}
    desktop.before_minimizing = NORMAL
    monkeypatch.setattr(service.win32gui, "IsWindow", lambda h: h in desktop.states)
    desktop.commands = []
    desktop.delay = 0
    clock = SimpleNamespace(now=0.0)
    monkeypatch.setattr(service.win32_windows, "list_windows", lambda: desktop.windows)

    def show_window_async(handle: int, command: int) -> int:
        desktop.commands.append((handle, command))
        target = {win32con.SW_MINIMIZE: MINIMIZED, win32con.SW_MAXIMIZE: MAXIMIZED}.get(command)
        if target is None:
            was_minimized = desktop.states[handle] == MINIMIZED
            target = desktop.before_minimizing if was_minimized else NORMAL
        desktop.pending = (handle, target)
        return 1

    def sleep(seconds: float) -> None:
        clock.now += seconds
        desktop.delay -= 1

    def state(handle: int) -> Status:
        if getattr(desktop, "pending", None) and desktop.delay <= 0:
            changed, target = desktop.pending
            desktop.states[changed], desktop.pending = target, None
        return desktop.states[handle]

    monkeypatch.setattr(service.uia, "IsIconic", lambda handle: state(handle) == MINIMIZED)
    monkeypatch.setattr(service.uia, "IsZoomed", lambda handle: state(handle) == MAXIMIZED)
    monkeypatch.setattr(
        service.ctypes,
        "windll",
        SimpleNamespace(user32=SimpleNamespace(ShowWindowAsync=show_window_async)),
    )
    monkeypatch.setattr(service, "perf_counter", lambda: clock.now)
    monkeypatch.setattr(service, "sleep", sleep)
    return desktop


@pytest.mark.parametrize(
    ("mode", "before", "after", "command"),
    [
        ("minimize", NORMAL, MINIMIZED, win32con.SW_MINIMIZE),
        ("minimize", MAXIMIZED, MINIMIZED, win32con.SW_MINIMIZE),
        ("maximize", NORMAL, MAXIMIZED, win32con.SW_MAXIMIZE),
        ("maximize", MINIMIZED, MAXIMIZED, win32con.SW_MAXIMIZE),
        ("restore", MINIMIZED, NORMAL, win32con.SW_RESTORE),
        ("restore", MAXIMIZED, NORMAL, win32con.SW_RESTORE),
    ],
)
def test_state_changes(desktop, mode, before, after, command) -> None:
    desktop.states[PLAYER.handle] = before
    desktop.delay = 3  # The program reacts a little later.

    assert desktop.app(mode, "media player") == f"Media Player is now {after.value.lower()}."

    assert desktop.states == {100: NORMAL, 200: after}
    assert desktop.commands == [(PLAYER.handle, command)]


def test_restore_brings_back_a_window_that_was_maximized(desktop) -> None:
    desktop.states[PLAYER.handle] = MINIMIZED
    desktop.before_minimizing = MAXIMIZED

    assert desktop.app("restore", "media player") == "Media Player is now maximized."


@pytest.mark.parametrize(
    ("mode", "state"), [("minimize", MINIMIZED), ("maximize", MAXIMIZED), ("restore", NORMAL)]
)
def test_nothing_to_do(desktop, mode, state) -> None:
    desktop.states[PLAYER.handle] = state

    expected = f"Media Player is already {state.value.lower()}."
    assert desktop.app(mode, "media player") == expected
    assert desktop.commands == []


@pytest.mark.parametrize("name", ["app200.exe", "200", "Media Player"])
def test_window_is_found_by_process_name_handle_or_title(desktop, name) -> None:
    assert desktop.app("minimize", name) == "Media Player is now minimized."


def test_without_a_name_the_window_in_front_is_changed(desktop) -> None:
    assert desktop.app("minimize") == "Untitled - Notepad is now minimized."


def test_a_program_that_does_not_react_is_an_error_after_one_second(desktop) -> None:
    desktop.delay = 1000

    with pytest.raises(ValueError, match="Media Player is still normal after 1 second"):
        desktop.app("maximize", "media player")


@pytest.mark.parametrize(("name", "error"), [("photoshop", "No window found"), (None, "No active")])
def test_no_such_window(desktop, name, error) -> None:
    desktop.windows = [PLAYER]

    with pytest.raises(ValueError, match=error):
        desktop.app("minimize", name)


@pytest.mark.parametrize("mode", ["minimize", "maximize", "restore"])
def test_the_host_window_is_changed_only_by_name(desktop, monkeypatch, mode) -> None:
    # The window in front often belongs to the chat app that launched the server.
    monkeypatch.setattr(service, "is_host_window", lambda handle: handle == EDITOR.handle)

    with pytest.raises(ValueError, match="belongs to the program that launched this server"):
        desktop.app(mode)
    assert desktop.commands == []

    desktop.app(mode, EDITOR.title)


@pytest.mark.parametrize(
    ("owner", "style", "refused"),
    [
        pytest.param(EDITOR.handle, win32con.WS_CAPTION, True, id="dialog-without-button"),
        pytest.param(EDITOR.handle, win32con.WS_OVERLAPPEDWINDOW, False, id="dialog-with-button"),
        pytest.param(0, win32con.WS_POPUP, False, id="main-window-without-frame"),
    ],
)
@pytest.mark.parametrize("mode", ["minimize", "maximize"])
def test_a_dialog_needs_the_button(desktop, monkeypatch, mode, owner, style, refused) -> None:
    desktop.windows = [replace(PLAYER, owner=owner), EDITOR]
    monkeypatch.setattr(service.win32gui, "GetWindowLong", lambda handle, index: style)

    if refused:
        with pytest.raises(ValueError, match=f"is a dialog without a {mode} button"):
            desktop.app(mode, "media player")
        assert desktop.commands == []
    else:
        assert "is now" in desktop.app(mode, "media player")


@pytest.mark.asyncio
@pytest.mark.parametrize("name", ["media player", "200", 200])
async def test_app_tool(desktop, name) -> None:
    server = FastMCP("app-window-state-test")
    app.register(server, get_desktop=lambda: desktop, get_analytics=lambda: None)

    async with Client(server) as client:
        result = await client.call_tool("App", {"mode": "maximize", "name": name})
        with pytest.raises(ToolError, match="require mode"):
            await client.call_tool("App", {"mode": "minimize", "window_size": [640, 480]})

    assert result.content[0].text == "Media Player is now maximized."


def test_switch_finds_a_window_that_ui_automation_does_not_list(desktop, monkeypatch) -> None:
    # A minimized Qt program such as VLC has no WindowPattern, so get_windows() leaves it out.
    desktop.states[PLAYER.handle] = MINIMIZED
    desktop.get_windows.return_value = (
        [SimpleNamespace(name=EDITOR.title, is_browser=False)],
        {EDITOR.handle},
    )
    desktop.bring_window_to_top = Mock()
    monkeypatch.setattr(service.win32gui, "GetForegroundWindow", lambda: PLAYER.handle)

    assert "Restored Media Player" in desktop.app("switch", "media player")

    desktop.bring_window_to_top.assert_called_once_with(PLAYER.handle)


def test_closed_window_cannot_report_success(desktop, monkeypatch) -> None:
    monkeypatch.setattr(service.win32gui, "IsWindow", lambda _: False)
    with pytest.raises(ValueError, match="has closed"):
        desktop.app("restore", "media player")


@pytest.mark.parametrize("name", ["Report 2 - Word", "1", "0x1"])
def test_a_similar_title_is_not_enough_to_change_a_window(desktop, name) -> None:
    desktop.windows = [_window("Report 1 - Word", 200)]

    with pytest.raises(ValueError, match=f"No window found for '{name}'"):
        desktop.app("minimize", name)
    assert desktop.commands == []


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        pytest.param("2048", 300, id="title-of-digits"),
        pytest.param("200", 200, id="handle"),
        pytest.param("0xC8", 200, id="hexadecimal-handle"),
    ],
)
def test_switch_takes_a_number_as_handle_or_process_id_and_then_as_a_title(
    desktop, monkeypatch, name, expected
) -> None:
    desktop.windows = [EDITOR, PLAYER, _window("2048", 300)]
    desktop.states[300] = NORMAL
    desktop.bring_window_to_top = Mock()
    monkeypatch.setattr(service.win32gui, "GetForegroundWindow", lambda: expected)

    desktop.app("switch", name)

    desktop.bring_window_to_top.assert_called_once_with(expected)


def _start_menu(desktop: Desktop) -> None:
    """Open the start menu in front of the other windows."""
    start = replace(_window("Start", 900, is_foreground=True), is_system=True)
    desktop.windows = [start, replace(EDITOR, is_foreground=False), PLAYER]
    desktop.states[900] = NORMAL


@pytest.mark.parametrize("mode", ["minimize", "maximize", "restore"])
@pytest.mark.parametrize("name", [None, "900"])
def test_a_window_of_windows_itself_is_not_changed(desktop, mode, name) -> None:
    _start_menu(desktop)
    with pytest.raises(ValueError, match="Start belongs to Windows .* Nothing was changed"):
        desktop.app(mode, name)
    assert desktop.commands == []


def test_a_name_means_the_program_and_not_a_window_of_windows_itself(desktop) -> None:
    # The task view belongs to explorer.exe, like the File Explorer.
    task_view = replace(
        _window("Task View", 900, is_foreground=True), process_name="explorer.exe", is_system=True
    )
    desktop.windows = [task_view, replace(PLAYER, title="Files", process_name="explorer.exe")]
    assert desktop.app("minimize", "explorer") == "Files is now minimized."
    assert [handle for handle, _ in desktop.commands] == [PLAYER.handle]


def test_the_start_menu_in_front_is_not_resized(desktop, monkeypatch) -> None:
    front = SimpleNamespace(handle=900, name="Start", status=NORMAL)
    monkeypatch.setattr(desktop, "get_active_window", lambda: front)
    monkeypatch.setattr(service.win32_windows, "is_system_window", lambda handle: handle == 900)
    monkeypatch.setattr(service.uia, "ControlFromHandle", Mock(side_effect=AssertionError))
    assert "Start belongs to Windows" in desktop.app("resize", size=(500, 400), loc=(0, 0))


def test_the_question_of_the_firewall_is_left_to_the_person(desktop, monkeypatch) -> None:
    _start_menu(desktop)
    monkeypatch.setattr(service.win32gui, "GetAncestor", lambda handle, _: handle)
    monkeypatch.setattr(service.win32gui, "GetClassName", lambda handle: "Shell_SystemDialog")
    with pytest.raises(ValueError) as error:
        desktop.app("minimize")
    assert "decision of the person" in str(error.value) and "Esc" not in str(error.value)
