"""Tests for the built-in OAuth 2.0 Authorization Code + PKCE endpoints."""

import base64
import hashlib
import urllib.parse

from click.testing import CliRunner
from mcp.shared.auth_utils import check_resource_allowed
import pytest
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.testclient import TestClient

import windows_mcp.__main__ as cli
from windows_mcp.infrastructure.auth import AuthKeyMiddleware, OAuthOnlyMiddleware
from windows_mcp.infrastructure.oauth import (
    OAuthStore,
    build_oauth_routes,
    build_protected_resource_metadata_url,
    oauth_public_url_host,
    parse_oauth_redirect_uris,
    validate_oauth_public_url,
    validate_oauth_redirect_uri,
    validate_oauth_token,
)

CLIENT_ID = "mcp-client"
CLIENT_SECRET = "super-secret-value"
REDIRECT_URI = "http://127.0.0.1:9999/callback"


def _pkce_pair(verifier: str = "a" * 43) -> tuple[str, str]:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


@pytest.fixture
def oauth_client() -> tuple[TestClient, OAuthStore]:
    store = OAuthStore()
    routes = build_oauth_routes(
        store=store,
        issuer="http://127.0.0.1:8000",
        configured_client_id=CLIENT_ID,
        configured_client_secret=CLIENT_SECRET,
    )
    app = Starlette(
        routes=[Route(path, handler, methods=methods) for path, (handler, methods) in routes.items()]
    )
    return TestClient(app, raise_server_exceptions=False), store


def _mint_code(client: TestClient, challenge: str) -> str:
    resp = client.get(
        "/oauth/authorize",
        params={
            "client_id": CLIENT_ID,
            "redirect_uri": REDIRECT_URI,
            "response_type": "code",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "state": "opaque-state",
        },
        follow_redirects=False,
    )
    assert resp.status_code == 302
    query = urllib.parse.parse_qs(urllib.parse.urlparse(resp.headers["location"]).query)
    assert query["state"] == ["opaque-state"]
    return query["code"][0]


def test_authorization_code_pkce_exchange_and_one_time_use(oauth_client):
    client, store = oauth_client
    verifier, challenge = _pkce_pair()
    code = _mint_code(client, challenge)

    resp = client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": verifier,
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "redirect_uri": REDIRECT_URI,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "Bearer"
    assert validate_oauth_token(store, body["access_token"])

    # Code cannot be replayed after successful exchange.
    replay = client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": verifier,
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "redirect_uri": REDIRECT_URI,
        },
    )
    assert replay.status_code == 400
    assert replay.json()["error"] == "invalid_grant"


def test_wrong_client_secret_rejects_without_consuming_code(oauth_client):
    client, store = oauth_client
    verifier, challenge = _pkce_pair()
    code = _mint_code(client, challenge)

    bad = client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": verifier,
            "client_id": CLIENT_ID,
            "client_secret": "wrong-secret",
            "redirect_uri": REDIRECT_URI,
        },
    )
    assert bad.status_code == 401
    assert bad.json()["error"] == "invalid_client"
    assert code in store.codes

    # Legitimate client can still redeem the untouched authorization code.
    good = client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": verifier,
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "redirect_uri": REDIRECT_URI,
        },
    )
    assert good.status_code == 200


def test_missing_client_secret_returns_401_without_probing_codes(oauth_client):
    client, _ = oauth_client
    resp = client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": "nonexistent-code",
            "code_verifier": "a" * 43,
            "client_id": CLIENT_ID,
            "redirect_uri": REDIRECT_URI,
        },
    )
    assert resp.status_code == 401
    assert resp.json()["error"] == "invalid_client"


@pytest.mark.parametrize(
    "raw_body",
    [b"{malformed", b"[]", b"null", b'"string"', b"123"],
)
def test_token_endpoint_rejects_invalid_or_non_object_json_with_400(oauth_client, raw_body):
    client, _ = oauth_client
    resp = client.post(
        "/oauth/token",
        content=raw_body,
        headers={"content-type": "application/json"},
    )
    assert resp.status_code == 400
    assert resp.json()["error"] == "invalid_request"


