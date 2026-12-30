"""Desktop with an application scope: only windows of permitted programs are read or changed."""

from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest
import win32con
from fastmcp import Client
from PIL import Image

from windows_mcp import __main__ as cli
from windows_mcp.desktop import control, service
from windows_mcp.desktop.service import Desktop
from windows_mcp.desktop.views import Status, Window
from windows_mcp.desktop.window_list import WindowInfo
from windows_mcp.infrastructure.application_scope import ApplicationScope
from windows_mcp.tools.application_scope import restrict_window_tools
from windows_mcp.tree.views import BoundingBox, SemanticNode, TreeState

EDITOR, BANK, VAULT, EDITOR_MENU, BANK_MENU = 100, 200, 300, 400, 500
EDITOR_PID, BANK_PID = 1000, 2000
PROCESS_NAMES = {EDITOR_PID: "Editor.exe", BANK_PID: "Bank.exe"}
SECRET = "Secret balance"
WINDOW_MODES = ["switch", "resize", "minimize", "maximize", "restore"]
DENIED_TARGETS = ["Bank.exe", str(BANK), hex(BANK), str(BANK_PID), SECRET, "Secret balanc"]


def _window(handle: int, title: str, process_id: int, z_order: int, **changes) -> WindowInfo:
    return WindowInfo(
        handle=handle,
        title=title,
        class_name="AppClass",
        process_id=process_id,
        process_name=PROCESS_NAMES[process_id],
        status=Status.NORMAL,
        bounding_box=BoundingBox(left=0, top=0, right=80, bottom=60, width=80, height=60),
        z_order=z_order,
        **changes,
    )


def _picture() -> Image.Image:
    image = Image.new("RGB", (80, 60), "blue")
    image.paste("white", (0, 0, 40, 60))  # A picture of one color counts as a failed capture.
    return image


