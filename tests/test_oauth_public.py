"""End-to-end configuration and discovery tests with an empty FastMCP server."""

import urllib.parse

import fastmcp
import pytest
from click.testing import CliRunner
from starlette.testclient import TestClient

import windows_mcp.__main__ as cli

CREDENTIALS = ["--oauth-client-id", "fixture", "--oauth-client-secret", "test-only"]
PUBLIC = "--oauth-public-url"
REDIRECTS = "--oauth-allowed-redirect-uris"
PREVIOUS = "https://client.example/cb"
OAUTH_KEYS = ("CLIENT_ID", "CLIENT_SECRET", "PUBLIC_URL", "ALLOWED_REDIRECT_URIS")


@pytest.fixture
def serve(monkeypatch, tmp_path):
    for key in OAUTH_KEYS:
        monkeypatch.delenv(f"WINDOWS_MCP_OAUTH_{key}", raising=False)
    cfg = tmp_path / "config.toml"
    server = fastmcp.FastMCP("fixture")
    monkeypatch.setattr(cli, "_build_mcp", lambda: server)
    started = {}

    def capture(**kw):
        if kw["transport"] == "stdio":
            return
        started["app"] = server.http_app(transport=kw["transport"], middleware=kw["middleware"])

    monkeypatch.setattr(server, "run", capture)

    def invoke(*args, settings="", env=None, transport="streamable-http"):
        cfg.write_text("[security]\n" + settings, encoding="utf-8")
        result = CliRunner().invoke(
            cli.main, ["serve", "--config", str(cfg), "--transport", transport, *args], env=env
        )
        return result, started.get("app")

    return invoke


@pytest.mark.parametrize("transport", ["stdio", "sse", "streamable-http"])
@pytest.mark.parametrize("key", [*OAUTH_KEYS, "all"])
def test_empty_env_does_not_enable_oauth(serve, transport, key):
    keys = OAUTH_KEYS if key == "all" else (key,)
    env = {f"WINDOWS_MCP_OAUTH_{name}": "" for name in keys}
    result, _ = serve(env=env, transport=transport)
    assert result.exit_code == 0, result.output


@pytest.mark.parametrize("key", OAUTH_KEYS)
def test_partial_oauth_requires_credentials_only_on_http(serve, key):
    value = "https://client.example" if key.endswith(("URL", "URIS")) else "fixture"
    env = {f"WINDOWS_MCP_OAUTH_{key}": value}
    stdio, _ = serve(env=env, transport="stdio")
    assert stdio.exit_code == 0, stdio.output
    http, app = serve(env=env)
    assert app is None
    assert "requires both" in http.output


@pytest.mark.parametrize("source", ["cli", "env", "toml"])
def test_explicit_empty_redirects_only_allow_loopback(serve, source):
    settings = f'oauth_allowed_redirect_uris = ["{PREVIOUS}"]'
    args = [REDIRECTS, ""] if source == "cli" else []
    env = {"WINDOWS_MCP_OAUTH_ALLOWED_REDIRECT_URIS": ""} if source == "env" else {}
    if source == "toml":
        settings = "oauth_allowed_redirect_uris = []"
    result, app = serve(*CREDENTIALS, *args, settings=settings, env=env)
    assert result.exit_code == 0, result.output
    params = dict(client_id="fixture", response_type="code", code_challenge="a" * 43)
    with TestClient(app, base_url="http://localhost", follow_redirects=False) as client:
        for uri, expected in [(PREVIOUS, 400), ("http://127.0.0.1:9100/cb", 302)]:
            response = client.get("/oauth/authorize", params={**params, "redirect_uri": uri})
            assert response.status_code == expected