@pytest.mark.parametrize(
    "field,bad_value",
    [
        ("grant_type", ["authorization_code"]),
        ("code", ["unhashable"]),
        ("code_verifier", 12345),
        ("client_id", {"nested": True}),
        ("client_secret", 999),
        ("redirect_uri", False),
    ],
)
def test_token_endpoint_rejects_non_string_json_fields_with_400(oauth_client, field, bad_value):
    client, _ = oauth_client
    payload = {
        "grant_type": "authorization_code",
        "code": "some-code",
        "code_verifier": "a" * 43,
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "redirect_uri": REDIRECT_URI,
    }
    payload[field] = bad_value
    resp = client.post("/oauth/token", json=payload)
    assert resp.status_code == 400
    assert resp.json()["error"] == "invalid_request"


def test_token_endpoint_rejects_non_ascii_code_verifier_without_500(oauth_client):
    client, _ = oauth_client
    _, challenge = _pkce_pair()
    code = _mint_code(client, challenge)

    resp = client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": "caf\u00e9-non-ascii",
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "redirect_uri": REDIRECT_URI,
        },
    )
    assert resp.status_code == 400
    assert resp.json()["error"] == "invalid_grant"


def test_authorize_rejects_non_ascii_client_id_without_500(oauth_client):
    client, store = oauth_client
    _, challenge = _pkce_pair()

    resp = client.get(
        "/oauth/authorize",
        params={
            "client_id": "caf\u00e9-client",
            "redirect_uri": REDIRECT_URI,
            "response_type": "code",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        },
        follow_redirects=False,
    )
    assert resp.status_code == 400
    assert resp.json()["error"] == "invalid_client"
    assert not store.codes


def test_token_endpoint_rejects_non_ascii_client_secret_without_500(oauth_client):
    client, store = oauth_client
    verifier, challenge = _pkce_pair()
    code = _mint_code(client, challenge)

    resp = client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": verifier,
            "client_id": CLIENT_ID,
            "client_secret": "caf\u00e9-secret",
            "redirect_uri": REDIRECT_URI,
        },
    )
    assert resp.status_code == 401
    assert resp.json()["error"] == "invalid_client"
    assert code in store.codes


def test_token_endpoint_rejects_non_ascii_code_challenge_without_500(oauth_client):
    client, _ = oauth_client
    verifier, _ = _pkce_pair()
    code = _mint_code(client, "caf\u00e9" * 11)

    resp = client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": verifier,
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "redirect_uri": REDIRECT_URI,
        },
    )
    assert resp.status_code == 400
    assert resp.json()["error"] == "invalid_grant"


def test_authorization_server_and_protected_resource_metadata_with_public_url():
    store = OAuthStore()
    routes = build_oauth_routes(
        store=store,
        issuer="https://mcp.example.com/",
        configured_client_id=CLIENT_ID,
        configured_client_secret=CLIENT_SECRET,
        resource_path="/mcp",
    )
    app = Starlette(
        routes=[
            Route(path, handler, methods=methods) for path, (handler, methods) in routes.items()
        ]
    )
    client = TestClient(app, raise_server_exceptions=False)

    as_meta = client.get("/.well-known/oauth-authorization-server")
    assert as_meta.status_code == 200
    assert as_meta.json()["issuer"] == "https://mcp.example.com"
    assert as_meta.json()["authorization_endpoint"] == "https://mcp.example.com/oauth/authorize"
    assert as_meta.json()["token_endpoint"] == "https://mcp.example.com/oauth/token"

    root_prm = client.get("/.well-known/oauth-protected-resource")
    assert root_prm.status_code == 200
    assert root_prm.json() == {
        "resource": "https://mcp.example.com",
        "authorization_servers": ["https://mcp.example.com"],
        "bearer_methods_supported": ["header"],
    }
    assert check_resource_allowed("https://mcp.example.com/mcp", root_prm.json()["resource"])

    mcp_prm = client.get("/.well-known/oauth-protected-resource/mcp")
    assert mcp_prm.status_code == 200
    assert mcp_prm.json() == {
        "resource": "https://mcp.example.com/mcp",
        "authorization_servers": ["https://mcp.example.com"],
        "bearer_methods_supported": ["header"],
    }
    assert check_resource_allowed("https://mcp.example.com/mcp", mcp_prm.json()["resource"])
    assert check_resource_allowed("https://mcp.example.com/mcp/", mcp_prm.json()["resource"])

    mcp_slash_prm = client.get("/.well-known/oauth-protected-resource/mcp/")
    assert mcp_slash_prm.status_code == 200
    assert mcp_slash_prm.json()["resource"] == "https://mcp.example.com/mcp/"
    assert check_resource_allowed("https://mcp.example.com/mcp/", mcp_slash_prm.json()["resource"])