@pytest.fixture
def desktop(monkeypatch: pytest.MonkeyPatch) -> Desktop:
    """A denied window in front of a permitted one with the same title. Nothing here is real.

    *drawn* has the handles whose pixels were read, *changed* those that an App mode acted on.
    """
    desktop = Desktop.__new__(Desktop)
    desktop.application_scope = ApplicationScope(allow=["Editor.exe"], exclude=[])
    desktop.desktop_state = None
    desktop.windows = [
        _window(BANK, "Project", BANK_PID, 2, is_foreground=True),
        _window(VAULT, SECRET, BANK_PID, 3),
        _window(EDITOR, "Project", EDITOR_PID, 4),
    ]
    desktop.pids = {
        EDITOR: EDITOR_PID,
        EDITOR_MENU: EDITOR_PID,
        BANK: BANK_PID,
        VAULT: BANK_PID,
        BANK_MENU: BANK_PID,
    }
    desktop.states = {}
    desktop.drawn = []
    desktop.changed = []

    def uia_window(info: WindowInfo) -> Window:
        return Window(
            name=info.title,
            is_browser=False,
            depth=info.z_order,
            status=info.status,
            bounding_box=info.bounding_box,
            handle=info.handle,
            process_id=info.process_id,
        )

    # The window lists and process IDs.
    desktop._window_pid = lambda handle: desktop.pids.get(handle, 0)
    desktop.get_windows = lambda *_, **__: (
        [uia_window(w) for w in desktop.windows],
        {w.handle for w in desktop.windows},
    )
    desktop.get_active_window = Mock(side_effect=lambda *_: uia_window(desktop.windows[-1]))
    desktop.get_foreground_host_window = Mock(return_value=None)
    desktop.get_controls_handles = Mock(return_value=[])
    monkeypatch.setattr(service.win32_windows, "list_windows", lambda: list(desktop.windows))
    monkeypatch.setattr(service.win32_windows, "window_at", lambda x, y: EDITOR)
    monkeypatch.setattr(
        service.win32_windows, "_process_name", lambda pid, *_: PROCESS_NAMES.get(pid, "")
    )
    monkeypatch.setattr(
        service, "_window_process_name", lambda h: PROCESS_NAMES.get(desktop.pids.get(h))
    )
    monkeypatch.setattr(
        service, "Process", lambda pid: SimpleNamespace(name=lambda: PROCESS_NAMES.get(pid, ""))
    )
    monkeypatch.setattr(service, "is_host_window", lambda _: False)
    monkeypatch.setattr(service, "host_exclusion_enabled", lambda: False)

    # Capture: capture_window() itself runs, on windows that draw themselves.
    def draw_window(handle: int, *_) -> Image.Image:
        desktop.drawn.append(handle)
        return _picture()

    desktop.tree = MagicMock()
    desktop.tree.get_state.return_value = TreeState(
        semantic_tree_root=SemanticNode(
            control_type="Desktop", element_type="desktop", name="Desktop"
        )
    )
    desktop.get_displays = Mock(return_value=[])
    desktop.get_cursor_location = Mock(return_value=(500, 500))
    desktop.get_screenshot = Mock(side_effect=lambda *_, **__: _picture())
    monkeypatch.setattr(service.window_capture, "is_hung", lambda *_: False)
    monkeypatch.setattr(service.window_capture, "is_fully_visible", lambda _: True)
    monkeypatch.setattr(service.window_capture, "_draw_window", draw_window)
    monkeypatch.setattr(service.flash_overlay, "show_capture_flash", Mock())

    # App: every action only records the handle that it was given.
    def show_window_async(handle: int, command: int) -> int:
        desktop.changed.append(handle)
        desktop.states[handle] = {
            win32con.SW_MINIMIZE: Status.MINIMIZED,
            win32con.SW_MAXIMIZE: Status.MAXIMIZED,
        }.get(command, Status.NORMAL)
        return 1

    def control(handle: int) -> SimpleNamespace:
        return SimpleNamespace(MoveWindow=lambda *_: desktop.changed.append(handle) or True)

    desktop.bring_window_to_top = desktop.changed.append
    desktop.launch_app = Mock(return_value=("", 0, EDITOR_PID))
    desktop._wait_for_launched_window = Mock(return_value=EDITOR)
    monkeypatch.setattr(service.uia, "ControlFromHandle", control)
    monkeypatch.setattr(
        service.uia, "IsIconic", lambda h: desktop.states.get(h) == Status.MINIMIZED
    )
    monkeypatch.setattr(
        service.uia, "IsZoomed", lambda h: desktop.states.get(h) == Status.MAXIMIZED
    )
    monkeypatch.setattr(service.win32gui, "IsWindow", lambda _: True)
    monkeypatch.setattr(service.win32gui, "GetClassName", lambda _: "AppClass")
    monkeypatch.setattr(service.win32gui, "GetWindowRect", lambda _: (10, 20, 650, 500))
    monkeypatch.setattr(
        service.win32gui,
        "GetForegroundWindow",
        lambda: desktop.changed[-1] if desktop.changed else BANK,
    )
    monkeypatch.setattr(
        service.ctypes,
        "windll",
        SimpleNamespace(user32=SimpleNamespace(ShowWindowAsync=show_window_async)),
    )
    return desktop


def _capture(desktop: Desktop, window: int | str | None, **options):
    return desktop.get_state(window=window, use_vision=True, use_annotation=False, **options)


def _app(desktop: Desktop, mode: str, name: str | None) -> str:
    """Return the answer or the error: resize returns its errors, the other modes raise them."""
    area = {"loc": (10, 20), "size": (640, 480)} if mode == "resize" else {}
    if mode == "restore":
        desktop.states = dict.fromkeys(desktop.pids, Status.MINIMIZED)
    try:
        return desktop.app(mode, name, **area)
    except ValueError as error:
        return str(error)


def _assert_nothing_read(desktop: Desktop) -> None:
    assert desktop.drawn == []
    desktop.get_screenshot.assert_not_called()
    desktop.tree.get_state.assert_not_called()


def test_there_is_no_scope_by_default() -> None:
    assert Desktop.application_scope is None