@pytest.mark.parametrize("source", ["cli", "env"])
def test_blank_url_never_restores_toml_issuer(serve, source):
    args = [PUBLIC, ""] if source == "cli" else []
    env = {"WINDOWS_MCP_OAUTH_PUBLIC_URL": ""} if source == "env" else {}
    result, app = serve(
        *CREDENTIALS, *args, env=env, settings='oauth_public_url = "https://old.test"'
    )
    assert app is None
    assert "Invalid --oauth-public-url" in result.output


@pytest.mark.parametrize(
    "url",
    [
        "http://mcp.example",
        "http://0.0.0.0:8000",
        "http://[::]",
        "http://127.0.0.1.example",
        "https://\u6d4b\u8bd5.example",
        "https://mcp.example/\u56e2\u961f",
        "https://mcp.example/team%20one",
        "https://mcp.example/../team",
        "https://mcp.example/{tenant}",
    ],
)
def test_unsafe_or_unsupported_urls_fail_before_startup(serve, url):
    result, app = serve(*CREDENTIALS, PUBLIC, url)
    assert app is None
    assert "Invalid --oauth-public-url" in result.output


@pytest.mark.parametrize("url", ["http://localhost:8000", "http://127.0.0.1", "http://[::1]:8000"])
def test_cli_overrides_empty_env_for_local_testing(serve, url):
    result, app = serve(*CREDENTIALS, PUBLIC, url, env={"WINDOWS_MCP_OAUTH_PUBLIC_URL": ""})
    assert result.exit_code == 0, result.output
    with TestClient(app, base_url="http://localhost") as client:
        assert client.get("/.well-known/oauth-authorization-server").json()["issuer"] == url


@pytest.mark.parametrize(
    "transport,setting,path",
    [
        ("streamable-http", "streamable_http_path", "/mcp"),
        ("streamable-http", "streamable_http_path", "/api/protocol"),
        ("sse", "sse_path", "/events"),
    ],
)
@pytest.mark.parametrize("with_key", [False, True])
def test_discovery_matches_request(serve, monkeypatch, transport, setting, path, with_key):
    monkeypatch.setattr(fastmcp.settings, setting, path)
    issuer = "https://mcp.example/team;v=1"
    extra = ["--auth-key", "test-key"] if with_key else []
    result, app = serve(*CREDENTIALS, PUBLIC, issuer, *extra, transport=transport)
    assert result.exit_code == 0, result.output
    with TestClient(app, base_url="https://mcp.example") as client:
        request = client.post if transport == "streamable-http" else client.get
        assert request(path, headers={"Host": "other.example"}).status_code == 400
        for suffix in ("", "/"):
            response = request(path + suffix, headers={"Host": "MCP.Example:443"})
            assert response.status_code == 401
            challenge = response.headers["www-authenticate"]
            url = challenge.split('"')[1]
            assert urllib.parse.urlsplit(url).netloc == "mcp.example"
            metadata = client.get(url)
            assert metadata.status_code == 200
            assert metadata.json()["resource"] == issuer + path + suffix
            assert metadata.json()["authorization_servers"] == [issuer]


@pytest.mark.parametrize(
    "keys", [("CLIENT_ID",), ("CLIENT_SECRET",), ("CLIENT_ID", "CLIENT_SECRET")]
)
def test_empty_env_credentials_preserve_toml_auth(serve, keys):
    result, app = serve(
        "--host",
        "127.0.0.1",
        settings='oauth_client_id = "fixture"\noauth_client_secret = "test-only"',
        env={f"WINDOWS_MCP_OAUTH_{key}": "" for key in keys},
    )
    assert result.exit_code == 0, result.output
    with TestClient(app, base_url="http://127.0.0.1") as client:
        assert client.post("/mcp").status_code == 401
        assert client.get("/.well-known/oauth-authorization-server").status_code == 200


def test_clearing_last_setting_does_not_restore_toml_or_enable_oauth(serve):
    result, _ = serve(
        PUBLIC,
        "",
        settings='oauth_public_url = "https://old.test"\noauth_allowed_redirect_uris = []',
    )
    assert result.exit_code == 0, result.output