def test_metadata_routes_support_path_prefixed_public_url():
    store = OAuthStore()
    routes = build_oauth_routes(
        store=store,
        issuer="https://example.com/win",
        configured_client_id=CLIENT_ID,
        configured_client_secret=CLIENT_SECRET,
        resource_path="/mcp",
    )
    app = Starlette(
        routes=[
            Route(path, handler, methods=methods) for path, (handler, methods) in routes.items()
        ]
    )
    client = TestClient(app, raise_server_exceptions=False)

    assert (
        build_protected_resource_metadata_url("https://example.com/win", "/mcp")
        == "https://example.com/.well-known/oauth-protected-resource/win/mcp"
    )
    as_prefixed = client.get("/.well-known/oauth-authorization-server/win")
    assert as_prefixed.status_code == 200
    assert as_prefixed.json()["issuer"] == "https://example.com/win"

    prm_prefixed = client.get("/.well-known/oauth-protected-resource/win/mcp")
    assert prm_prefixed.status_code == 200
    assert prm_prefixed.json() == {
        "resource": "https://example.com/win/mcp",
        "authorization_servers": ["https://example.com/win"],
        "bearer_methods_supported": ["header"],
    }


def test_allowed_redirect_uris_enables_exact_https_callback_while_keeping_loopback():
    web_callback = "https://chatgpt.com/connector_platform_oauth_redirect"
    store = OAuthStore()
    routes = build_oauth_routes(
        store=store,
        issuer="https://mcp.example.com",
        configured_client_id=CLIENT_ID,
        configured_client_secret=CLIENT_SECRET,
        allowed_redirect_uris=[web_callback],
    )
    app = Starlette(
        routes=[
            Route(path, handler, methods=methods) for path, (handler, methods) in routes.items()
        ]
    )
    client = TestClient(app, raise_server_exceptions=False)
    verifier, challenge = _pkce_pair()

    # Exact allowlisted HTTPS redirect URI completes full PKCE exchange.
    auth_resp = client.get(
        "/oauth/authorize",
        params={
            "client_id": CLIENT_ID,
            "redirect_uri": web_callback,
            "response_type": "code",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "state": "web-state",
        },
        follow_redirects=False,
    )
    assert auth_resp.status_code == 302
    location = urllib.parse.urlparse(auth_resp.headers["location"])
    assert f"{location.scheme}://{location.netloc}{location.path}" == web_callback
    code = urllib.parse.parse_qs(location.query)["code"][0]

    token_resp = client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": verifier,
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "redirect_uri": web_callback,
        },
    )
    assert token_resp.status_code == 200
    assert validate_oauth_token(store, token_resp.json()["access_token"])

    # Loopback redirect URIs remain accepted for local desktop/CLI clients.
    assert _mint_code(client, challenge)

    # Non-exact matches are rejected (no prefix, trailing-slash, scheme, or host matching).
    for bad_uri in (
        f"{web_callback}/extra",
        f"{web_callback}/",
        f"{web_callback}?extra=1",
        "http://chatgpt.com/connector_platform_oauth_redirect",
        "https://evil.example.com/connector_platform_oauth_redirect",
    ):
        rejected = client.get(
            "/oauth/authorize",
            params={
                "client_id": CLIENT_ID,
                "redirect_uri": bad_uri,
                "response_type": "code",
                "code_challenge": challenge,
                "code_challenge_method": "S256",
            },
            follow_redirects=False,
        )
        assert rejected.status_code == 400
        assert rejected.json()["error"] == "invalid_request"


