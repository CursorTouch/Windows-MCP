"""The windows of the program that launched the server stay out of UI Automation (#383)."""

from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

import pytest

import windows_mcp.uia as uia
from windows_mcp.desktop.service import Desktop
from windows_mcp.desktop.views import DesktopState, Status, Window
from windows_mcp.desktop.window_list import WindowInfo
from windows_mcp.tools import _snapshot_helpers as helpers
from windows_mcp.tools.input import _matches_wait_condition
from windows_mcp.tree import host_process
from windows_mcp.tree.budget import TreeElementBudget
from windows_mcp.tree.service import Tree
from windows_mcp.tree.views import BoundingBox, TreeState

HOST = "windows_mcp.tree.host_process"
SERVICE = "windows_mcp.desktop.service"
TREE_SERVICE = "windows_mcp.tree.service"

# Launch chain used by the tests, nearest parent first:
# server <- uv (11) <- client CLI (12) <- editor (13) <- shell (14) <- winlogon (15)
SHELL_PID = 14
CHAIN = [(11, 1.0), (12, 2.0), (13, 3.0), (SHELL_PID, 4.0), (15, 5.0)]

ENV_VAR = "WINDOWS_MCP_EXCLUDE_HOST_PROCESS"
ONE_WINDOW_NOTE = (
    "Not listed: 1 window of the program that launched this server. "
    "Set WINDOWS_MCP_EXCLUDE_HOST_PROCESS=0 to list them."
)
FOCUSED_NOTE = (
    "Not listed: the focused window belongs to the program that launched this server. "
    "Set WINDOWS_MCP_EXCLUDE_HOST_PROCESS=0 to list it."
)


def _fake_process(pid, started):
    return SimpleNamespace(pid=pid, create_time=lambda: started)


@pytest.fixture
def launch_chain(monkeypatch):
    """Enable the host exclusion and give the server a known launch chain."""
    monkeypatch.setenv("WINDOWS_MCP_EXCLUDE_HOST_PROCESS", "1")
    started = dict(CHAIN)

    def process(pid=None):
        if pid is None:
            return SimpleNamespace(parents=lambda: [_fake_process(p, s) for p, s in CHAIN])
        if pid not in started:
            raise ProcessLookupError(pid)
        return _fake_process(pid, started[pid])

    monkeypatch.setattr(f"{HOST}.psutil.Process", process)
    monkeypatch.setattr(f"{HOST}._shell_process_id", lambda: SHELL_PID)
    # In these tests a window handle is its owner's PID plus 1000.
    monkeypatch.setattr(
        f"{HOST}.win32process.GetWindowThreadProcessId", lambda handle: (1, handle - 1000)
    )
    host_process.host_processes.cache_clear()
    yield started
    host_process.host_processes.cache_clear()


class TestHostProcesses:
    def test_chain_stops_before_the_desktop_shell(self, launch_chain):
        # The shell owns the taskbar and the desktop: it and everything above it
        # must stay reachable.
        assert host_process.host_processes() == {11: 1.0, 12: 2.0, 13: 3.0}

    def test_whole_chain_is_kept_when_there_is_no_shell_window(self, launch_chain, monkeypatch):
        monkeypatch.setattr(f"{HOST}._shell_process_id", lambda: 0)
        host_process.host_processes.cache_clear()
        assert set(host_process.host_processes()) == {11, 12, 13, 14, 15}

    def test_unreadable_chain_yields_no_hosts(self, launch_chain, monkeypatch):
        def process(pid=None):
            raise OSError("access denied")

        monkeypatch.setattr(f"{HOST}.psutil.Process", process)
        host_process.host_processes.cache_clear()
        assert host_process.host_processes() == {}


