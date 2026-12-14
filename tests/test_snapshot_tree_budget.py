"""Snapshot's per-call max_tree_elements reaches the tree capture."""

import asyncio
from unittest.mock import MagicMock, patch

import pytest
from fastmcp.exceptions import ToolError

from windows_mcp.desktop.service import Desktop
from windows_mcp.desktop.views import DesktopState
from windows_mcp.tools import snapshot as snapshot_module
from windows_mcp.tools._snapshot_helpers import capture_desktop_state
from windows_mcp.tree.views import TreeState


@pytest.fixture(autouse=True)
def _restore_snapshot_globals():
    """register() publishes the tool on the module, which other test files use."""
    state, screenshot = snapshot_module.state_tool, snapshot_module.screenshot_tool
    yield
    snapshot_module.state_tool = state
    snapshot_module.screenshot_tool = screenshot


class FakeMCP:
    def __init__(self) -> None:
        self.tools = {}

    def tool(self, *, name, **kwargs):
        def decorator(func):
            self.tools[name] = func
            return func

        return decorator


def _register(desktop):
    mcp = FakeMCP()
    snapshot_module.register(mcp, get_desktop=lambda: desktop, get_analytics=lambda: None)
    return mcp.tools


class TestAsTreeBudget:
    def test_none_and_blank_keep_the_configured_limit(self):
        assert snapshot_module._as_tree_budget(None) is None
        assert snapshot_module._as_tree_budget("  ") is None

    def test_integer_and_numeric_string_are_accepted(self):
        assert snapshot_module._as_tree_budget(250) == 250
        assert snapshot_module._as_tree_budget("250") == 250

    @pytest.mark.parametrize("value", [0, -3, "0", "abc", True, 2.5])
    def test_a_bad_value_is_a_tool_error(self, value):
        with pytest.raises(ToolError):
            snapshot_module._as_tree_budget(value)


class TestSnapshotForwardsTheBudget:
    def test_the_budget_reaches_the_capture(self, monkeypatch):
        seen = {}
        monkeypatch.setattr(
            snapshot_module,
            "capture_desktop_state",
            lambda desktop, **kwargs: seen.update(kwargs) or {},
        )
        monkeypatch.setattr(snapshot_module, "build_snapshot_response", lambda *a, **k: ["ok"])

        tools = _register(object())

        assert asyncio.run(tools["Snapshot"](max_tree_elements=250)) == ["ok"]
        assert seen["max_tree_elements"] == 250
        assert seen["tool_name"] == "Snapshot tool"

    def test_without_the_argument_the_capture_keeps_the_default(self, monkeypatch):
        seen = {}
        monkeypatch.setattr(
            snapshot_module,
            "capture_desktop_state",
            lambda desktop, **kwargs: seen.update(kwargs) or {},
        )
        monkeypatch.setattr(snapshot_module, "build_snapshot_response", lambda *a, **k: ["ok"])

        tools = _register(object())

        asyncio.run(tools["Snapshot"]())

        assert seen["max_tree_elements"] is None

    def test_a_bad_budget_fails_before_capturing(self, monkeypatch):
        calls = []
        monkeypatch.setattr(
            snapshot_module,
            "capture_desktop_state",
            lambda desktop, **kwargs: calls.append(kwargs) or {},
        )

        tools = _register(object())

        with pytest.raises(ToolError):
            asyncio.run(tools["Snapshot"](max_tree_elements=0))
        assert calls == []


class TestCaptureDesktopStateForwardsTheBudget:
    def test_the_budget_reaches_desktop_get_state(self):
        seen = {}

        class FakeDesktop:
            def get_state(self, **kwargs):
                seen.update(kwargs)
                return DesktopState(
                    active_desktop={"name": "Desktop 1"},
                    all_desktops=[],
                    active_window=None,
                    windows=[],
                    tree_state=TreeState(),
                )

        capture_desktop_state(
            FakeDesktop(),
            use_vision=False,
            use_dom=False,
            use_annotation=False,
            use_ui_tree=True,
            width_reference_line=None,
            height_reference_line=None,
            display=None,
            region=None,
            tool_name="Snapshot tool",
            max_tree_elements=42,
        )

        assert seen["max_tree_elements"] == 42


class TestDesktopForwardsTheBudgetToTheTree:
    def test_the_budget_reaches_tree_get_state(self, monkeypatch):
        with patch.object(Desktop, "__init__", lambda self: None):
            desktop = Desktop()
        desktop.get_displays = lambda: []
        desktop.parse_region_selection = lambda region: None
        desktop.get_controls_handles = lambda: []
        desktop.get_windows = lambda controls_handles=None: ([], set())
        desktop.get_active_window = lambda windows=None: None
        desktop.get_cursor_location = lambda: (0, 0)
        desktop.tree = MagicMock()
        desktop.tree.get_state.return_value = TreeState()
        monkeypatch.setattr(
            "windows_mcp.desktop.service.get_current_desktop", lambda: {"name": "Desktop 1"}
        )
        monkeypatch.setattr("windows_mcp.desktop.service.get_all_desktops", lambda: [])

        desktop.get_state(use_vision=False, use_ui_tree=True, max_tree_elements=9)

        assert desktop.tree.get_state.call_args.kwargs["max_tree_elements"] == 9