@pytest.mark.parametrize(
    "bad_uri",
    [
        "https://chatgpt.com/connector_platform_oauth_redirect",
        "http://[::1/callback",
        "http://127.0.0.1:99999/callback",
        "http://user:pass@127.0.0.1:9999/callback",
        "http://127.0.0.1:9999/callback#",
        "http://127.0.0.1:9999/callback\r\nX-Injected: 1",
    ],
)
def test_authorize_rejects_disallowed_or_malformed_redirect_uri_with_400(oauth_client, bad_uri):
    client, _ = oauth_client
    _, challenge = _pkce_pair()

    resp = client.get(
        "/oauth/authorize",
        params={
            "client_id": CLIENT_ID,
            "redirect_uri": bad_uri,
            "response_type": "code",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        },
        follow_redirects=False,
    )
    assert resp.status_code == 400
    assert resp.json()["error"] == "invalid_request"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("https://mcp.example.com", "https://mcp.example.com"),
        ("https://mcp.example.com/", "https://mcp.example.com"),
        ("HTTPS://MCP.EXAMPLE.COM:8443/", "https://mcp.example.com:8443"),
        ("https://example.com/WinMCP/", "https://example.com/WinMCP"),
        ("http://127.0.0.1:8000/", "http://127.0.0.1:8000"),
        ("https://[2001:db8::1]:8443/", "https://[2001:db8::1]:8443"),
    ],
)
def test_validate_oauth_public_url_accepts_and_normalizes(raw, expected):
    assert validate_oauth_public_url(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "   ",
        "mcp.example.com",
        "ftp://mcp.example.com",
        "https:///path",
        "https://*.example.com",
        "https://user:pass@mcp.example.com",
        "https://mcp.example.com?foo=bar",
        "https://mcp.example.com?",
        "https://mcp.example.com#frag",
        "https://mcp.example.com#",
        'https://mcp.example.com/a"b',
        "https://mcp.example.com\r\nX-Test: 1",
        "https://mcp.example.com:99999",
        "https://[::1",
    ],
)
def test_validate_oauth_public_url_rejects_invalid(raw):
    with pytest.raises(ValueError):
        validate_oauth_public_url(raw)


def test_oauth_public_url_host_formats_ipv4_domain_and_ipv6():
    assert oauth_public_url_host("https://mcp.example.com:8443/win") == "mcp.example.com"
    assert oauth_public_url_host("https://[2001:db8::1]:8443") == "[2001:db8::1]"


@pytest.mark.parametrize(
    "raw",
    [
        "https://chatgpt.com/connector_platform_oauth_redirect",
        "https://claude.ai/api/mcp/auth_callback?source=mcp",
        "http://127.0.0.1:8787/callback",
        "http://localhost:3000/cb",
        "http://[::1]:8787/cb",
    ],
)
def test_validate_oauth_redirect_uri_accepts_valid(raw):
    assert validate_oauth_redirect_uri(raw) == raw


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "http://chatgpt.com/connector_platform_oauth_redirect",
        "https://*.chatgpt.com/callback",
        "https://chatgpt.com/callback#frag",
        "https://chatgpt.com/callback#",
        "https://user:pass@chatgpt.com/callback",
        "javascript:alert(1)",
        "ftp://127.0.0.1/callback",
        "https://chatgpt.com:99999/callback",
        "https://chatgpt.com/cb\r\nX-Test: 1",
    ],
)
def test_validate_oauth_redirect_uri_rejects_invalid(raw):
    with pytest.raises(ValueError):
        validate_oauth_redirect_uri(raw)


def test_parse_oauth_redirect_uris_deduplicates_preserving_order():
    uris = parse_oauth_redirect_uris(
        [
            " https://a.example.com/cb ",
            "",
            "https://b.example.com/cb",
            "https://a.example.com/cb",
        ]
    )
    assert uris == ["https://a.example.com/cb", "https://b.example.com/cb"]


def test_auth_middlewares_allow_rfc9728_and_emit_www_authenticate_resource_metadata():
    meta_url = "https://mcp.example.com/.well-known/oauth-protected-resource/mcp"
    store = OAuthStore()
    routes = build_oauth_routes(
        store=store,
        issuer="https://mcp.example.com",
        configured_client_id=CLIENT_ID,
        configured_client_secret=CLIENT_SECRET,
        resource_path="/mcp",
    )

    async def protected_mcp(request):
        return JSONResponse({"ok": True})

    base_routes = [
        Route("/mcp", protected_mcp, methods=["GET", "POST"]),
        *[Route(path, handler, methods=methods) for path, (handler, methods) in routes.items()],
    ]

    # OAuth-only middleware
    oauth_only_app = Starlette(routes=base_routes)
    oauth_only_app.add_middleware(
        OAuthOnlyMiddleware,
        oauth_validator=lambda tok: validate_oauth_token(store, tok),
        resource_metadata_url=meta_url,
        public_paths=tuple(routes.keys()),
    )
    client = TestClient(oauth_only_app, raise_server_exceptions=False)
    assert client.get("/.well-known/oauth-protected-resource").status_code == 200
    assert client.get("/.well-known/oauth-protected-resource/mcp").status_code == 200
    assert client.get("/.well-known/oauth-protected-resource/mcp/").status_code == 200
    unauth = client.post("/mcp")
    assert unauth.status_code == 401
    assert unauth.headers["www-authenticate"] == f'Bearer resource_metadata="{meta_url}"'

    # AuthKey + OAuth middleware
    combined_app = Starlette(routes=base_routes)
    combined_app.add_middleware(
        AuthKeyMiddleware,
        auth_key="static-secret",
        oauth_validator=lambda tok: validate_oauth_token(store, tok),
        resource_metadata_url=meta_url,
        public_paths=tuple(routes.keys()),
    )
    combined_client = TestClient(combined_app, raise_server_exceptions=False)
    assert combined_client.get("/.well-known/oauth-protected-resource/mcp").status_code == 200
    unauth_combined = combined_client.post("/mcp")
    assert unauth_combined.status_code == 401
    assert unauth_combined.headers["www-authenticate"] == f'Bearer resource_metadata="{meta_url}"'

    # Static AuthKey without OAuth keeps plain Bearer header
    key_only_app = Starlette(routes=[Route("/mcp", protected_mcp, methods=["POST"])])
    key_only_app.add_middleware(AuthKeyMiddleware, auth_key="static-secret")
    key_only_unauth = TestClient(key_only_app).post("/mcp")
    assert key_only_unauth.status_code == 401
    assert key_only_unauth.headers["www-authenticate"] == "Bearer"