class TestIsHostWindow:
    def test_window_of_a_launching_process_is_a_host_window(self, launch_chain):
        assert host_process.is_host_window(1013) is True

    def test_window_of_another_process_is_not(self, launch_chain):
        assert host_process.is_host_window(1099) is False

    def test_shell_window_is_not_a_host_window(self, launch_chain):
        assert host_process.is_host_window(1000 + SHELL_PID) is False

    def test_reused_pid_is_not_a_host_window(self, launch_chain):
        # The launcher exited and Windows gave its PID to an unrelated program.
        launch_chain[13] = 99.0
        assert host_process.is_host_window(1013) is False

    def test_unresolvable_owner_is_not_a_host_window(self, launch_chain, monkeypatch):
        def no_owner(handle):
            raise OSError("invalid window handle")

        monkeypatch.setattr(f"{HOST}.win32process.GetWindowThreadProcessId", no_owner)
        assert host_process.is_host_window(1013) is False

    @pytest.mark.parametrize("value", ["0", "false", "No", " OFF "])
    def test_opt_out_disables_the_check(self, launch_chain, monkeypatch, value):
        monkeypatch.setenv("WINDOWS_MCP_EXCLUDE_HOST_PROCESS", value)
        with patch(f"{HOST}.win32process.GetWindowThreadProcessId") as owner_lookup:
            assert host_process.is_host_window(1013) is False
        owner_lookup.assert_not_called()


@pytest.fixture
def transport(monkeypatch):
    """Let a test choose the transport; the default is restored afterwards."""
    monkeypatch.setattr(host_process, "_enabled_by_default", False)
    return host_process.set_transport


class TestDefaultFollowsTheTransport:
    """Only a stdio server is started by its client, so only there is it on by default."""

    @pytest.mark.parametrize("value", [None, "", "  ", "anything"])
    def test_on_by_default_over_stdio(self, transport, value):
        transport("stdio")
        env = {} if value is None else {ENV_VAR: value}
        assert host_process.host_exclusion_enabled(env) is True

    @pytest.mark.parametrize("name", ["sse", "streamable-http"])
    @pytest.mark.parametrize("value", [None, "", "  ", "anything"])
    def test_off_by_default_over_http(self, transport, name, value):
        transport(name)
        env = {} if value is None else {ENV_VAR: value}
        assert host_process.host_exclusion_enabled(env) is False

    def test_off_by_default_when_no_server_was_started(self, transport):
        assert host_process.host_exclusion_enabled({}) is False

    @pytest.mark.parametrize("name", ["stdio", "sse", "streamable-http"])
    @pytest.mark.parametrize("value", ["1", "true", "Yes", " ON "])
    def test_variable_switches_it_on_for_any_transport(self, transport, name, value):
        transport(name)
        assert host_process.host_exclusion_enabled({ENV_VAR: value}) is True

    @pytest.mark.parametrize("name", ["stdio", "sse", "streamable-http"])
    @pytest.mark.parametrize("value", ["0", "false", "No", " OFF "])
    def test_variable_switches_it_off_for_any_transport(self, transport, name, value):
        transport(name)
        assert host_process.host_exclusion_enabled({ENV_VAR: value}) is False

    @pytest.mark.parametrize(
        ("name", "expected"), [("stdio", True), ("sse", False), ("streamable-http", False)]
    )
    def test_run_server_sets_the_default_from_its_transport(
        self, transport, monkeypatch, name, expected
    ):
        from windows_mcp import __main__ as wm

        monkeypatch.setattr(wm, "_build_mcp", lambda: SimpleNamespace(run=lambda **kwargs: None))
        monkeypatch.setattr(wm, "_control_notifier", None)

        wm._run_server(transport=name, host="127.0.0.1", port=8765)

        assert host_process.host_exclusion_enabled({}) is expected

    def test_stdio_default_skips_host_windows_without_the_variable(
        self, launch_chain, transport, monkeypatch
    ):
        monkeypatch.delenv(ENV_VAR)
        assert host_process.is_host_window(1013) is False
        transport("stdio")
        assert host_process.is_host_window(1013) is True
        transport("streamable-http")
        assert host_process.is_host_window(1013) is False


class TestNotListedNote:
    def test_no_note_when_nothing_was_left_out(self):
        assert host_process.host_windows_note(0) == ""

    def test_one_window(self):
        assert host_process.host_windows_note(1) == ONE_WINDOW_NOTE

    def test_several_windows(self):
        assert host_process.host_windows_note(3) == ONE_WINDOW_NOTE.replace(
            "1 window ", "3 windows "
        )

    def test_counts_only_host_windows(self, launch_chain):
        assert host_process.count_host_windows([1011, 1013, 1099, 1000 + SHELL_PID]) == 2

    def test_counts_nothing_when_switched_off(self, launch_chain, monkeypatch):
        monkeypatch.setenv(ENV_VAR, "0")
        assert host_process.count_host_windows([1011, 1013, 1099]) == 0


