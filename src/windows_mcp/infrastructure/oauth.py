"""Minimal OAuth 2.0 Authorization Server for MCP spec compatibility.

Supports:
- RFC 8414  /.well-known/oauth-authorization-server  metadata
- RFC 9728  /.well-known/oauth-protected-resource    metadata
- RFC 7591  POST /oauth/register  (disabled — pre-provisioned clients only)
- RFC 7636  Authorization Code + PKCE (S256 required)
- GET  /oauth/authorize   authorization endpoint
- POST /oauth/token        token exchange
"""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Sequence
import hashlib
import base64
import ipaddress
import re
import secrets
import time
import urllib.parse
from dataclasses import dataclass, field

from starlette.requests import Request
from starlette.responses import JSONResponse, RedirectResponse

TOKEN_LIFETIME = 3600   # 1 hour
CODE_LIFETIME = 300     # 5 minutes


# ---------------------------------------------------------------------------
# In-memory stores
# ---------------------------------------------------------------------------


@dataclass
class RegisteredClient:
    client_id: str
    client_secret: str | None = None
    redirect_uris: list[str] = field(default_factory=list)


@dataclass
class AuthorizationCode:
    code: str
    client_id: str
    redirect_uri: str
    code_challenge: str
    code_challenge_method: str
    expires_at: float = 0.0


@dataclass
class AccessToken:
    token: str
    client_id: str
    expires_at: float = 0.0


class OAuthStore:
    """In-memory store for OAuth state (single-process)."""

    def __init__(self) -> None:
        self.clients: dict[str, RegisteredClient] = {}
        self.codes: OrderedDict[str, AuthorizationCode] = OrderedDict()
        self.tokens: dict[str, AccessToken] = {}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _equals(a: str, b: str) -> bool:
    """Compare two strings in constant time.

    ``secrets.compare_digest`` raises ``TypeError`` for a ``str`` with non-ASCII
    characters, so compare the UTF-8 bytes instead, as ``AuthKeyMiddleware`` does.
    """
    return secrets.compare_digest(
        a.encode("utf-8", "surrogatepass"), b.encode("utf-8", "surrogatepass")
    )


def _verify_pkce(code_verifier: str, code_challenge: str, method: str) -> bool:
    try:
        encoded = code_verifier.encode("ascii")
    except UnicodeEncodeError:
        return False
    if method == "S256":
        digest = hashlib.sha256(encoded).digest()
        expected = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
        return _equals(expected, code_challenge)
    if method == "plain":
        return _equals(code_verifier, code_challenge)
    return False


def _str_field(body: dict, name: str) -> str | None:
    """Return a string parameter from a parsed token body, or None if non-string."""
    value = body.get(name, "")
    return value if isinstance(value, str) else None


def _has_unsafe_uri_chars(value: str) -> bool:
    return any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value)


def _is_loopback_hostname(hostname: str) -> bool:
    host = hostname.lower()
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _is_loopback_redirect_uri(redirect_uri: str) -> bool:
    if not redirect_uri or _has_unsafe_uri_chars(redirect_uri) or "#" in redirect_uri:
        return False
    try:
        parsed = urllib.parse.urlparse(redirect_uri)
        _ = parsed.port
    except ValueError:
        return False
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
    ):
        return False
    return _is_loopback_hostname(parsed.hostname)


def _validate_path(path: str) -> None:
    # Starlette matches decoded paths and interprets braces as route parameters.
    # Keep the published URI and the literal ASGI route identical.
    if not re.fullmatch(r"(?:/[A-Za-z0-9._~!$&'()*+,;=:@-]+)*/?", path) or any(
        part in {".", ".."} for part in path.split("/")
    ):
        raise ValueError("Expected a literal ASCII path without escapes or dot segments")


def validate_oauth_public_url(url: str) -> str:
    """Validate and normalize a public base URL for OAuth metadata endpoints.

    Require HTTPS except for local loopback clients. Strip trailing slashes
    for the RFC 8414 issuer and keep metadata URLs safe for HTTP headers.
    """
    value = url.strip()
    if not value:
        raise ValueError("OAuth public URL must not be empty")
    if not value.isascii() or _has_unsafe_uri_chars(value) or '"' in value or "\\" in value:
        raise ValueError(f"OAuth public URL contains invalid characters: {url!r}")
    if "?" in value or "#" in value:
        raise ValueError(f"OAuth public URL must not contain a query string or fragment: {url!r}")
    try:
        parsed = urllib.parse.urlsplit(value)
        port = parsed.port
    except ValueError as exc:
        raise ValueError(f"Invalid OAuth public URL {url!r}: {exc}") from None
    if parsed.scheme not in {"http", "https"}:
        raise ValueError(f"OAuth public URL scheme must be http or https, got {parsed.scheme!r}")
    if not parsed.hostname or "*" in parsed.hostname:
        raise ValueError(f"OAuth public URL must have a valid hostname: {url!r}")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("OAuth public URL must not contain embedded credentials")

    if parsed.scheme == "http" and not _is_loopback_hostname(parsed.hostname):
        raise ValueError("OAuth public URL must use HTTPS outside loopback")

    host = f"[{parsed.hostname}]" if ":" in parsed.hostname else parsed.hostname
    netloc = f"{host}:{port}" if port is not None else host
    if netloc != parsed.netloc.lower() or not re.fullmatch(r"[a-z0-9._:\[\]-]+", host):
        raise ValueError("Invalid OAuth public URL host or port")
    _validate_path(parsed.path)
    return urllib.parse.urlunsplit((parsed.scheme, netloc, parsed.path.rstrip("/"), "", ""))