@pytest.mark.parametrize("target", ["Project", "Editor.exe", EDITOR, EDITOR_PID])
def test_capture_reads_only_the_permitted_window(desktop: Desktop, target: int | str) -> None:
    state = _capture(desktop, target)

    assert desktop.drawn == [EDITOR]
    assert desktop.tree.get_state.call_args.args == (EDITOR, [])
    assert state.captured_window.handle == EDITOR
    assert [window.handle for window in state.window_list] == [EDITOR]


def test_capture_leaves_out_the_menu_of_a_denied_program(desktop: Desktop) -> None:
    # Its owner is the permitted window, so it would count as one of its menus.
    desktop.windows[:0] = [
        _window(BANK_MENU, "", BANK_PID, 0, is_menu=True, owner=EDITOR),
        _window(EDITOR_MENU, "", EDITOR_PID, 1, is_menu=True, owner=EDITOR),
    ]

    _capture(desktop, EDITOR)

    assert desktop.drawn == [EDITOR, EDITOR_MENU]
    assert desktop.tree.get_state.call_args.args == (EDITOR, [EDITOR_MENU])


@pytest.mark.parametrize("target", DENIED_TARGETS)
def test_capture_refuses_a_denied_window(desktop: Desktop, target: str) -> None:
    with pytest.raises(ValueError) as error:
        _capture(desktop, target)

    _assert_nothing_read(desktop)
    if target != SECRET:  # The answer may repeat what the caller wrote.
        assert SECRET.casefold() not in str(error.value).casefold()


@pytest.mark.parametrize("window", [None, ""])
@pytest.mark.parametrize(
    "area", [{}, {"display_indices": [0]}, {"region": [0, 0, 80, 60]}], ids=str
)
def test_capture_needs_an_explicit_window(desktop: Desktop, window, area: dict) -> None:
    with pytest.raises(ValueError):
        _capture(desktop, window, **area)

    _assert_nothing_read(desktop)


@pytest.mark.parametrize("visible", [True, False])
def test_capture_does_not_fall_back_to_screen_pixels(
    desktop: Desktop, monkeypatch, visible
) -> None:
    monkeypatch.setattr(service.window_capture, "_draw_window", lambda *_: None)
    monkeypatch.setattr(service.window_capture, "is_fully_visible", lambda _: visible)

    with pytest.raises(ValueError, match="copying it from the screen is not allowed"):
        _capture(desktop, EDITOR)

    desktop.get_screenshot.assert_not_called()


def test_menu_that_changes_process_invalidates_the_image(desktop: Desktop, monkeypatch):
    desktop.windows.insert(0, _window(EDITOR_MENU, "", EDITOR_PID, 1, is_menu=True, owner=EDITOR))

    def draw(handle, *_):
        if handle == EDITOR_MENU:
            desktop.pids[handle] = BANK_PID
        return _picture()

    monkeypatch.setattr(service.window_capture, "_draw_window", draw)
    with pytest.raises(ValueError, match="changed its process"):
        _capture(desktop, EDITOR)
    desktop.tree.get_state.assert_not_called()


def test_store_frame_checks_the_application_process(desktop: Desktop, monkeypatch):
    monkeypatch.setattr(service.win32gui, "GetClassName", lambda _: "ApplicationFrameWindow")
    monkeypatch.setattr(service.win32gui, "GetWindowText", lambda _: "Project")
    monkeypatch.setattr(service.win32_windows, "_enumerate_handles", lambda: [EDITOR])
    monkeypatch.setattr(service.win32_windows, "_store_app_window", lambda *_: 999)
    desktop.pids[999] = EDITOR_PID
    desktop.pids[EDITOR] = 42
    assert _capture(desktop, EDITOR).captured_window.handle == EDITOR
    desktop.pids[999] = BANK_PID
    with pytest.raises(ValueError, match="changed its process"):
        _capture(desktop, EDITOR)


@pytest.mark.parametrize("pid", [BANK_PID, 0], ids=["reused-handle", "closed"])
def test_capture_checks_the_process_again(desktop: Desktop, pid: int) -> None:
    desktop.pids[EDITOR] = pid

    with pytest.raises(ValueError):
        _capture(desktop, EDITOR)

    _assert_nothing_read(desktop)