def test_auth_middlewares_resource_metadata_challenge_trailing_slash_handling():
    store = OAuthStore()
    routes = build_oauth_routes(
        store=store,
        issuer="https://mcp.example.com",
        configured_client_id=CLIENT_ID,
        configured_client_secret=CLIENT_SECRET,
        resource_path="/mcp",
    )

    async def ok(request):
        return JSONResponse({"ok": True})

    def make_client(meta_url: str, *, combined: bool = False) -> TestClient:
        app = Starlette(
            routes=[
                Route("/", ok, methods=["GET"]),
                Route("/mcp", ok, methods=["GET", "POST"]),
                Route("/mcp/", ok, methods=["GET", "POST"]),
                Route("/other/", ok, methods=["GET"]),
                *[
                    Route(path, handler, methods=methods)
                    for path, (handler, methods) in routes.items()
                ],
            ]
        )
        if combined:
            app.add_middleware(
                AuthKeyMiddleware,
                auth_key="static-secret",
                oauth_validator=lambda tok: validate_oauth_token(store, tok),
                resource_metadata_url=meta_url,
                public_paths=tuple(routes.keys()),
            )
        else:
            app.add_middleware(
                OAuthOnlyMiddleware,
                oauth_validator=lambda tok: validate_oauth_token(store, tok),
                resource_metadata_url=meta_url,
                public_paths=tuple(routes.keys()),
            )
        return TestClient(app, raise_server_exceptions=False)

    mcp_meta = "https://mcp.example.com/.well-known/oauth-protected-resource/mcp"
    for combined in (False, True):
        client = make_client(mcp_meta, combined=combined)

        # Matching trailing-slash transport path appends "/" per RFC 9728 §3.3.
        slash_resp = client.post("/mcp/")
        assert slash_resp.status_code == 401
        assert slash_resp.headers["www-authenticate"] == f'Bearer resource_metadata="{mcp_meta}/"'

        # Root path must not match path[:-1] == "" and append a spurious "/".
        root_resp = client.get("/")
        assert root_resp.status_code == 401
        assert root_resp.headers["www-authenticate"] == f'Bearer resource_metadata="{mcp_meta}"'

        # Unrelated trailing-slash path leaves resource_metadata unchanged.
        other_resp = client.get("/other/")
        assert other_resp.status_code == 401
        assert other_resp.headers["www-authenticate"] == f'Bearer resource_metadata="{mcp_meta}"'

    # Root metadata URL on GET / must remain resolvable (no stray trailing "/").
    root_meta = "https://mcp.example.com/.well-known/oauth-protected-resource"
    root_meta_client = make_client(root_meta)
    root_401 = root_meta_client.get("/")
    assert root_401.status_code == 401
    assert root_401.headers["www-authenticate"] == f'Bearer resource_metadata="{root_meta}"'
    advertised_path = urllib.parse.urlsplit(root_meta).path
    assert root_meta_client.get(advertised_path).status_code == 200

    # Pre-slashed metadata URL must never gain a double trailing slash.
    slashed_meta = f"{mcp_meta}/"
    slashed_client = make_client(slashed_meta)
    for req_path in ("/", "//", "/mcp/", "/mcp//"):
        resp = slashed_client.get(req_path)
        assert resp.status_code == 401
        assert resp.headers["www-authenticate"] == f'Bearer resource_metadata="{slashed_meta}"'

    # Reverse-proxy issuer prefix keeps trailing-slash alignment for /mcp/.
    prefixed_meta = build_protected_resource_metadata_url("https://example.com/win", "/mcp")
    prefixed_client = make_client(prefixed_meta)
    assert (
        prefixed_client.post("/mcp/").headers["www-authenticate"]
        == f'Bearer resource_metadata="{prefixed_meta}/"'
    )
    assert (
        prefixed_client.get("/").headers["www-authenticate"]
        == f'Bearer resource_metadata="{prefixed_meta}"'
    )


