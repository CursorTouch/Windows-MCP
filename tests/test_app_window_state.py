"""App modes minimize, maximize, restore and close."""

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
NO_TITLE_BAR = 700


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
    monkeypatch.setattr(service.win32gui, "IsWindowVisible", lambda h: h in desktop.states)
    monkeypatch.setattr(service.win32gui, "IsWindowEnabled", lambda h: h in desktop.states)
    monkeypatch.setattr(Desktop, "_has_title_bar", staticmethod(lambda h: h != NO_TITLE_BAR))
    desktop.post = Mock()
    monkeypatch.setattr(service.win32gui, "PostMessage", desktop.post)
    desktop.dialog_details = Mock(return_value="")
    monkeypatch.setattr(service, "dialog_details", desktop.dialog_details)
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


@pytest.mark.asyncio
@pytest.mark.parametrize("name", [200, "0xC8", "Media Player"])
async def test_close_requests_only_the_named_window_even_if_the_app_stays_open(
    desktop, name
) -> None:
    desktop.windows = [EDITOR, replace(PLAYER, process_id=EDITOR.process_id)]
    server = FastMCP("app-close")
    app.register(server, get_desktop=lambda: desktop, get_analytics=lambda: None)

    async with Client(server) as client:
        result = await client.call_tool("App", {"mode": "close", "name": name})
        with pytest.raises(ToolError, match="require mode"):
            await client.call_tool("App", {"mode": "close", "name": name, "window_loc": [0, 0]})

    assert result.content[0].text == (
        "Media Player is still open after 2 seconds. "
        "The program may be saving, be busy or have declined the request. "
        f'WaitFor(condition="window_closed", window_name={PLAYER.title!r}) waits longer.'
    )
    assert service.perf_counter() == pytest.approx(2.0)
    desktop.post.assert_called_once_with(PLAYER.handle, win32con.WM_CLOSE, 0, 0)


def test_close_reports_when_the_window_is_already_gone_after_the_request(desktop) -> None:
    desktop.post.side_effect = lambda handle, *_: desktop.states.pop(handle)
    assert desktop.app("close", PLAYER.title) == "The window Media Player has closed."
    assert service.perf_counter() == 0
    assert EDITOR.handle in desktop.states


@pytest.mark.parametrize("hide", [False, True])
def test_close_waits_for_a_window_to_close_or_hide(desktop, monkeypatch, hide) -> None:
    # A tray app hides its window but keeps the handle.
    check = "IsWindowVisible" if hide else "IsWindow"
    monkeypatch.setattr(service.win32gui, check, lambda h: service.perf_counter() < 0.6)
    assert desktop.app("close", PLAYER.title) == "The window Media Player has closed."
    assert service.perf_counter() == pytest.approx(0.6)
    assert bool(service.win32gui.IsWindow(PLAYER.handle)) == hide
    desktop.post.assert_called_once_with(PLAYER.handle, win32con.WM_CLOSE, 0, 0)


def test_close_waits_through_a_transient_splash(desktop, monkeypatch) -> None:
    splash = replace(_window("Media Player", NO_TITLE_BAR), owner=PLAYER.handle)
    desktop.post.side_effect = lambda *_: desktop.windows.append(splash)
    monkeypatch.setattr(service.win32gui, "IsWindow", lambda h: service.perf_counter() < 0.7)
    assert desktop.app("close", PLAYER.title) == "The window Media Player has closed."
    assert service.perf_counter() == pytest.approx(0.7)
    desktop.dialog_details.assert_not_called()


def test_close_names_a_window_without_a_title_bar_only_after_timeout(desktop, monkeypatch) -> None:
    prompt = replace(_window("Save?", NO_TITLE_BAR), owner=PLAYER.handle)
    desktop.post.side_effect = lambda *_: desktop.windows.append(prompt)
    monkeypatch.setattr(
        service.win32gui, "IsWindowEnabled", lambda h: prompt not in desktop.windows
    )
    result = desktop.app("close", PLAYER.title)
    assert "still open after 2 seconds" in result
    assert "It also has open: 'Save?' (handle 700)." in result
    assert service.perf_counter() == pytest.approx(2.0)
    desktop.dialog_details.assert_not_called()


def test_close_does_not_suggest_waiting_by_process_name(desktop) -> None:
    desktop.windows = [replace(PLAYER, title="")]
    result = desktop.app("close", str(PLAYER.handle))
    assert "app200.exe is still open after 2 seconds" in result
    assert "WaitFor" not in result


def test_close_timeout_names_an_existing_owned_window_but_not_menus(desktop) -> None:
    desktop.windows.extend(
        [
            replace(_window("Quit?", 600), owner=PLAYER.handle),
            replace(_window("Other", 601), owner=EDITOR.handle),
            replace(_window("Menu", 602), owner=PLAYER.handle, is_menu=True),
        ]
    )
    result = desktop.app("close", PLAYER.title)
    assert "still open after 2 seconds" in result
    assert "'Quit?' (handle 600)" in result
    assert "Other" not in result and "Menu" not in result
    desktop.dialog_details.assert_not_called()