def oauth_public_url_host(url: str) -> str:
    """Return the host portion of an OAuth public URL formatted for Host header checks."""
    parsed = urllib.parse.urlparse(url)
    hostname = parsed.hostname or ""
    return f"[{hostname}]" if ":" in hostname else hostname


def validate_oauth_redirect_uri(uri: str) -> str:
    """Validate an explicitly allowed OAuth redirect URI (RFC 6749 §3.1.2 / OAuth 2.1).

    Non-loopback redirect URIs must use ``https``; loopback URIs may use ``http``
    or ``https``. Fragments, embedded credentials, wildcard hostnames, and
    whitespace/control characters are rejected. Matching at authorization time is
    exact string comparison.
    """
    value = uri.strip()
    if not value:
        raise ValueError("OAuth redirect URI must not be empty")
    if _has_unsafe_uri_chars(value):
        raise ValueError(f"OAuth redirect URI contains invalid characters: {uri!r}")
    if "#" in value:
        raise ValueError(f"OAuth redirect URI must not contain a fragment: {uri!r}")
    try:
        parsed = urllib.parse.urlparse(value)
        _ = parsed.port
    except ValueError as exc:
        raise ValueError(f"Invalid OAuth redirect URI {uri!r}: {exc}") from None
    if not parsed.hostname or "*" in parsed.hostname:
        raise ValueError(f"OAuth redirect URI must have a valid hostname: {uri!r}")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("OAuth redirect URI must not contain embedded credentials")
    if _is_loopback_hostname(parsed.hostname):
        if parsed.scheme not in {"http", "https"}:
            raise ValueError(
                f"Loopback OAuth redirect URI must use http or https, got {parsed.scheme!r}"
            )
    elif parsed.scheme != "https":
        raise ValueError(f"Non-loopback OAuth redirect URI must use https, got {uri!r}")
    return value


def parse_oauth_redirect_uris(raw_entries: Sequence[str]) -> list[str]:
    """Validate a sequence of OAuth redirect URIs, preserving order without duplicates."""
    validated: list[str] = []
    seen: set[str] = set()
    errors: list[str] = []
    for entry in raw_entries:
        value = entry.strip()
        if not value:
            continue
        try:
            uri = validate_oauth_redirect_uri(value)
        except ValueError as exc:
            errors.append(str(exc))
        else:
            if uri not in seen:
                validated.append(uri)
                seen.add(uri)
    if errors:
        raise ValueError("Invalid OAuth redirect URIs: " + "; ".join(errors))
    return validated


def build_protected_resource_metadata_url(issuer: str, resource_path: str | None = None) -> str:
    """Build the RFC 9728 §3.1 protected resource metadata URL for *issuer* and *resource_path*.

    Inserts ``/.well-known/oauth-protected-resource`` between the origin
    (scheme + authority) and the resource's path component.
    """
    normalized = issuer.rstrip("/")
    parsed = urllib.parse.urlsplit(normalized)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    issuer_path = parsed.path.rstrip("/")
    suffix = ""
    if resource_path is not None:
        _validate_path(resource_path)
        if (
            not resource_path.strip("/")
            or resource_path.rstrip("/") == "/health"
            or (resource_path.startswith(("/.well-known/", "/oauth/")))
        ):
            raise ValueError("OAuth requires a non-root transport path outside public routes")
        suffix = resource_path.rstrip("/")
    return f"{origin}/.well-known/oauth-protected-resource{issuer_path}{suffix}"


# ---------------------------------------------------------------------------
# Route handlers
# ---------------------------------------------------------------------------


