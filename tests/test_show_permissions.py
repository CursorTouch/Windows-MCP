"""Preview the effective serve settings without starting a server."""

from unittest.mock import MagicMock

import pytest
from click.testing import CliRunner
from fastmcp.server.providers import LocalProvider

from windows_mcp import __main__ as cli
from windows_mcp.infrastructure import PostHogAnalytics


@pytest.fixture
def preview(monkeypatch, tmp_path):
    def unexpected(*args, **kwargs):
        pytest.fail("Permission preview must not start the server or install hooks")

    for name in (
        "_run_server",
        "_build_mcp",
        "install_selfpipe_guard",
        "build_oauth_routes",
        "enable_debug",
    ):
        monkeypatch.setattr(cli, name, unexpected)
    monkeypatch.setattr(PostHogAnalytics, "__init__", unexpected)
    monkeypatch.setattr(PostHogAnalytics, "API_KEY", "example-key")
    original_control = cli._control_config
    for option in cli.serve.params:
        if option.envvar:
            monkeypatch.delenv(option.envvar, raising=False)
    monkeypatch.delenv("WINDOWS_MCP_AUDIT_LOG", raising=False)
    monkeypatch.delenv("ANONYMIZED_TELEMETRY", raising=False)

    def invoke(*args, config="", env=None, exit_code=0):
        path = tmp_path / "config.toml"
        path.write_text(config, encoding="utf-8")
        result = CliRunner().invoke(
            cli.main, ["serve", "--show-permissions", "--config", str(path), *args], env=env
        )
        assert result.exit_code == exit_code, (result.output, result.exception)
        assert cli._control_config is original_control
        assert path.read_text(encoding="utf-8") == config
        return result.output

    return invoke


def test_default_permissions(preview):
    output = preview()
    assert "Transport: stdio" in output
    assert "Telemetry: on" in output
    assert "Audit log: off" in output
    assert "Control policy: relaxed" in output
    assert "control starts when the countdown ends" in output
    assert "Click: ownership required" in output
    assert "PowerShell: ownership not required" in output
    assert "App [launch, launch_executable]: ownership not required" in output
    assert "App [resize, switch, minimize, maximize, restore]: ownership required" in output
    assert "Disabled tools (0)" in output


def test_preview_uses_effective_tool_filter_and_mode_policy(preview):
    output = preview(
        "--tools",
        "pRocess,Clipboard",
        "--control-policy",
        "balanced",
        config='[tools]\nexclude = ["Process"]\n[control]\npolicy = "strict"\n',
        env={"WINDOWS_MCP_CONTROL_POLICY": "relaxed", "WINDOWS_MCP_EXCLUDE_TOOLS": "Clipboard"},
    )
    active, disabled = output.split("Disabled tools")
    assert "Enabled tools (3)" in active
    assert "ControlStatus: ownership not required" in active
    assert "Process [list]: ownership not required" in active
    assert "Process [kill]: ownership required" in active
    assert "Clipboard [get]: ownership not required" in active
    assert "Clipboard [set]: ownership required" in active
    assert "PowerShell" in disabled


async def test_preview_matches_server_registry(monkeypatch):
    from windows_mcp.desktop import control

    excluded = ["registry", "Process", "ControlStatus"]
    output = await cli._permissions_report(
        control=cli.ControlConfig(),
        transport="stdio",
        loopback=True,
        ip_allowlist=False,
        auth_key=False,
        oauth=False,
        explicit_tools=None,
        exclude_tools=excluded,
    )
    section = output.split("Enabled tools (")[1].split("Disabled tools")[0]
    reported = {line.split()[0].rstrip(":") for line in section.splitlines()[1:] if line.strip()}

    # Build the normal registry without running the lifespan or touching the desktop.
    monkeypatch.setattr(control, "get_controller", MagicMock)
    monkeypatch.setattr(cli, "_mcp", None)
    monkeypatch.setattr(cli, "_control_notifier", None)
    server = cli._build_mcp()
    cli._apply_tool_filter(server, None, excluded)
    assert reported == {tool.name for tool in await server.list_tools()}