def test_tree_walk_never_enters_a_host_window(launch_chain, monkeypatch):
    desktop = MagicMock()
    desktop.is_window_browser.return_value = False
    tree = MagicMock()
    tree.desktop = desktop
    tree.element_budget = TreeElementBudget()
    monkeypatch.delenv("WINDOWS_MCP_EXCLUDE_PROCESSES", raising=False)

    uia_attempts = []

    def control_from_handle(handle):
        uia_attempts.append(handle)
        return MagicMock(ClassName="SomeWindow", Name="Some Window")

    monkeypatch.setattr(f"{TREE_SERVICE}.ControlFromHandle", control_from_handle)
    traversed = []
    tree.get_nodes.side_effect = lambda handle, is_browser, use_dom=False: (
        traversed.append(handle) or ([], [], [], None)
    )

    result = Tree.get_window_wise_nodes(tree, [1013, 1099], False)

    assert uia_attempts == [1099]
    assert traversed == [1099]
    # A window skipped on purpose is not a failed capture.
    assert result[3] == []


def _capture(foreground, *, handles=(1013, 1099), region=None, rects=None):
    """Run `Desktop.get_state` over fake windows, one per handle.

    Returns:
        The state, the handles UI Automation was asked about, and the `sleep` mock.
    """
    controls = {}
    for handle in handles:
        control = MagicMock(spec=uia.WindowControl)
        control.Name = f"Window {handle}"
        control.ClassName = "FakeWindowClass"
        control.NativeWindowHandle = handle
        control.ProcessId = handle - 1000
        control.BoundingRectangle = uia.Rect(0, 0, 800, 600)
        control.GetPattern.return_value = SimpleNamespace(CanMinimize=True, CanMaximize=True)
        control.GetParentControl.return_value = None
        controls[handle] = control

    uia_attempts = []

    def control_from_handle(handle):
        uia_attempts.append(handle)
        return controls[handle]

    screen = BoundingBox(left=0, top=0, right=1920, bottom=1080, width=1920, height=1080)
    with (
        patch.object(Desktop, "__init__", lambda self: None),
        patch.object(Desktop, "get_controls_handles", return_value=list(handles)),
        patch.object(Desktop, "get_displays", return_value=[]),
        patch.object(Desktop, "get_cursor_location", return_value=(0, 0)),
        patch.object(Desktop, "get_screen_box", return_value=screen),
        patch.object(Desktop, "is_window_browser", return_value=False),
        patch(f"{SERVICE}.get_current_desktop", return_value={"name": "Desktop 1"}),
        patch(f"{SERVICE}.get_all_desktops", return_value=[{"name": "Desktop 1"}]),
        patch(f"{SERVICE}.sleep") as sleep,
        patch(f"{SERVICE}.uia.ControlFromHandle", side_effect=control_from_handle),
        patch(f"{SERVICE}.uia.GetForegroundWindow", return_value=foreground),
        patch(f"{SERVICE}.uia.GetRootControl", return_value=SimpleNamespace(NativeWindowHandle=1)),
        patch(f"{SERVICE}.uia.IsIconic", return_value=False),
        patch(f"{SERVICE}.uia.IsZoomed", return_value=False),
        patch(f"{SERVICE}.uia.IsWindowVisible", return_value=True),
        patch(
            f"{SERVICE}.win32gui.GetWindowRect", side_effect=lambda handle: (rects or {})[handle]
        ),
    ):
        desktop = Desktop()
        desktop.tree = MagicMock()
        desktop.tree.get_state.return_value = TreeState()
        desktop.tree.screen_box = screen
        state = desktop.get_state(use_vision=False, use_ui_tree=True, region=region)
    return state, uia_attempts, sleep


@pytest.mark.parametrize("foreground", [1013, 1099], ids=["host-in-front", "other-in-front"])
def test_snapshot_omits_host_windows_before_metadata(launch_chain, monkeypatch, foreground):
    monkeypatch.delenv("WINDOWS_MCP_EXCLUDE_PROCESSES", raising=False)

    state, uia_attempts, sleep = _capture(foreground)

    assert 1013 not in uia_attempts
    listed = state.windows + ([state.active_window] if state.active_window else [])
    assert [window.handle for window in listed] == [1099]
    assert (state.active_window.handle if state.active_window else None) == (
        1099 if foreground == 1099 else None
    )
    # The window left out is reported once: under the focused window when it is in
    # front, with the window list otherwise.
    if foreground == 1013:
        assert state.active_window_to_string() == FOCUSED_NOTE
        assert "Not listed" not in state.windows_to_string()
        # A host window in front is a settled answer, not a focus change to wait out.
        sleep.assert_not_called()
    else:
        assert "Window 1099" in state.active_window_to_string()
        assert state.windows_to_string() == ONE_WINDOW_NOTE