def build_oauth_routes(
    store: OAuthStore,
    issuer: str,
    configured_client_id: str | None = None,
    configured_client_secret: str | None = None,
    allowed_redirect_uris: Sequence[str] | None = None,
    resource_path: str | None = None,
):
    """Return a dict of {path: (handler, methods)} for OAuth endpoints."""
    normalized_issuer = issuer.rstrip("/")
    validated_redirects = parse_oauth_redirect_uris(allowed_redirect_uris or ())
    allowed_redirect_set = frozenset(validated_redirects)

    if configured_client_id:
        store.clients[configured_client_id] = RegisteredClient(
            client_id=configured_client_id,
            client_secret=configured_client_secret,
            redirect_uris=list(validated_redirects),
        )

    async def metadata(request: Request):
        return JSONResponse({
            "issuer": normalized_issuer,
            "authorization_endpoint": f"{normalized_issuer}/oauth/authorize",
            "token_endpoint": f"{normalized_issuer}/oauth/token",
            "response_types_supported": ["code"],
            "grant_types_supported": ["authorization_code"],
            "code_challenge_methods_supported": ["S256"],
            "token_endpoint_auth_methods_supported": ["client_secret_post"],
        })

    def _make_protected_resource_handler(resource_url: str):
        async def protected_resource_metadata(request: Request):
            return JSONResponse(
                {
                    "resource": resource_url,
                    "authorization_servers": [normalized_issuer],
                    "bearer_methods_supported": ["header"],
                }
            )

        return protected_resource_metadata

    async def register(request: Request):
        return JSONResponse(
            {
                "error": "registration_disabled",
                "error_description": (
                    "Dynamic OAuth client registration is disabled. "
                    "Configure --oauth-client-id and --oauth-client-secret on the server."
                ),
            },
            status_code=403,
        )

    async def authorize(request: Request):
        params = request.query_params
        client_id = params.get("client_id", "")
        redirect_uri = params.get("redirect_uri", "")
        response_type = params.get("response_type", "")
        state = params.get("state", "")
        code_challenge = params.get("code_challenge", "")
        code_challenge_method = params.get("code_challenge_method", "S256")

        if response_type != "code":
            return JSONResponse({"error": "unsupported_response_type"}, status_code=400)

        if not code_challenge:
            return JSONResponse(
                {"error": "invalid_request", "error_description": "code_challenge required (PKCE)"},
                status_code=400,
            )

        if code_challenge_method != "S256":
            return JSONResponse(
                {"error": "invalid_request", "error_description": "code_challenge_method must be S256"},
                status_code=400,
            )

        if not (_is_loopback_redirect_uri(redirect_uri) or redirect_uri in allowed_redirect_set):
            description = (
                "redirect_uri must be a loopback http(s) URI or an explicitly allowed redirect URI"
                if allowed_redirect_set
                else "redirect_uri must be a loopback http(s) URI"
            )
            return JSONResponse(
                {"error": "invalid_request", "error_description": description},
                status_code=400,
            )

        if not configured_client_id or not configured_client_secret:
            return JSONResponse(
                {"error": "server_error", "error_description": "OAuth requires a configured client ID and secret"},
                status_code=500,
            )

        if not _equals(client_id, configured_client_id):
            return JSONResponse({"error": "invalid_client"}, status_code=400)

        client = store.clients[client_id]
        if redirect_uri not in client.redirect_uris:
            client.redirect_uris.append(redirect_uri)

        # Codes are inserted in expiry order with the same lifetime.
        now = time.time()
        while store.codes:
            oldest = next(iter(store.codes))
            if store.codes[oldest].expires_at > now:
                break
            del store.codes[oldest]

        code = secrets.token_urlsafe(32)
        store.codes[code] = AuthorizationCode(
            code=code,
            client_id=client_id,
            redirect_uri=redirect_uri,
            code_challenge=code_challenge,
            code_challenge_method=code_challenge_method,
            expires_at=now + CODE_LIFETIME,
        )

        sep = "&" if "?" in redirect_uri else "?"
        location = f"{redirect_uri}{sep}code={urllib.parse.quote(code)}"
        if state:
            location += f"&state={urllib.parse.quote(state)}"
        return RedirectResponse(location, status_code=302)

    async def token(request: Request):
        content_type = request.headers.get("content-type", "")
        if "application/x-www-form-urlencoded" in content_type:
            try:
                form = await request.form()
                body = dict(form)
            except Exception:
                return JSONResponse({"error": "invalid_request"}, status_code=400)
        elif "application/json" in content_type:
            try:
                body = await request.json()
            except Exception:
                return JSONResponse({"error": "invalid_request"}, status_code=400)
        else:
            try:
                form = await request.form()
                body = dict(form)
            except Exception:
                return JSONResponse({"error": "invalid_request"}, status_code=400)

        if not isinstance(body, dict):
            return JSONResponse({"error": "invalid_request"}, status_code=400)

        grant_type = _str_field(body, "grant_type")
        code_value = _str_field(body, "code")
        code_verifier = _str_field(body, "code_verifier")
        client_id = _str_field(body, "client_id")
        redirect_uri = _str_field(body, "redirect_uri")
        provided_secret = _str_field(body, "client_secret")

        if any(
            field is None
            for field in (
                grant_type,
                code_value,
                code_verifier,
                client_id,
                redirect_uri,
                provided_secret,
            )
        ):
            return JSONResponse({"error": "invalid_request"}, status_code=400)

        if grant_type != "authorization_code":
            return JSONResponse({"error": "unsupported_grant_type"}, status_code=400)

        # Authenticate the confidential client before inspecting or consuming
        # authorization codes so unauthenticated callers cannot probe or burn codes.
        client = store.clients.get(client_id)
        if not client or not client.client_secret:
            return JSONResponse({"error": "invalid_client"}, status_code=401)

        if not provided_secret or not _equals(provided_secret, client.client_secret):
            return JSONResponse({"error": "invalid_client"}, status_code=401)

        auth_code = store.codes.get(code_value)
        if not auth_code:
            return JSONResponse(
                {"error": "invalid_grant", "error_description": "unknown code"}, status_code=400
            )

        if auth_code.client_id != client_id:
            return JSONResponse(
                {"error": "invalid_grant", "error_description": "client_id mismatch"}, status_code=400
            )

        if auth_code.redirect_uri != redirect_uri:
            return JSONResponse(
                {"error": "invalid_grant", "error_description": "redirect_uri mismatch"}, status_code=400
            )

        if time.time() >= auth_code.expires_at:
            del store.codes[code_value]
            return JSONResponse(
                {"error": "invalid_grant", "error_description": "code expired"}, status_code=400
            )

        if not _verify_pkce(code_verifier, auth_code.code_challenge, auth_code.code_challenge_method):
            return JSONResponse(
                {"error": "invalid_grant", "error_description": "PKCE verification failed"}, status_code=400
            )

        del store.codes[code_value]  # one-time use

        access_token = secrets.token_urlsafe(48)
        store.tokens[access_token] = AccessToken(
            token=access_token,
            client_id=client_id,
            expires_at=time.time() + TOKEN_LIFETIME,
        )

        return JSONResponse({
            "access_token": access_token,
            "token_type": "Bearer",
            "expires_in": TOKEN_LIFETIME,
        })

    parsed_issuer = urllib.parse.urlsplit(normalized_issuer)
    issuer_path = parsed_issuer.path.rstrip("/")

    routes: dict = {
        "/.well-known/oauth-authorization-server": (metadata, ["GET"]),
        "/oauth/register": (register, ["POST"]),
        "/oauth/authorize": (authorize, ["GET"]),
        "/oauth/token": (token, ["POST"]),
    }

    if resource_path is None:
        return routes

    routes["/.well-known/oauth-protected-resource"] = (
        _make_protected_resource_handler(normalized_issuer),
        ["GET"],
    )
    if issuer_path:
        routes[f"/.well-known/oauth-authorization-server{issuer_path}"] = (metadata, ["GET"])
        routes[f"/.well-known/oauth-protected-resource{issuer_path}"] = (
            _make_protected_resource_handler(normalized_issuer),
            ["GET"],
        )

    if resource_path:
        cleaned_path = resource_path.strip("/")
        if cleaned_path:
            suffixed = f"/{cleaned_path}"
            resource_url = f"{normalized_issuer}{suffixed}"
            resource_url_slash = f"{resource_url}/"
            routes[f"/.well-known/oauth-protected-resource{suffixed}"] = (
                _make_protected_resource_handler(resource_url),
                ["GET"],
            )
            routes[f"/.well-known/oauth-protected-resource{suffixed}/"] = (
                _make_protected_resource_handler(resource_url_slash),
                ["GET"],
            )
            if issuer_path:
                routes[f"/.well-known/oauth-protected-resource{issuer_path}{suffixed}"] = (
                    _make_protected_resource_handler(resource_url),
                    ["GET"],
                )
                routes[f"/.well-known/oauth-protected-resource{issuer_path}{suffixed}/"] = (
                    _make_protected_resource_handler(resource_url_slash),
                    ["GET"],
                )

    return routes


# ---------------------------------------------------------------------------
# Token validation
# ---------------------------------------------------------------------------


def validate_oauth_token(store: OAuthStore, token: str) -> bool:
    """Return True if the token is a valid, non-expired OAuth access token."""
    at = store.tokens.get(token)
    if at is None:
        return False
    if time.time() > at.expires_at:
        del store.tokens[token]
        return False
    return True