def test_toml_exclusions_and_no_consent_prompt(preview):
    output = preview(
        config='[tools]\nexclude = ["PowerShell", "ControlStatus"]\n'
        "[control]\nconsent_countdown_seconds = 0\nidle_timeout_seconds = 2.5\n",
        env={"WINDOWS_MCP_CONTROL_POLICY": "strict"},
    )
    active, disabled = output.split("Disabled tools")
    assert "PowerShell" in disabled
    assert "ControlStatus: ownership not required" in active
    assert "Consent prompt: off" in active
    assert "Idle wait: 2.5 s" in active
    assert "Registry [get, set, delete, list]: ownership required" in active
    assert "FileSystem [read, write, copy, move, delete, recycle, list, search, info]" in active


def test_no_control_bypasses_strict_policy(preview):
    output = preview("--no-control", "--control-policy", "strict")
    assert "Desktop control: off" in output
    assert "Click: ownership not required" in output
    assert "countdown" not in output


def test_stdio_ignores_http_settings_and_empty_telemetry_key(preview, monkeypatch):
    monkeypatch.setattr(PostHogAnalytics, "API_KEY", "")
    output = preview(env={"WINDOWS_MCP_AUTH_KEY": "example", "WINDOWS_MCP_TOOLS": "Click"})
    assert "Authentication: not used by stdio" in output
    assert "HTTP bind" not in output
    assert "Telemetry: off" in output
    assert "Enabled tools (2)" in output


def test_http_exposure_and_allowlist(preview):
    local = preview("--transport", "sse")
    assert "HTTP bind: loopback" in local
    assert "IP allowlist: off" in local
    assert "WARNING" not in local
    remote = preview(
        "--transport",
        "sse",
        "--host",
        "0.0.0.0",
        "--allow-insecure-remote",
        "--ip-allowlist",
        "192.0.2.0/24",
    )
    assert "HTTP bind: non-loopback" in remote
    assert "IP allowlist: on" in remote
    assert "192.0.2.0" not in remote
    assert "WARNING: Non-loopback HTTP access without authentication" in remote


def test_preview_does_not_print_secrets_or_create_audit_log(preview, tmp_path):
    log = tmp_path / "private-audit.jsonl"
    output = preview(
        "--debug",
        "--transport",
        "streamable-http",
        config='[server]\nauth_key = "private-key"\n[security]\n'
        'oauth_client_id = "private-id"\noauth_client_secret = "private-secret"\n',
        env={"ANONYMIZED_TELEMETRY": "False", "WINDOWS_MCP_AUDIT_LOG": str(log)},
    )
    assert "Transport: streamable-http" in output
    assert "Authentication: bearer key on, OAuth on" in output
    assert "Telemetry: off" in output
    assert "Audit log: on" in output
    assert "private-" not in output
    assert not log.exists()


def test_oauth_path_is_validated_before_preview(preview, monkeypatch):
    monkeypatch.setattr(cli.fastmcp_settings, "sse_path", "/health")
    output = preview(
        "--transport",
        "sse",
        config='[security]\noauth_client_id = "example"\noauth_client_secret = "placeholder"\n'
        'oauth_public_url = "https://example.org"\n',
        exit_code=1,
    )
    assert "Invalid OAuth transport path" in output


@pytest.mark.parametrize(
    "args,error",
    [
        (["--tools", "Clik"], "Unknown tools: Clik"),
        (["--transport", "sse", "--oauth-client-id", "example"], "OAuth requires both"),
        (["--transport", "sse", "--host", "0.0.0.0"], "Refusing to bind"),
    ],
)
def test_preview_uses_serve_validation(preview, args, error):
    assert error in preview(*args, exit_code=1)


@pytest.mark.parametrize(
    "args",
    [
        ["--exclude-tools", "PowerShell,Registry"],
        ["--tools", "Click"],
    ],
    ids=["exclude-tools", "tools"],
)
def test_preview_rejects_callable_disabled_tools(preview, monkeypatch, args):
    """Fail if a filter drops tools from ``_components`` without unindexing them (pre-#902)."""

    def remove_from_list_only(provider, name, *, version=None):
        for key, component in list(provider._components.items()):
            if key.startswith("tool:") and component.name == name:
                del provider._components[key]

    monkeypatch.setattr(LocalProvider, "remove_tool", remove_from_list_only)
    output = preview(*args, exit_code=1)
    assert "Disabled tools are still callable:" in output
    assert "PowerShell" in output
    assert "Registry" in output
    assert "Click" not in output
    assert "ControlStatus" not in output
    assert "Disabled tools (" not in output