def test_snapshot_reports_nothing_when_switched_off(launch_chain, monkeypatch):
    monkeypatch.delenv("WINDOWS_MCP_EXCLUDE_PROCESSES", raising=False)
    monkeypatch.setenv(ENV_VAR, "0")

    state, uia_attempts, _ = _capture(1013)

    assert set(uia_attempts) == {1013, 1099}
    assert state.active_window.handle == 1013
    assert (state.host_windows_not_listed, state.active_window_is_host) == (0, False)


class TestRegionCapture:
    """A region capture lists the windows inside the region; the note counts the same ones."""

    REGION = [0, 0, 400, 300]
    HANDLES = (1013, 1012, 1099)
    # 1012 overlaps the region, 1013 lies to the right of it.
    RECTS = {1012: (0, 0, 800, 600), 1013: (1000, 0, 1800, 600)}

    def _capture(self, foreground):
        state, uia_attempts, _ = _capture(
            foreground, handles=self.HANDLES, region=self.REGION, rects=self.RECTS
        )
        assert not {1012, 1013} & set(uia_attempts)
        return state

    def test_host_window_outside_the_region_is_not_counted(self, launch_chain):
        state = self._capture(1099)

        assert state.host_windows_not_listed == 1
        assert state.active_window_is_host is False

    def test_focused_host_window_outside_the_region_is_not_reported(self, launch_chain):
        state = self._capture(1013)

        assert state.active_window_to_string() == "No active window found"
        assert state.host_windows_not_listed == 1

    def test_focused_host_window_inside_the_region_is_reported(self, launch_chain):
        state = self._capture(1012)

        assert state.active_window_to_string() == FOCUSED_NOTE
        assert state.host_windows_not_listed == 0

    def test_window_with_an_unreadable_rectangle_is_counted(self, launch_chain):
        state, _, _ = _capture(1099, handles=self.HANDLES, region=self.REGION, rects={})

        assert state.host_windows_not_listed == 2


def _window(name: str, handle: int) -> Window:
    box = BoundingBox(left=0, top=0, right=800, bottom=600, width=800, height=600)
    return Window(
        name=name,
        is_browser=False,
        depth=0,
        status=Status.NORMAL,
        bounding_box=box,
        handle=handle,
        process_id=handle - 1000,
    )


def _snapshot_text(state: DesktopState) -> str:
    """Render `state` the way the Snapshot tool answers."""
    desktop = MagicMock()
    desktop.get_state.return_value = state
    capture = helpers.capture_desktop_state(
        desktop,
        use_vision=False,
        use_dom=False,
        use_annotation=False,
        use_ui_tree=True,
        width_reference_line=None,
        height_reference_line=None,
        display=None,
        region=None,
        tool_name="test",
    )
    return helpers.build_snapshot_response(capture, include_ui_details=True)[0]


def _section(text: str, title: str) -> list[str]:
    """Return the non-empty lines of one section of a Snapshot answer."""
    lines = [line.strip() for line in text.splitlines()]
    start = lines.index(title) + 1
    end = next((i for i in range(start, len(lines)) if not lines[i]), len(lines))
    return lines[start:end]


def _state(**overrides) -> DesktopState:
    fields = {
        "active_desktop": {"name": "Desktop 1"},
        "all_desktops": [{"name": "Desktop 1"}],
        "active_window": _window("Notepad", 1099),
        "windows": [_window("Calculator", 1098)],
        "tree_state": TreeState(),
    }
    return DesktopState(**(fields | overrides))