def test_reverse_proxy_host_allowed_with_trusted_host_middleware():
    store = OAuthStore()
    routes = build_oauth_routes(
        store=store,
        issuer="https://mcp.example.com",
        configured_client_id=CLIENT_ID,
        configured_client_secret=CLIENT_SECRET,
        resource_path="/mcp",
    )
    meta_url = build_protected_resource_metadata_url("https://mcp.example.com", "/mcp")
    middleware = cli._http_middleware(
        oauth_validator=lambda tok: validate_oauth_token(store, tok),
        allowed_hosts=["localhost", "127.0.0.1", "[::1]", "mcp.example.com"],
        oauth_resource_metadata_url=meta_url,
        oauth_public_paths=tuple(routes.keys()),
    )
    app = Starlette(
        routes=[
            Route(path, handler, methods=methods) for path, (handler, methods) in routes.items()
        ],
        middleware=middleware,
    )
    client = TestClient(app, raise_server_exceptions=False)

    ok = client.get(
        "/.well-known/oauth-protected-resource/mcp",
        headers={"Host": "mcp.example.com"},
    )
    assert ok.status_code == 200
    assert ok.json()["resource"] == "https://mcp.example.com/mcp"

    evil = client.get(
        "/.well-known/oauth-protected-resource/mcp",
        headers={"Host": "attacker.invalid"},
    )
    assert evil.status_code == 400


def test_serve_wires_oauth_public_url_redirect_uris_and_allowed_hosts(monkeypatch):
    monkeypatch.setattr(
        cli.asyncio, "WindowsSelectorEventLoopPolicy", lambda: object(), raising=False
    )
    monkeypatch.setattr(cli.asyncio, "set_event_loop_policy", lambda _policy: None)
    monkeypatch.setattr(cli, "install_selfpipe_guard", lambda: None)
    monkeypatch.setattr(cli, "discover_config_path", lambda _path: None)
    monkeypatch.setattr(
        cli,
        "_build_mcp",
        lambda: type("M", (), {"custom_route": lambda *a, **k: lambda fn: fn})(),
    )

    run_kwargs = {}
    oauth_kwargs = {}

    monkeypatch.setattr(cli, "_run_server", lambda **kw: run_kwargs.update(kw))

    def fake_build_oauth_routes(**kw):
        oauth_kwargs.update(kw)
        return {"/.well-known/oauth-protected-resource/mcp": (lambda req: None, ["GET"])}

    monkeypatch.setattr(cli, "build_oauth_routes", fake_build_oauth_routes)

    result = CliRunner().invoke(
        cli.main,
        [
            "serve",
            "--transport",
            "streamable-http",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
            "--oauth-client-id",
            CLIENT_ID,
            "--oauth-client-secret",
            CLIENT_SECRET,
            "--oauth-public-url",
            "https://mcp.example.com/",
            "--oauth-allowed-redirect-uris",
            "https://chatgpt.com/connector_platform_oauth_redirect,https://claude.ai/api/mcp/auth_callback",
        ],
    )
    assert result.exit_code == 0, result.output
    assert oauth_kwargs["issuer"] == "https://mcp.example.com"
    assert oauth_kwargs["resource_path"] == "/mcp"
    assert oauth_kwargs["allowed_redirect_uris"] == [
        "https://chatgpt.com/connector_platform_oauth_redirect",
        "https://claude.ai/api/mcp/auth_callback",
    ]
    assert (
        run_kwargs["oauth_resource_metadata_url"]
        == "https://mcp.example.com/.well-known/oauth-protected-resource/mcp"
    )
    assert "mcp.example.com" in run_kwargs["allowed_hosts"]


