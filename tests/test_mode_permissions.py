"""Mode permissions at the MCP boundary, using inert tools only."""

from typing import Literal

import pytest
from fastmcp import Client, FastMCP

from windows_mcp.tools import register_all
from windows_mcp.tools.mode_permissions import ModePermissions


def build(rules=None):
    """Return a server with inert tools and the list of calls that reached a handler."""
    mcp = FastMCP("mode-permissions")
    calls = []

    @mcp.tool(name="App")
    def app(mode: Literal["launch", "resize", "switch"] = "launch", name: str | None = None):
        calls.append(("App", mode))
        return mode

    @mcp.tool(name="Clipboard")
    def clipboard(mode: Literal["get", "set"], text: str | None = None):
        calls.append(("Clipboard", mode))
        return mode

    @mcp.tool(name="Wait")
    def wait(duration: int = 0):
        calls.append(("Wait", duration))
        return "waited"

    if rules is not None:
        mcp.add_middleware(ModePermissions(mcp, rules))
    return mcp, calls


async def schemas(mcp):
    async with Client(mcp) as client:
        return {tool.name: tool.input_schema for tool in await client.list_tools()}


def advertised(schema):
    mode = schema["properties"]["mode"]
    # A single choice may be published as either "const" or a one-item "enum".
    return {mode["const"]} if "const" in mode else set(mode["enum"])


async def test_list_tools_advertises_only_allowed_modes():
    original = await schemas(build()[0])
    mcp, _ = build({"App": ["resize", "switch"], "Clipboard": ["get"]})
    listed = await schemas(mcp)

    assert listed.keys() == original.keys()
    assert advertised(listed["App"]) == {"resize", "switch"}
    assert advertised(listed["Clipboard"]) == {"get"}
    # "launch" is App's default, but a call that relies on it is now denied.
    assert listed["App"]["properties"]["mode"].get("default") != "launch"
    assert "mode" in listed["App"]["required"]
    assert listed["App"]["properties"]["name"] == original["App"]["properties"]["name"]
    assert await schemas(mcp) == listed


async def test_allowed_default_stays_advertised():
    mcp, _ = build({"App": ["launch"]})
    app = (await schemas(mcp))["App"]
    assert advertised(app) == {"launch"}
    assert app["properties"]["mode"]["default"] == "launch"
    assert "mode" not in app.get("required", [])


async def test_unconfigured_tools_are_unchanged():
    original = await schemas(build()[0])
    mcp, calls = build({"App": ["switch"]})
    listed = await schemas(mcp)
    assert listed["Clipboard"] == original["Clipboard"]
    assert listed["Wait"] == original["Wait"]

    async with Client(mcp) as client:
        await client.call_tool("Clipboard", {"mode": "set"})
        await client.call_tool("Wait", {})
    assert calls == [("Clipboard", "set"), ("Wait", 0)]


@pytest.mark.parametrize(
    "rules,tool,arguments",
    [
        pytest.param({"App": ["switch"]}, "App", {"mode": "launch"}, id="explicit"),
        pytest.param({"App": ["switch"]}, "App", {}, id="omitted-disallowed-default"),
        pytest.param({"App": ["switch"]}, "App", {"name": "x"}, id="default-with-other-args"),
        pytest.param({"Clipboard": ["get"]}, "Clipboard", {"mode": "set"}, id="required-mode"),
        pytest.param({"Clipboard": ["get"]}, "Clipboard", {}, id="omitted-required-mode"),
    ],
)
async def test_denied_call_does_not_reach_handler(rules, tool, arguments):
    mcp, calls = build(rules)
    async with Client(mcp) as client:
        result = await client.call_tool(tool, arguments, raise_on_error=False)
    assert result.is_error
    assert calls == []


@pytest.mark.parametrize(
    "mode", [None, "", "unknown", "LAUNCH", " launch", 1, True, ["launch"], {"launch": "launch"}]
)
async def test_malformed_mode_does_not_reach_handler(mode):
    # The default is allowed, so a malformed value must not fall back to it.
    mcp, calls = build({"App": ["launch"]})
    async with Client(mcp) as client:
        result = await client.call_tool("App", {"mode": mode}, raise_on_error=False)
    assert result.is_error
    assert calls == []


@pytest.mark.parametrize("configured_name", ["App", "app", "APP"])
async def test_allowed_calls_and_default_reach_handler(configured_name):
    mcp, calls = build({configured_name: ["launch", "switch"]})
    async with Client(mcp) as client:
        assert (await client.call_tool("App", {})).content[0].text == "launch"
        assert (await client.call_tool("App", {"mode": "switch"})).content[0].text == "switch"
        denied = await client.call_tool("App", {"mode": "resize"}, raise_on_error=False)
    assert denied.is_error
    assert calls == [("App", "launch"), ("App", "switch")]


@pytest.mark.parametrize(
    "rules",
    [
        pytest.param({"Missing": ["get"]}, id="unknown-tool"),
        pytest.param({"App": ["switch", "missing"]}, id="unknown-mode"),
        pytest.param({"App": ["Switch"]}, id="mode-case-is-exact"),
        pytest.param({"Wait": ["get"]}, id="non-modal-tool"),
        pytest.param({"App": []}, id="empty-list"),
        pytest.param({"App": ["launch"], "app": ["switch"]}, id="duplicate-tool-name"),
    ],
)
def test_invalid_rules_are_rejected(rules):
    mcp, _ = build()
    with pytest.raises(ValueError):
        ModePermissions(mcp, rules)


async def test_real_modal_schemas_can_be_restricted():
    """Registers the real tools for their schemas only; none is called."""

    def server():
        mcp = FastMCP("mode-permissions-real")
        register_all(mcp, get_desktop=lambda: None, get_analytics=lambda: None)
        return mcp

    rules = {
        "App": ["switch"],
        "Clipboard": ["get"],
        "FileSystem": ["read", "list"],
        "Process": ["list"],
        "Registry": ["get", "list"],
    }
    original = await schemas(server())
    mcp = server()
    mcp.add_middleware(ModePermissions(mcp, rules))
    listed = await schemas(mcp)

    assert listed.keys() == original.keys()
    for name, schema in listed.items():
        if name in rules:
            assert advertised(schema) == set(rules[name])
        else:
            assert schema == original[name]