class TestSnapshotSaysWhatItLeftOut:
    def test_window_list_ends_with_the_note(self):
        text = _snapshot_text(_state(host_windows_not_listed=2))

        opened = _section(text, "Opened Windows:")
        assert opened[-1] == ONE_WINDOW_NOTE.replace("1 window ", "2 windows ")
        assert any("Calculator" in line for line in opened)
        assert not any("Not listed" in line for line in _section(text, "Focused Window:"))

    def test_note_stands_in_for_an_empty_window_list(self):
        text = _snapshot_text(_state(windows=[], host_windows_not_listed=1))

        assert _section(text, "Opened Windows:") == [ONE_WINDOW_NOTE]

    def test_focused_host_window_is_explained(self):
        text = _snapshot_text(_state(active_window=None, active_window_is_host=True))

        assert _section(text, "Focused Window:") == [FOCUSED_NOTE]
        assert "No active window found" not in text
        assert not any("Not listed" in line for line in _section(text, "Opened Windows:"))

    def test_nothing_is_added_when_no_host_window_is_open(self):
        text = _snapshot_text(_state(active_window=None, windows=[]))

        assert _section(text, "Focused Window:") == ["No active window found"]
        assert _section(text, "Opened Windows:") == ["No windows found"]
        assert "Not listed" not in text


class TestAppSaysWhatItLeftOut:
    """`App` cannot find the launching program's window by name; it says why."""

    @pytest.fixture(autouse=True)
    def _win32_windows(self, monkeypatch):
        """The Win32 list names every window, those of the launching program too."""
        box = BoundingBox(left=0, top=0, right=800, bottom=600, width=800, height=600)
        windows = [
            WindowInfo(
                handle=handle,
                title="main.py - Visual Studio Code",
                class_name="Chrome_WidgetWin_1",
                process_id=handle,
                process_name="Code.exe",
                status=Status.NORMAL,
                bounding_box=box,
            )
            for handle in (1013, 1012)
        ]
        # With the check switched off they would be found, and the test for that needs a name
        # that is not found.
        monkeypatch.setattr(
            "windows_mcp.desktop.window_list.list_windows",
            lambda: windows if host_process.host_exclusion_enabled() else [],
        )

    @staticmethod
    def _desktop(listed: list[Window]) -> Desktop:
        desktop = Desktop.__new__(Desktop)
        desktop.desktop_state = None
        desktop.get_windows = Mock(return_value=(listed, {window.handle for window in listed}))
        desktop.get_controls_handles = Mock(return_value=[1013, 1012, 1099])
        return desktop

    def test_name_not_found_mentions_the_host_windows(self, launch_chain):
        desktop = self._desktop([_window("Notepad", 1099)])

        window, error = desktop._find_window_by_name("Visual Studio Code", refresh_state=True)

        assert window is None
        assert error == "Application Visual Studio Code not found. " + ONE_WINDOW_NOTE.replace(
            "1 window ", "2 windows "
        )

    def test_empty_window_list_mentions_the_host_windows(self, launch_chain):
        desktop = self._desktop([])

        _, error = desktop._find_window_by_name("Visual Studio Code", refresh_state=True)

        assert error == "No windows found on the desktop. " + ONE_WINDOW_NOTE.replace(
            "1 window ", "2 windows "
        )

    def test_found_window_needs_no_note(self, launch_chain):
        notepad = _window("Notepad", 1099)
        desktop = self._desktop([notepad])

        assert desktop._find_window_by_name("Notepad", refresh_state=True) == (notepad, "")
        desktop.get_controls_handles.assert_not_called()

    def test_no_note_when_switched_off(self, launch_chain, monkeypatch):
        monkeypatch.setenv(ENV_VAR, "0")
        desktop = self._desktop([_window("Notepad", 1099)])

        _, error = desktop._find_window_by_name("Visual Studio Code", refresh_state=True)

        assert error == "Application Visual Studio Code not found."
        desktop.get_controls_handles.assert_not_called()

    def test_resize_without_a_name_explains_a_focused_host_window(self, launch_chain):
        desktop = Desktop.__new__(Desktop)
        desktop.get_windows = Mock(return_value=([], set()))

        with patch(f"{SERVICE}.uia.GetForegroundWindow", return_value=1013):
            response, status = desktop.resize_app(size=(800, 600))

        assert status == 1
        assert response == f"No active window found. {FOCUSED_NOTE}"


def test_wait_for_explains_a_focused_host_window():
    state = _state(active_window=None, active_window_is_host=True)

    matched, detail = _matches_wait_condition(state, "active_window", None, "Visual Studio Code")

    assert matched is False
    assert detail == (
        "active window was not listed: it belongs to the program that launched this server"
    )