def test_serve_oauth_fallback_issuer_uses_client_host_for_wildcard_bind(monkeypatch):
    monkeypatch.setattr(
        cli.asyncio, "WindowsSelectorEventLoopPolicy", lambda: object(), raising=False
    )
    monkeypatch.setattr(cli.asyncio, "set_event_loop_policy", lambda _policy: None)
    monkeypatch.setattr(cli, "install_selfpipe_guard", lambda: None)
    monkeypatch.setattr(cli, "discover_config_path", lambda _path: None)
    monkeypatch.setattr(
        cli,
        "_build_mcp",
        lambda: type("M", (), {"custom_route": lambda *a, **k: lambda fn: fn})(),
    )
    monkeypatch.setattr(cli, "_run_server", lambda **kw: None)

    oauth_kwargs = {}

    def fake_build_oauth_routes(**kw):
        oauth_kwargs.update(kw)
        return {}

    monkeypatch.setattr(cli, "build_oauth_routes", fake_build_oauth_routes)

    result = CliRunner().invoke(
        cli.main,
        [
            "serve",
            "--transport",
            "streamable-http",
            "--host",
            "0.0.0.0",
            "--port",
            "8000",
            "--oauth-client-id",
            CLIENT_ID,
            "--oauth-client-secret",
            CLIENT_SECRET,
        ],
    )
    assert result.exit_code == 0, result.output
    assert oauth_kwargs["issuer"] == "http://127.0.0.1:8000"


def test_serve_oauth_options_precedence_and_validation(monkeypatch, tmp_path):
    monkeypatch.setattr(
        cli.asyncio, "WindowsSelectorEventLoopPolicy", lambda: object(), raising=False
    )
    monkeypatch.setattr(cli.asyncio, "set_event_loop_policy", lambda _policy: None)
    monkeypatch.setattr(cli, "install_selfpipe_guard", lambda: None)
    monkeypatch.setattr(
        cli,
        "_build_mcp",
        lambda: type("M", (), {"custom_route": lambda *a, **k: lambda fn: fn})(),
    )
    monkeypatch.setattr(cli, "_run_server", lambda **kw: None)

    cfg_path = tmp_path / "config.toml"
    cfg_path.write_text(
        '[server]\ntransport = "sse"\nhost = "127.0.0.1"\n'
        '[security]\noauth_client_id = "cid"\noauth_client_secret = "csec"\n'
        'oauth_public_url = "https://toml.example.com"\n'
        'oauth_allowed_redirect_uris = ["https://toml.example.com/cb"]\n',
        encoding="utf-8",
    )

    oauth_kwargs = {}

    def fake_build_oauth_routes(**kw):
        oauth_kwargs.clear()
        oauth_kwargs.update(kw)
        return {}

    monkeypatch.setattr(cli, "build_oauth_routes", fake_build_oauth_routes)

    # TOML values used when CLI and env are unset
    res_toml = CliRunner().invoke(
        cli.main,
        ["serve", "--config", str(cfg_path)],
        env={
            "WINDOWS_MCP_OAUTH_PUBLIC_URL": None,
            "WINDOWS_MCP_OAUTH_ALLOWED_REDIRECT_URIS": None,
        },
    )
    assert res_toml.exit_code == 0, res_toml.output
    assert oauth_kwargs["issuer"] == "https://toml.example.com"
    assert oauth_kwargs["resource_path"] == "/sse"
    assert oauth_kwargs["allowed_redirect_uris"] == ["https://toml.example.com/cb"]

    # Env overrides TOML
    res_env = CliRunner().invoke(
        cli.main,
        ["serve", "--config", str(cfg_path)],
        env={
            "WINDOWS_MCP_OAUTH_PUBLIC_URL": "https://env.example.com/",
            "WINDOWS_MCP_OAUTH_ALLOWED_REDIRECT_URIS": "https://env.example.com/cb",
        },
    )
    assert res_env.exit_code == 0, res_env.output
    assert oauth_kwargs["issuer"] == "https://env.example.com"
    assert oauth_kwargs["allowed_redirect_uris"] == ["https://env.example.com/cb"]

    # CLI overrides env
    res_cli = CliRunner().invoke(
        cli.main,
        [
            "serve",
            "--config",
            str(cfg_path),
            "--oauth-public-url",
            "https://cli.example.com",
            "--oauth-allowed-redirect-uris",
            "https://cli.example.com/cb",
        ],
        env={
            "WINDOWS_MCP_OAUTH_PUBLIC_URL": "https://env.example.com",
            "WINDOWS_MCP_OAUTH_ALLOWED_REDIRECT_URIS": "https://env.example.com/cb",
        },
    )
    assert res_cli.exit_code == 0, res_cli.output
    assert oauth_kwargs["issuer"] == "https://cli.example.com"
    assert oauth_kwargs["allowed_redirect_uris"] == ["https://cli.example.com/cb"]

    # Invalid public URL / redirect URI fail fast before starting server
    bad_public = CliRunner().invoke(
        cli.main,
        ["serve", "--config", str(cfg_path), "--oauth-public-url", "ftp://bad.example.com"],
    )
    assert bad_public.exit_code != 0
    assert "Invalid --oauth-public-url" in bad_public.output

    bad_redirect = CliRunner().invoke(
        cli.main,
        [
            "serve",
            "--config",
            str(cfg_path),
            "--oauth-allowed-redirect-uris",
            "http://insecure.example.com/cb",
        ],
    )
    assert bad_redirect.exit_code != 0
    assert "Invalid --oauth-allowed-redirect-uris" in bad_redirect.output



