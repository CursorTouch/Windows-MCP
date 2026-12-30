"""Mode allowlists through the real serve configuration and middleware stack."""

import asyncio
import json
from unittest.mock import MagicMock

import pytest
from click.testing import CliRunner
from fastmcp.exceptions import ToolError

from windows_mcp import __main__ as cli
from windows_mcp.desktop import control
from windows_mcp.infrastructure.config import load_config, write_config
from windows_mcp.tools.control_notifications import ControlToolGate


def test_mode_rules_survive_config_rewrite(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text(
        '[tools]\nexclude = ["Click"]\n[tools.allowed_modes]\n'
        'Process = ["list"]\nRegistry = ["list", "get"]\n',
        encoding="utf-8",
    )
    write_config(load_config(path), path)
    tools = load_config(path).tools
    assert tools.exclude == ["Click"]
    assert tools.allowed_modes == {"Process": ["list"], "Registry": ["list", "get"]}


@pytest.fixture
def serve(tmp_path, monkeypatch):
    # Capture the server at run(), before the lifespan can touch the desktop.
    started = []
    monkeypatch.setattr(cli.FastMCP, "run", lambda server, **kwargs: started.append(server))
    monkeypatch.setattr(cli, "_mcp", None)
    monkeypatch.setattr(cli, "_control_notifier", None)
    monkeypatch.setattr(cli, "_control_config", cli.ControlConfig())
    monkeypatch.setattr(cli, "install_selfpipe_guard", lambda: None)
    monkeypatch.setattr(cli.asyncio, "set_event_loop_policy", lambda _: None)
    monkeypatch.setattr(control, "get_controller", MagicMock)
    for option in cli.serve.params:
        if option.envvar:
            monkeypatch.delenv(option.envvar, raising=False)
    monkeypatch.setenv("WINDOWS_MCP_AUDIT_LOG", str(tmp_path / "audit.jsonl"))

    def invoke(config, *args):
        path = tmp_path / "config.toml"
        path.write_text(config, encoding="utf-8")
        result = CliRunner().invoke(cli.main, ["serve", "--config", str(path), *args])
        return result, started

    return invoke


@pytest.mark.parametrize(
    "config",
    [
        '[tools]\nallowed_modes = ["list"]',
        '[tools.allowed_modes]\nProcess = "list"',
        '[tools.allowed_modes]\nProcess = ["list", 1]',
        '[tools.allowed_modes]\nProcess = ["typo"]',
    ],
)
def test_invalid_rule_prevents_startup_even_for_excluded_tool(serve, config):
    result, started = serve(config, "--exclude-tools", "Process")
    assert result.exit_code == 1
    assert "tools.allowed_modes" in result.output
    assert not started


@pytest.mark.parametrize("flag", ["--control", "--no-control"])
def test_denial_is_audited_before_desktop_control(serve, monkeypatch, tmp_path, flag):
    async def unexpected(*args, **kwargs):
        pytest.fail("Denied calls must not request desktop control")

    monkeypatch.setattr(ControlToolGate, "on_call_tool", unexpected)
    result, started = serve(
        '[tools.allowed_modes]\nClipboard = ["get"]',
        flag,
        "--tools",
        "Clipboard",
    )
    assert result.exit_code == 0, (result.output, result.exception)
    (server,) = started
    tools = asyncio.run(server.list_tools())
    assert {tool.name for tool in tools} == {"Clipboard", "ControlStatus"}
    clipboard = next(tool for tool in tools if tool.name == "Clipboard")
    assert clipboard.parameters["properties"]["mode"]["enum"] == ["get"]
    with pytest.raises(ToolError):
        asyncio.run(server.call_tool("Clipboard", {"mode": "set", "text": "private"}))
    record = json.loads((tmp_path / "audit.jsonl").read_text(encoding="utf-8"))
    assert record["tool"] == "Clipboard" and record["result"] == "error"
    assert record["arguments"]["text"] == "<redacted 7 chars>"


def test_oauth_and_tool_exclusions_keep_mode_rules(serve):
    result, started = serve(
        '[server]\ntransport = "streamable-http"\n'
        '[security]\noauth_client_id = "fixture"\noauth_client_secret = "test-only"\n'
        '[tools.allowed_modes]\nProcess = ["list"]\nRegistry = ["get"]',
        "--exclude-tools",
        "Registry",
    )
    assert result.exit_code == 0, (result.output, result.exception)
    (server,) = started
    tools = {tool.name: tool for tool in asyncio.run(server.list_tools())}
    assert "Registry" not in tools
    assert tools["Process"].parameters["properties"]["mode"]["enum"] == ["list"]


def test_read_only_profile_filters_real_registry(serve):
    result, started = serve("", "--read-only", "--no-control")
    assert result.exit_code == 0, (result.output, result.exception)
    (server,) = started
    tools = {tool.name: tool for tool in asyncio.run(server.list_tools())}
    modes = {
        "Clipboard": {"get"},
        "FileSystem": {"read", "list", "search", "info"},
        "Registry": {"get", "list"},
        "Process": {"list"},
    }
    assert set(tools) == {
        "ControlStatus",
        "DisplayInventory",
        "Screenshot",
        "Snapshot",
        "Wait",
        "WaitFor",
        *modes,
    }
    for name, allowed in modes.items():
        assert set(tools[name].parameters["properties"]["mode"]["enum"]) == allowed
        hints = tools[name].annotations.model_dump(by_alias=True)
        assert hints["readOnlyHint"] is True
        assert hints["destructiveHint"] is False
    assert tools["ControlStatus"].annotations.read_only_hint is False
    for name in ("Screenshot", "Snapshot"):
        assert "save_path" not in tools[name].parameters["properties"]
    assert "Read-only" in server.instructions


def test_default_profile_preserves_unrestricted_tools(serve):
    result, started = serve("")
    assert result.exit_code == 0, (result.output, result.exception)
    (server,) = started
    tools = {tool.name: tool for tool in asyncio.run(server.list_tools())}
    assert {"PowerShell", "Click", "App"} <= tools.keys()
    assert "save_path" in tools["Snapshot"].parameters["properties"]
    assert "kill" in tools["Process"].parameters["properties"]["mode"]["enum"]
    assert tools["Process"].annotations.destructive_hint is True


def test_read_only_respects_exclusions_and_unknown_tools(serve):
    result, started = serve("", "--read-only", "--exclude-tools", "Clipboar")
    assert result.exit_code == 1
    assert "Unknown tools: Clipboar" in result.output
    assert not started
    result, started = serve('[tools]\nexclude = ["Clipboard", "Click"]', "--read-only")
    assert result.exit_code == 0, (result.output, result.exception)
    (server,) = started
    assert "Clipboard" not in {tool.name for tool in asyncio.run(server.list_tools())}


def test_read_only_toml_and_tool_selection_intersect(serve):
    result, started = serve(
        '[security]\noauth_client_id = "fixture"\noauth_client_secret = "test-only"\n'
        "[tools]\nread_only = true\n[tools.allowed_modes]\n"
        'Process = ["kill"]\nRegistry = ["get", "set"]',
        "--tools",
        "Process,PowerShell,Registry,Click",
        "--transport",
        "streamable-http",
        "--language",
        "zh-CN",
    )
    assert result.exit_code == 0, (result.output, result.exception)
    (server,) = started
    tools = {tool.name: tool for tool in asyncio.run(server.list_tools())}
    assert set(tools) == {"Registry", "ControlStatus"}
    assert tools["Registry"].parameters["properties"]["mode"]["enum"] == ["get"]
    assert "Read-only" in server.instructions


def test_read_only_config_round_trip(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text('[tools]\nread_only = true\nexclude = ["Clipboard"]\n', encoding="utf-8")
    write_config(load_config(path), path)
    tools = load_config(path).tools
    assert tools.read_only is True
    assert tools.exclude == ["Clipboard"]


def test_invalid_read_only_setting_stops_startup(serve):
    result, started = serve('[tools]\nread_only = "false"')
    assert result.exit_code == 1
    assert "tools.read_only" in result.output
    assert not started


def test_read_only_denial_precedes_control_and_is_audited(serve, monkeypatch, tmp_path):
    async def unexpected(*args, **kwargs):
        pytest.fail("Refusing a capture save must not request control")

    monkeypatch.setattr(ControlToolGate, "on_call_tool", unexpected)
    result, started = serve("", "--read-only", "--control-policy", "strict")
    assert result.exit_code == 0, (result.output, result.exception)
    (server,) = started
    with pytest.raises(ToolError, match="save_path"):
        asyncio.run(server.call_tool("Screenshot", {"save_path": "example.png"}))
    entry = json.loads((tmp_path / "audit.jsonl").read_text(encoding="utf-8"))
    assert entry["tool"] == "Screenshot" and entry["result"] == "error"
