"""VANATOR: exact launch identity and the read-only target tools its checkpoint calls first."""

import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

if sys.platform == "win32":
    from windows_mcp.desktop.service import Desktop
    from windows_mcp.desktop.views import Status, Window
    from windows_mcp.powershell import PowerShellExecutor
    from windows_mcp.tools import control_policy, vanator
    from windows_mcp.tree.views import BoundingBox
else:
    pytestmark = pytest.mark.skip(reason="Desktop imports Windows-only pywin32 modules")

CMD_ID = "{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\cmd.exe"
NOTEPAD_ID = "Microsoft.WindowsNotepad_8wekyb3d8bbwe!App"


def _powershell(monkeypatch, start_apps: str, folder: str = "") -> list[str]:
    commands: list[str] = []

    def execute_command(command: str, *_: object) -> tuple[str, int]:
        commands.append(command)
        if "Get-StartApps" in command:
            return start_apps, 0
        if "4234d49b-0245-4df3-b780-3893943456e1" in command:
            return folder, 0 if folder else 1
        if command.startswith("Start-Process"):
            return "4242", 0
        pytest.fail(f"unexpected PowerShell command: {command}")

    monkeypatch.setattr(PowerShellExecutor, "execute_command", staticmethod(execute_command))
    return commands


def _desktop(monkeypatch) -> "Desktop":
    desktop = Desktop.__new__(Desktop)
    monkeypatch.setattr(desktop, "_check_app_exists", lambda _: True)
    return desktop


START_APPS = f'"Name","AppID"\n"Command Prompt","{CMD_ID}"\n"Notepad","{NOTEPAD_ID}"\n'


def test_resolve_is_exact_and_reports_the_fuzzy_pick_only_as_closest(monkeypatch) -> None:
    _powershell(monkeypatch, START_APPS)
    desktop = _desktop(monkeypatch)

    missed = desktop.resolve_start_menu_app("Command Promp")
    assert missed["exact"] is None
    assert missed["closest"] == {"name": "command prompt", "app_id": CMD_ID}
    assert missed["ambiguous"] is False

    found = desktop.resolve_start_menu_app("  NOTEPAD ")
    assert found["exact"] == {"name": "notepad", "app_id": NOTEPAD_ID, "executable": None}


def test_resolve_gives_the_executable_of_a_path_app(monkeypatch) -> None:
    _powershell(monkeypatch, START_APPS)
    desktop = _desktop(monkeypatch)

    exact = desktop.resolve_start_menu_app("command prompt")["exact"]
    assert exact["app_id"] == CMD_ID
    assert exact["executable"].lower().endswith("\\system32\\cmd.exe")


def test_resolve_flags_one_name_with_several_apps(monkeypatch) -> None:
    _powershell(
        monkeypatch,
        f'"Name","AppID"\n"Python","{CMD_ID}"\n"Python","Other.App_1!App"\n',
    )
    result = _desktop(monkeypatch).resolve_start_menu_app("python")
    assert result["ambiguous"] is True


def test_pinned_launch_never_fuzzy_matches(monkeypatch) -> None:
    commands = _powershell(monkeypatch, START_APPS)
    desktop = _desktop(monkeypatch)

    response, status, _ = desktop.launch_app("Command Promp", app_id=CMD_ID)
    assert status == 1
    assert "no longer matches" in response
    assert not any(c.startswith("Start-Process") for c in commands)


def test_pinned_launch_refuses_an_entry_that_now_names_another_app(monkeypatch) -> None:
    commands = _powershell(monkeypatch, START_APPS)
    desktop = _desktop(monkeypatch)

    _, status, _ = desktop.launch_app("Notepad", app_id="Somebody.Else_1!App")
    assert status == 1
    assert not any(c.startswith("Start-Process") for c in commands)


def test_pinned_launch_starts_exactly_the_approved_app(monkeypatch) -> None:
    commands = _powershell(monkeypatch, START_APPS)
    desktop = _desktop(monkeypatch)

    _, status, _ = desktop.launch_app("notepad", app_id=NOTEPAD_ID)
    assert status == 0
    assert commands[-1] == f"Start-Process 'shell:AppsFolder\\{NOTEPAD_ID}'"


def _window(name: str, handle: int) -> "Window":
    return Window(
        name=name,
        is_browser=False,
        depth=0,
        status=Status.NORMAL,
        bounding_box=BoundingBox(left=0, top=0, right=10, bottom=10, width=10, height=10),
        handle=handle,
        process_id=handle,
    )