@pytest.mark.parametrize("source", ["cli", "env", "toml"])
@pytest.mark.parametrize("options", ["url", "redirect", "both"])
@pytest.mark.parametrize("credential", [None, "client_id", "client_secret"])
def test_remote_options_require_credentials(monkeypatch, tmp_path, source, options, credential):
    settings = {}
    if options != "redirect":
        settings["oauth_public_url"] = "https://mcp.example.com"
    if options != "url":
        settings["oauth_allowed_redirect_uris"] = "https://client.example.com/cb"
    if credential:
        settings[f"oauth_{credential}"] = "demo"

    cfg = tmp_path / "config.toml"
    args = ["serve", "--config", str(cfg), "--transport", "streamable-http", "--host", "127.0.0.1"]
    env = {
        f"WINDOWS_MCP_OAUTH_{key}": None
        for key in ("CLIENT_ID", "CLIENT_SECRET", "PUBLIC_URL", "ALLOWED_REDIRECT_URIS")
    }
    lines = ["[security]"]
    for key, value in settings.items():
        if source == "cli":
            args.extend(["--" + key.replace("_", "-"), value])
        elif source == "env":
            env["WINDOWS_MCP_" + key.upper()] = value
        elif key == "oauth_allowed_redirect_uris":
            lines.append(f'{key} = ["{value}"]')
        else:
            lines.append(f'{key} = "{value}"')
    cfg.write_text("\n".join(lines), encoding="utf-8")
    monkeypatch.setattr(cli, "_run_server", lambda **kw: pytest.fail("started server"))
    result = CliRunner().invoke(cli.main, args, env=env)
    assert result.exit_code == 1
    assert "requires both --oauth-client-id and --oauth-client-secret" in result.output


def test_local_oauth_keeps_legacy_discovery(monkeypatch):
    monkeypatch.setattr(cli, "discover_config_path", lambda path: None)
    started = {}
    monkeypatch.setattr(cli, "_run_server", lambda **kw: started.update(kw))
    args = [
        "serve",
        "--transport",
        "streamable-http",
        "--oauth-client-id",
        CLIENT_ID,
        "--oauth-client-secret",
        CLIENT_SECRET,
    ]
    result = CliRunner().invoke(
        cli.main,
        args,
        env={
            "WINDOWS_MCP_OAUTH_PUBLIC_URL": None,
            "WINDOWS_MCP_OAUTH_ALLOWED_REDIRECT_URIS": None,
        },
    )
    assert result.exit_code == 0, result.output
    assert started["oauth_resource_metadata_url"] is None
    paths = started["oauth_public_paths"]
    assert "/.well-known/oauth-authorization-server" in paths
    assert not any("oauth-protected-resource" in path for path in paths)


def test_authorizing_again_discards_only_expired_codes(oauth_client):
    client, store = oauth_client
    _, challenge = _pkce_pair()
    expired = _mint_code(client, challenge)
    active = _mint_code(client, challenge)
    store.codes[expired].expires_at = 0
    latest = _mint_code(client, challenge)
    assert set(store.codes) == {active, latest}


@pytest.mark.parametrize("setting", ['oauth_public_url = ""', 'oauth_allowed_redirect_uris = [" "]'])
def test_empty_remote_config_is_rejected(tmp_path, setting):
    cfg = tmp_path / "config.toml"
    cfg.write_text(f"[security]\n{setting}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="security.oauth_"):
        cli.load_config(cfg)
