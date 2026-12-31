import subprocess
import sys

import pytest
from click.testing import CliRunner

import windows_mcp.__main__ as cli


AUTH_ENV_VARS = [
    "WINDOWS_MCP_AUTH_KEY",
    "WINDOWS_MCP_OAUTH_CLIENT_ID",
    "WINDOWS_MCP_OAUTH_CLIENT_SECRET",
    "WINDOWS_MCP_OAUTH_PUBLIC_URL",
    "WINDOWS_MCP_OAUTH_ALLOWED_REDIRECT_URIS",
]


def setup_install(monkeypatch, tmp_path, cfg):
    for name in AUTH_ENV_VARS:
        monkeypatch.delenv(name, raising=False)

    monkeypatch.setattr(cli, "discover_config_path", lambda _: None)
    monkeypatch.setattr(cli, "load_config", lambda _: cfg)
    monkeypatch.setattr(cli, "CONFIG_DIR", tmp_path / "config")
    monkeypatch.setattr(cli, "_START_SCRIPT_PATH", tmp_path / "config" / "start-server.cmd")

    calls = []

    def fake_schtasks(*args):
        calls.append(args)
        return subprocess.CompletedProcess(["schtasks", *args], 0, "", "")

    monkeypatch.setattr(cli, "_schtasks", fake_schtasks)
    monkeypatch.setattr(cli, "_find_background_server", lambda: None)
    monkeypatch.setattr(cli, "_stop_processes", lambda _: [])
    monkeypatch.setattr(cli, "_resolve_program", lambda: [sys.executable])
    monkeypatch.setattr(
        cli,
        "_register_task_powershell",
        lambda *args: subprocess.CompletedProcess([], 0, "", ""),
    )

    return calls


def test_remote_install_without_auth_does_not_stop_existing_server(monkeypatch, tmp_path):
    cfg = cli.WindowsMCPConfig()
    calls = setup_install(monkeypatch, tmp_path, cfg)

    def unexpected_server_lookup():
        pytest.fail("Existing server must not be inspected or stopped")

    monkeypatch.setattr(cli, "_find_background_server", unexpected_server_lookup)

    result = CliRunner().invoke(
        cli.main,
        ["install", "--host", "0.0.0.0", "--force"],
    )

    assert result.exit_code != 0
    assert "without authentication" in result.output
    assert calls == [("/Query", "/TN", cli._TASK_NAME)]


@pytest.mark.parametrize(
    "auth_type",
    [
        "config_auth_key",
        "environment_auth_key",
        "config_oauth",
        "environment_oauth",
        "allow_insecure_remote",
        "loopback",
    ],
)
def test_install_accepts_valid_authentication(monkeypatch, tmp_path, auth_type):
    cfg = cli.WindowsMCPConfig()
    calls = setup_install(monkeypatch, tmp_path, cfg)
    host = "0.0.0.0"

    if auth_type == "config_auth_key":
        cfg.server.auth_key = "test-secret"
    elif auth_type == "environment_auth_key":
        monkeypatch.setenv("WINDOWS_MCP_AUTH_KEY", "test-secret")
    elif auth_type == "config_oauth":
        cfg.security.oauth_client_id = "client-id"
        cfg.security.oauth_client_secret = "client-secret"
    elif auth_type == "environment_oauth":
        monkeypatch.setenv("WINDOWS_MCP_OAUTH_CLIENT_ID", "client-id")
        monkeypatch.setenv("WINDOWS_MCP_OAUTH_CLIENT_SECRET", "client-secret")
    elif auth_type == "allow_insecure_remote":
        cfg.server.allow_insecure_remote = True
    elif auth_type == "loopback":
        host = "127.0.0.1"

    result = CliRunner().invoke(
        cli.main,
        ["install", "--host", host, "--force"],
    )

    assert result.exit_code == 0, result.output
    assert any(call[:2] == ("/End", "/TN") for call in calls)
    assert any(call[:2] == ("/Run", "/TN") for call in calls)


def test_install_rejects_incomplete_oauth_without_stopping_server(monkeypatch, tmp_path):
    cfg = cli.WindowsMCPConfig()
    cfg.security.oauth_client_id = "client-id"

    calls = setup_install(monkeypatch, tmp_path, cfg)

    def unexpected_server_lookup():
        pytest.fail("Existing server must not be inspected or stopped")

    monkeypatch.setattr(cli, "_find_background_server", unexpected_server_lookup)

    result = CliRunner().invoke(
        cli.main,
        ["install", "--host", "0.0.0.0", "--force"],
    )

    assert result.exit_code != 0
    assert "OAuth requires both" in result.output
    assert calls == [("/Query", "/TN", cli._TASK_NAME)]


@pytest.mark.parametrize("error", [FileNotFoundError("missing config"), ValueError("invalid TOML")])
def test_install_rejects_invalid_config_before_stopping_server(monkeypatch, tmp_path, error):
    cfg = cli.WindowsMCPConfig()
    setup_install(monkeypatch, tmp_path, cfg)

    monkeypatch.setattr(
        cli,
        "load_config",
        lambda _: (_ for _ in ()).throw(error),
    )

    def unexpected_server_lookup():
        pytest.fail("Existing server must not be inspected or stopped")

    monkeypatch.setattr(cli, "_find_background_server", unexpected_server_lookup)

    result = CliRunner().invoke(
        cli.main,
        ["install", "--host", "127.0.0.1", "--force"],
    )

    assert result.exit_code != 0
    assert str(error) in result.output
