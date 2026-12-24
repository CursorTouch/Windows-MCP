"""FastMCP checks Host and Origin itself on localhost; it must use our own lists."""

import fastmcp
import pytest
import uvicorn
from fastmcp import FastMCP
from starlette.testclient import TestClient

from windows_mcp import __main__ as wm

CLIENT = "https://client.example.com"
LOCAL_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
INITIALIZE = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2025-06-18",
        "capabilities": {},
        "clientInfo": {"name": "test", "version": "1"},
    },
}


@pytest.fixture
def serve(monkeypatch):
    """Return a client for the app that ``_run_server`` hands to uvicorn."""
    apps: list = []

    async def capture(self, *args, **kwargs):
        apps.append(self.config.app)

    monkeypatch.setattr(uvicorn.Server, "serve", capture)
    monkeypatch.setattr(wm, "_build_mcp", lambda: FastMCP("test"))
    # The default on localhost since fastmcp 4.2.9; older versions need it switched on.
    monkeypatch.setattr(fastmcp.settings, "http_host_origin_protection", "auto")

    def start(**kwargs) -> TestClient:
        wm._run_server(transport="streamable-http", host="127.0.0.1", port=8765, **kwargs)
        return TestClient(apps[-1], base_url="http://127.0.0.1:8765")

    return start


def _initialize(client: TestClient, **headers: str):
    headers = {"Accept": "application/json, text/event-stream", **headers}
    return client.post("/mcp", json=INITIALIZE, headers=headers)


def test_configured_cors_origin_reaches_the_server(serve):
    with serve(cors_origins=[CLIENT], allowed_hosts=LOCAL_HOSTS) as client:
        response = _initialize(client, Origin=CLIENT)
        preflight = client.options(
            "/mcp", headers={"Origin": CLIENT, "Access-Control-Request-Method": "POST"}
        )

    for answer in (response, preflight):
        assert answer.status_code == 200
        assert answer.headers["access-control-allow-origin"] == CLIENT


@pytest.mark.parametrize("cors_origins", [None, [CLIENT]])
def test_other_website_is_refused(serve, cors_origins):
    with serve(cors_origins=cors_origins, allowed_hosts=LOCAL_HOSTS) as client:
        assert _initialize(client, Origin="https://evil.example").status_code == 403


def test_public_host_name_is_accepted_when_listed(serve):
    with serve(allowed_hosts=[*LOCAL_HOSTS, "mcp.example.com"]) as client:
        assert _initialize(client, Host="mcp.example.com").status_code == 200


def test_no_host_list_accepts_any_host_name(serve):
    """``--allow-insecure-remote`` passes no list, which turns the Host check off."""
    with serve(allowed_hosts=None) as client:
        assert _initialize(client, Host="mcp.example.com").status_code == 200
