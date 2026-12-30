"""Opt-in application targeting, without a live desktop or listener."""

import asyncio
from typing import Literal
from unittest.mock import MagicMock

import pytest
from click.testing import CliRunner
from fastmcp import Client, FastMCP

from windows_mcp import __main__ as cli
from windows_mcp.desktop import control, service
from windows_mcp.infrastructure.application_scope import ApplicationScope
from windows_mcp.infrastructure.config import load_config, write_config
from windows_mcp.tools.application_scope import ApplicationWindowGate


def test_scope_round_trip_and_matching(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text(
        '[applications]\nallow = ["Game Editor.exe", "Test.exe"]\nexclude = ["TEST.exe"]',
        encoding="utf-8",
    )
    cfg = load_config(path)
    write_config(cfg, path)
    scope = load_config(path).applications
    assert scope == cfg.applications
    assert scope.permits("GAME editor.exe")
    assert not scope.permits("Editor.exe")
    assert not scope.permits("test.exe")
    assert not scope.permits("")
    assert load_config(None).applications is None


def test_exclusions_only_still_require_an_identified_process():
    scope = ApplicationScope(exclude=("chat.exe",))
    assert scope.permits("Editor.exe")
    assert not scope.permits("Chat.exe")
    assert not scope.permits("")


@pytest.mark.parametrize(
    "rule",
    [
        "",
        'allow = "App.exe"',
        'allow = []\nexclude = ["Chat.exe"]',
        "exclude = [true]",
        'allow = ["*.exe"]',
        'allow = ["C:/App.exe"]',
        'allow = ["App"]',
        'allow = ["App.exe"]\nexlude = ["Test.exe"]',
    ],
)
def test_invalid_scope_is_rejected(tmp_path, rule):
    path = tmp_path / "config.toml"
    path.write_text("[applications]\n" + rule, encoding="utf-8")
    with pytest.raises(ValueError, match="applications"):
        load_config(path)


@pytest.mark.parametrize(
    "args,expected",
    [
        ([], {"App", "ControlStatus", "Screenshot", "Snapshot"}),
        (["--tools", "App,PowerShell,Click"], {"ControlStatus", "App"}),
        (["--exclude-tools", "App"], {"ControlStatus", "Screenshot", "Snapshot"}),
        (
            [
                "--transport",
                "streamable-http",
                "--oauth-client-id",
                "fixture",
                "--oauth-client-secret",
                "test-only",
                "--no-control",
                "--language",
                "zh-CN",
            ],
            {"App", "ControlStatus", "Screenshot", "Snapshot"},
        ),
    ],
)
def test_scoped_serve_registry(monkeypatch, tmp_path, args, expected, preserve_snapshot_tools):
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
    path = tmp_path / "config.toml"
    path.write_text('[applications]\nallow = ["Editor.exe"]', encoding="utf-8")
    result = CliRunner().invoke(cli.main, ["serve", "--config", str(path), *args])
    assert result.exit_code == 0, (result.output, result.exception)
    (server,) = started
    tools = {tool.name: tool for tool in asyncio.run(server.list_tools())}
    assert set(tools) == expected
    assert "existing windows" in server.instructions
    assert any(isinstance(mw, ApplicationWindowGate) for mw in server.middleware)
    if "App" in tools:
        schema = tools["App"].parameters
        assert {"name", "mode"} <= set(schema["required"])
        assert set(schema["properties"]["mode"]["enum"]) == {
            "switch",
            "resize",
            "minimize",
            "maximize",
            "restore",
        }
    for name in {"Screenshot", "Snapshot"} & expected:
        schema = tools[name].parameters
        assert "window" in schema["required"]
        assert not {"save_path", "display", "region", "ocr"} & schema["properties"].keys()


async def test_scoped_lifespan_configures_the_desktop(monkeypatch, preserve_snapshot_tools):
    monkeypatch.setenv("ANONYMIZED_TELEMETRY", "false")
    for name in ("_mcp", "_control_notifier", "desktop", "analytics", "watchdog", "screen_size"):
        monkeypatch.setattr(cli, name, None)
    monkeypatch.setattr(cli, "_control_config", cli.ControlConfig(enabled=False))
    monkeypatch.setattr(cli, "_start_watchdog", lambda desktop: None)
    monkeypatch.setattr(control, "get_controller", MagicMock)
    monkeypatch.setattr(service, "Desktop", MagicMock)
    scope = ApplicationScope(allow=("Editor.exe",))
    server = cli._build_mcp(application_scope=scope)
    assert cli._build_mcp() is server
    async with server._lifespan(server):
        assert cli.desktop.application_scope is scope


async def test_gate_checks_calls_independently_of_tool_discovery():
    mcp = FastMCP("inert")
    calls = []

    @mcp.tool(name="App")
    def app(mode: Literal["switch", "launch", "launch_executable"] = "launch", name: str = ""):
        calls.append(mode)

    @mcp.tool(name="Snapshot")
    def snapshot(window: str = "", save_path: str | None = None):
        calls.append(window)

    @mcp.tool(name="Other")
    def other():
        calls.append("other")

    @mcp.tool(name="ControlStatus")
    def status(release: bool = False):
        calls.append(release)

    mcp.add_middleware(ApplicationWindowGate())
    async with Client(mcp) as client:
        for tool, args in [
            ("App", {"name": "Editor"}),
            ("App", {"mode": "launch_executable"}),
            ("App", {"mode": "switch"}),
            ("Snapshot", {}),
            ("Snapshot", {"window": "Editor", "save_path": "out.png"}),
            ("Other", {}),
        ]:
            assert (await client.call_tool(tool, args, raise_on_error=False)).is_error
        assert calls == []
        await client.call_tool("App", {"name": "Editor", "mode": "switch"})
        await client.call_tool("Snapshot", {"window": "Editor"})
        await client.call_tool("ControlStatus", {"release": True})
    assert calls == ["switch", "Editor", True]