def test_find_window_by_handle_is_exact() -> None:
    desktop = Desktop.__new__(Desktop)
    desktop.get_windows = Mock(
        return_value=([_window("Untitled - Notepad", 1), _window("Notepad++", 2)], {1, 2})
    )
    window, _ = desktop._find_window_by_handle(2)
    assert window.name == "Notepad++"
    missing, error = desktop._find_window_by_handle(3)
    assert missing is None and "3" in error


def test_switch_with_a_handle_does_not_match_names(monkeypatch) -> None:
    desktop = Desktop.__new__(Desktop)
    desktop._find_window_by_name = Mock(side_effect=AssertionError("fuzzy match used"))
    desktop._find_window_by_handle = Mock(return_value=(None, "No window with handle 9"))
    assert desktop.switch_app("anything", window_handle=9) == ("No window with handle 9", 1)


def test_resize_with_a_handle_does_not_match_names() -> None:
    desktop = Desktop.__new__(Desktop)
    desktop._find_window_by_name = Mock(side_effect=AssertionError("fuzzy match used"))
    desktop._find_window_by_handle = Mock(return_value=(None, "No window with handle 9"))
    assert desktop.resize_app(name="x", window_handle=9) == ("No window with handle 9", 1)


def test_resolve_target_describes_points_labels_and_windows(monkeypatch) -> None:
    desktop = SimpleNamespace(
        desktop_state=object(),
        get_coordinates_from_label=lambda label: (label * 10, label * 20),
        _is_password=lambda control: control.Name == "Password",
        _find_window_by_name=lambda name, refresh_state: (_window("Untitled - Notepad", 7), ""),
    )
    monkeypatch.setattr(vanator.win32gui, "GetForegroundWindow", lambda: 7)
    monkeypatch.setattr(vanator.win32gui, "GetWindowText", lambda handle: f"title {handle}")
    monkeypatch.setattr(vanator.win32gui, "WindowFromPoint", lambda point: 7)
    monkeypatch.setattr(vanator.win32gui, "GetAncestor", lambda handle, flag: handle)
    monkeypatch.setattr(vanator, "_window_process_name", lambda handle: "notepad.exe")
    names = {(10, 20): "Password", (5, 6): "Save"}
    monkeypatch.setattr(
        vanator.uia,
        "ControlFromPoint",
        lambda x, y: SimpleNamespace(Name=names[(x, y)], ControlTypeName="EditControl"),
    )

    result = vanator.resolve_target(desktop, label=1, locs="[[5, 6]]", window_name="notpad")

    assert result["foreground"] == {"process": "notepad.exe", "title": "title 7", "handle": 7}
    assert [p["loc"] for p in result["points"]] == [[10, 20], [5, 6]]
    assert result["points"][0]["is_password"] is True
    assert result["points"][1]["element_name"] == "Save"
    assert result["window"] == {
        "title": "Untitled - Notepad",
        "process": "notepad.exe",
        "handle": 7,
    }


def test_internal_tools_never_take_desktop_control() -> None:
    for name in ("VanatorResolveApp", "VanatorResolveTarget"):
        assert control_policy.requires_control("strict", name) is True  # strict gates everything
        assert control_policy.requires_control("balanced", name) is False


class _RecordingDesktop:
    def __init__(self) -> None:
        self.calls: list[tuple[object, ...]] = []

    def app(self, mode, name, window_loc, window_size, **pinned) -> str:
        self.calls.append((mode, name, pinned))
        return "ok"


async def _call_app(arguments: dict[str, object]):
    from fastmcp import Client, FastMCP

    from windows_mcp.tools import app

    desktop = _RecordingDesktop()
    mcp = FastMCP("vanator-app")
    app.register(mcp, get_desktop=lambda: desktop, get_analytics=lambda: None)
    async with Client(mcp) as client:
        result = await client.call_tool("App", arguments, raise_on_error=False)
    return result, desktop.calls


@pytest.mark.asyncio
async def test_app_passes_pins_through_and_rejects_them_on_other_modes() -> None:
    result, calls = await _call_app({"mode": "launch", "name": "notepad", "app_id": NOTEPAD_ID})
    assert not result.is_error
    assert calls == [("launch", "notepad", {"app_id": NOTEPAD_ID})]

    result, calls = await _call_app({"mode": "switch", "name": "x", "window_handle": 7})
    assert calls == [("switch", "x", {"window_handle": 7})]

    for arguments in (
        {"mode": "switch", "name": "x", "app_id": NOTEPAD_ID},
        {"mode": "launch", "app_id": NOTEPAD_ID},
        {"mode": "launch", "name": "x", "window_handle": 7},
    ):
        result, calls = await _call_app(arguments)
        assert result.is_error and calls == [], arguments