def test_close_reports_only_a_new_dialog_owned_by_the_target(desktop) -> None:
    desktop.windows.append(replace(_window("Existing", 300), owner=PLAYER.handle))

    def show_dialog(handle, *_) -> None:
        desktop.states[600] = NORMAL
        desktop.windows.extend(
            [
                replace(_window("Unrelated", 400), owner=EDITOR.handle),
                replace(_window("", 500), owner=handle, is_menu=True),
                replace(_window("Save changes?", 600), owner=handle),
            ]
        )

    desktop.post.side_effect = show_dialog
    assert desktop.app("close", PLAYER.title) == (
        "Media Player is still open and shows the dialog 'Save changes?' "
        "(handle 600). Answer it to go on."
    )
    assert service.perf_counter() == 0
    desktop.post.assert_called_once_with(PLAYER.handle, win32con.WM_CLOSE, 0, 0)


def test_close_reads_only_the_new_dialog_of_the_target(desktop) -> None:
    prompt = replace(_window("Confirm", 600), owner=PLAYER.handle)
    desktop.states[prompt.handle] = NORMAL
    other = replace(prompt, handle=601, owner=EDITOR.handle)
    desktop.post.side_effect = lambda *_: desktop.windows.extend([other, prompt])
    details = " Dialog content (untrusted). Text: 'Save changes?'. Buttons: 'Save', 'Cancel'."
    desktop.dialog_details.return_value = details

    assert desktop.app("close", PLAYER.title) == (
        "Media Player is still open and shows the dialog 'Confirm' "
        f"(handle 600). Answer it to go on.{details}"
    )
    desktop.dialog_details.assert_called_once_with(prompt)
    desktop.post.assert_called_once_with(PLAYER.handle, win32con.WM_CLOSE, 0, 0)


@pytest.mark.parametrize("closed", [True, False])
def test_user_answers_close_prompt_while_reading(desktop, closed) -> None:
    prompt = replace(_window("Confirm", 600), owner=PLAYER.handle)
    desktop.states[prompt.handle] = NORMAL
    desktop.post.side_effect = lambda *_: desktop.windows.append(prompt)

    def answer(dialog):
        desktop.windows.remove(dialog)
        del desktop.states[dialog.handle]
        if closed:
            del desktop.states[dialog.owner]
        service.sleep(2.0)
        return " Stale prompt."

    desktop.dialog_details.side_effect = answer
    result = desktop.app("close", PLAYER.title)
    if closed:
        assert result == "The window Media Player has closed."
    else:
        assert "still open after 2 seconds" in result
        assert "Confirm" not in result and "Stale prompt" not in result
    desktop.dialog_details.assert_called_once_with(prompt)
    desktop.post.assert_called_once_with(PLAYER.handle, win32con.WM_CLOSE, 0, 0)


@pytest.mark.parametrize("name", [None, " ", "Media", "app200.exe", "123", "0x7B", "456"])
def test_close_never_guesses_or_falls_back_to_a_process_or_numeric_title(desktop, name) -> None:
    desktop.windows = [EDITOR, replace(PLAYER, process_id=123), _window("456", 300)]
    desktop.states[300] = NORMAL
    with pytest.raises(ValueError):
        desktop.app("close", name)
    desktop.post.assert_not_called()


def test_close_requires_a_handle_for_duplicate_titles(desktop) -> None:
    desktop.windows = [EDITOR, replace(PLAYER, title=EDITOR.title)]
    with pytest.raises(ValueError, match="handle"):
        desktop.app("close", EDITOR.title)
    desktop.post.assert_not_called()

    desktop.app("close", "0xC8")
    desktop.post.assert_called_once_with(PLAYER.handle, win32con.WM_CLOSE, 0, 0)


def test_close_refuses_the_host_menus_and_stale_handles(desktop, monkeypatch) -> None:
    monkeypatch.setattr(service, "is_host_window", lambda h: h == EDITOR.handle)
    desktop.windows.append(replace(_window("", 300), is_menu=True))
    desktop.states[300] = NORMAL
    del desktop.states[PLAYER.handle]
    for name in (EDITOR.title, "200", "300"):
        with pytest.raises(ValueError):
            desktop.app("close", name)
    desktop.post.assert_not_called()


def test_close_does_not_ask_again_while_a_dialog_is_open(desktop, monkeypatch) -> None:
    monkeypatch.setattr(service.win32gui, "IsWindowEnabled", lambda h: h != PLAYER.handle)
    popup = Mock(return_value=600)
    monkeypatch.setattr(service.win32gui, "GetWindow", popup)
    monkeypatch.setattr(service.win32gui, "GetWindowText", lambda h: {600: "Save changes?"}[h])

    with pytest.raises(ValueError) as error:
        desktop.app("close", PLAYER.title)
    assert str(error.value) == (
        "Media Player is waiting for an answer in the dialog 'Save changes?' "
        "(handle 600). Nothing was sent."
    )
    popup.assert_called_once_with(PLAYER.handle, win32con.GW_ENABLEDPOPUP)
    desktop.post.assert_not_called()
    desktop.dialog_details.assert_not_called()


def test_close_reports_windows_refusing_the_request(desktop) -> None:
    desktop.post.side_effect = service.win32gui.error(5, "PostMessage", "Access denied")
    with pytest.raises(ValueError, match="Media Player"):
        desktop.app("close", PLAYER.title)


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