@pytest.mark.parametrize("mode", WINDOW_MODES)
@pytest.mark.parametrize("name", ["Project", "Editor.exe", str(EDITOR)])
def test_app_changes_the_permitted_window(desktop: Desktop, mode: str, name: str) -> None:
    _app(desktop, mode, name)

    assert desktop.changed == [EDITOR]


@pytest.mark.parametrize("mode", WINDOW_MODES)
@pytest.mark.parametrize("name", DENIED_TARGETS)
def test_app_refuses_a_denied_window(desktop: Desktop, mode: str, name: str) -> None:
    answer = _app(desktop, mode, name)

    assert desktop.changed == []
    if name != SECRET:
        assert SECRET.casefold() not in answer.casefold()


@pytest.mark.parametrize("mode", WINDOW_MODES)
@pytest.mark.parametrize("name", [None, ""])
def test_app_does_not_fall_back_to_the_window_in_front(
    desktop: Desktop, mode: str, name: str | None
) -> None:
    # Not even if the window in front is a permitted one.
    desktop.windows = [_window(EDITOR, "Project", EDITOR_PID, 0, is_foreground=True)]

    _app(desktop, mode, name)

    assert desktop.changed == []


@pytest.mark.parametrize("mode", WINDOW_MODES)
def test_app_checks_the_process_again(desktop: Desktop, mode: str) -> None:
    desktop.pids[EDITOR] = BANK_PID

    _app(desktop, mode, str(EDITOR))

    assert desktop.changed == []


@pytest.mark.parametrize("mode", ["switch", "resize"])
def test_only_a_permitted_host_target_gets_the_host_hint(desktop, monkeypatch, mode):
    monkeypatch.setattr(service, "is_host_window", lambda _: True)
    hint = "WINDOWS_MCP_EXCLUDE_HOST_PROCESS"
    assert hint in _app(desktop, mode, "Editor.exe")
    assert hint not in _app(desktop, mode, "Bank.exe")
    assert desktop.changed == []


async def test_scoped_mcp_routes_integer_handles_to_the_selected_window(
    desktop, monkeypatch, preserve_snapshot_tools
):
    monkeypatch.setenv("ANONYMIZED_TELEMETRY", "false")
    monkeypatch.setenv("WINDOWS_MCP_SCREENSHOT_SCALE", "0.5")
    for name in ("_mcp", "_control_notifier", "desktop", "analytics", "watchdog", "screen_size"):
        monkeypatch.setattr(cli, name, None)
    monkeypatch.setattr(cli, "_control_config", cli.ControlConfig(enabled=False))
    monkeypatch.setattr(cli, "_start_watchdog", lambda desktop: None)
    monkeypatch.setattr(control, "get_controller", MagicMock)
    monkeypatch.setattr(service, "Desktop", lambda: desktop)
    desktop.get_screen_size = Mock(return_value=(800, 600))
    scope, desktop.application_scope = desktop.application_scope, None
    server = cli._build_mcp(application_scope=scope)
    restrict_window_tools(server)
    async with Client(server) as client:
        assert desktop.application_scope is scope
        for tool in ("Screenshot", "Snapshot"):
            result = await client.call_tool(tool, {"window": EDITOR})
            assert "Editor.exe" in result.content[0].text
            assert "Bank.exe" not in result.content[0].text
            assert "Click, Move" not in result.content[0].text
        monkeypatch.setattr(service.window_capture, "_draw_window", lambda *_: None)
        for tool in ("Screenshot", "Snapshot"):
            result = await client.call_tool(
                tool,
                {"window": EDITOR, "use_vision": True}
                if tool == "Snapshot"
                else {"window": EDITOR},
            )
            assert "copying it from the screen is not allowed" in result.content[0].text
            assert "Please try again" not in result.content[0].text
        await client.call_tool("App", {"mode": "minimize", "name": EDITOR})
        assert desktop.changed == [EDITOR]
        assert desktop.drawn and set(desktop.drawn) == {EDITOR}


@pytest.mark.parametrize("name", ["Editor", "Bank"])
def test_app_does_not_launch(desktop: Desktop, name: str) -> None:
    with pytest.raises(ValueError):
        desktop.app("launch", name)

    desktop.launch_app.assert_not_called()
