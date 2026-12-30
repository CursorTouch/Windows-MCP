"""Read-only profile at the MCP boundary, using inert tools only."""

from typing import Literal

import pytest
from fastmcp import Client, FastMCP

from windows_mcp.tools.mode_permissions import ModePermissions
from windows_mcp.tools.read_only import ReadOnlyProfile

READ_ONLY_TOOLS = {
    "ControlStatus",
    "DisplayInventory",
    "Screenshot",
    "Snapshot",
    "Wait",
    "WaitFor",
    "FileSystem",
    "Process",
    "Registry",
    "Clipboard",
}
# "future" stands for a mode added later without being reviewed for the profile.
MODES = {
    "FileSystem": (
        {"read", "list", "search", "info"},
        {"write", "copy", "move", "delete", "recycle", "future"},
    ),
    "Process": ({"list"}, {"kill", "future"}),
    "Registry": ({"get", "list"}, {"set", "delete", "future"}),
    "Clipboard": ({"get"}, {"set", "future"}),
}
ALLOWED_MODES = [(tool, mode) for tool, (allowed, _) in MODES.items() for mode in sorted(allowed)]
DENIED_MODES = [(tool, mode) for tool, (_, denied) in MODES.items() for mode in sorted(denied)]


def build(rules=None):
    """Return a server, its profile and the calls that reached a handler.

    Disallowed tools stay registered, so only the middleware can block them.
    """
    mcp = FastMCP("read-only")
    calls = []

    def add_plain(name):
        @mcp.tool(name=name)
        def plain():
            calls.append((name, None))
            return "ok"

    def add_capture(name):
        @mcp.tool(name=name)
        def capture(display: int = 0, save_path: str | None = None):
            calls.append((name, save_path))
            return "ok"

    def add_modal(name, modes):
        @mcp.tool(name=name)
        def modal(mode: Literal[modes]):
            calls.append((name, mode))
            return "ok"

    for name in ("DisplayInventory", "Wait", "WaitFor", "Click", "PowerShell", "FutureTool"):
        add_plain(name)
    for name in ("Screenshot", "Snapshot"):
        add_capture(name)
    for name, (allowed, denied) in MODES.items():
        add_modal(name, tuple(sorted(allowed | denied)))

    @mcp.tool(name="ControlStatus")
    def control_status(release: bool = False):
        calls.append(("ControlStatus", release))
        return "ok"

    # A new tool must not be trusted because its mode has a familiar name.
    @mcp.tool(name="FutureModal")
    def future_modal(mode: Literal["get", "list", "read"] = "read"):
        calls.append(("FutureModal", mode))
        return "ok"

    if rules is not None:
        mcp.add_middleware(ModePermissions(mcp, rules))
    profile = ReadOnlyProfile(mcp)
    mcp.add_middleware(profile)
    return mcp, profile, calls


async def is_error(mcp, tool, arguments=None):
    async with Client(mcp) as client:
        result = await client.call_tool(tool, arguments or {}, raise_on_error=False)
    return result.is_error


def test_enabled_tools_is_the_exact_positive_set():
    _, profile, _ = build()
    assert profile.enabled_tools == READ_ONLY_TOOLS


@pytest.mark.parametrize("tool", ["DisplayInventory", "Wait", "WaitFor"])
async def test_observation_tools_reach_handler(tool):
    mcp, _, calls = build()
    assert not await is_error(mcp, tool)
    assert calls == [(tool, None)]


@pytest.mark.parametrize("release", [False, True])
async def test_control_status_and_safety_handback_are_allowed(release):
    mcp, _, calls = build()
    assert not await is_error(mcp, "ControlStatus", {"release": release})
    assert calls == [("ControlStatus", release)]


@pytest.mark.parametrize(
    "tool,arguments",
    [
        ("Click", {}),
        ("PowerShell", {}),
        ("FutureTool", {}),
        ("FutureModal", {}),
        ("FutureModal", {"mode": "read"}),
    ],
)
async def test_other_tools_are_denied_while_still_registered(tool, arguments):
    mcp, _, calls = build()
    assert await is_error(mcp, tool, arguments)
    assert calls == []


@pytest.mark.parametrize("tool", ["Screenshot", "Snapshot"])
async def test_in_memory_capture_is_allowed(tool):
    mcp, _, calls = build()
    assert not await is_error(mcp, tool, {"display": 1})
    assert calls == [(tool, None)]


@pytest.mark.parametrize("tool", ["Screenshot", "Snapshot"])
@pytest.mark.parametrize("save_path", [r"C:\inert\capture.png", "C:\\inert\\", "capture.png"])
async def test_saving_a_capture_is_denied(tool, save_path):
    mcp, _, calls = build()
    assert await is_error(mcp, tool, {"save_path": save_path})
    assert calls == []


async def test_capture_schemas_hide_save_path():
    mcp, _, _ = build()
    async with Client(mcp) as client:
        listed = {tool.name: tool.input_schema for tool in await client.list_tools()}
    for name in ("Screenshot", "Snapshot"):
        assert "save_path" not in listed[name]["properties"]
        assert "display" in listed[name]["properties"]


@pytest.mark.parametrize("tool,mode", ALLOWED_MODES)
async def test_read_modes_reach_handler(tool, mode):
    mcp, _, calls = build()
    assert not await is_error(mcp, tool, {"mode": mode})
    assert calls == [(tool, mode)]


@pytest.mark.parametrize("tool,mode", DENIED_MODES)
async def test_other_modes_are_denied(tool, mode):
    mcp, _, calls = build()
    assert await is_error(mcp, tool, {"mode": mode})
    assert calls == []


async def test_user_rules_narrow_but_never_widen_the_profile():
    mcp, profile, calls = build({"FileSystem": ["read", "write"]})
    assert profile.enabled_tools == READ_ONLY_TOOLS
    assert not await is_error(mcp, "FileSystem", {"mode": "read"})
    for mode in ("list", "write", "delete"):
        assert await is_error(mcp, "FileSystem", {"mode": mode})
    # A tool without a user rule keeps the profile's own modes.
    assert not await is_error(mcp, "Registry", {"mode": "list"})
    assert calls == [("FileSystem", "read"), ("Registry", "list")]


async def test_empty_intersection_disables_only_that_tool():
    mcp, profile, calls = build({"Process": ["kill"]})
    assert profile.enabled_tools == READ_ONLY_TOOLS - {"Process"}
    for mode in ("list", "kill"):
        assert await is_error(mcp, "Process", {"mode": mode})
    assert calls == []
