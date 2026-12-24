"""Bearer token and OAuth authentication middleware for HTTP transports."""

from __future__ import annotations

from collections.abc import Callable, Collection
import ipaddress
import secrets

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from starlette.types import ASGIApp


_PUBLIC_PATHS = frozenset(
    {
        "/health",
        "/.well-known/oauth-authorization-server",
        "/.well-known/oauth-protected-resource",
        "/.well-known/oauth-protected-resource/mcp",
        "/.well-known/oauth-protected-resource/mcp/",
        "/.well-known/oauth-protected-resource/sse",
        "/.well-known/oauth-protected-resource/sse/",
        "/oauth/register",
        "/oauth/authorize",
        "/oauth/token",
    }
)


def _challenge_headers(resource_metadata_url: str | None, path: str) -> dict[str, str]:
    if not resource_metadata_url:
        return {"WWW-Authenticate": "Bearer"}
    # RFC 9728 §3.3 requires the advertised resource to match the requested URI.
    trimmed = path[:-1]
    if (
        trimmed
        and path.endswith("/")
        and not resource_metadata_url.endswith("/")
        and resource_metadata_url.endswith(trimmed)
    ):
        resource_metadata_url += "/"
    return {"WWW-Authenticate": f'Bearer resource_metadata="{resource_metadata_url}"'}


class AuthKeyMiddleware(BaseHTTPMiddleware):
    """Require Bearer token on all non-public paths.

    Accepts either the static auth_key or, when oauth_validator is provided,
    a valid OAuth access token as a fallback.
    """

    def __init__(
        self,
        app: ASGIApp,
        *,
        auth_key: str,
        oauth_validator: Callable[[str], bool] | None = None,
        resource_metadata_url: str | None = None,
        public_paths: Collection[str] | None = None,
    ) -> None:
        super().__init__(app)
        self._key = auth_key.encode()
        self.oauth_validator = oauth_validator
        self._metadata_url = resource_metadata_url
        self._public_paths = (
            _PUBLIC_PATHS if public_paths is None else _PUBLIC_PATHS | frozenset(public_paths)
        )

    async def dispatch(self, request, call_next):
        if request.url.path in self._public_paths:
            return await call_next(request)

        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return JSONResponse(
                {"error": "Missing or invalid Authorization header. Expected: Bearer <token>"},
                status_code=401,
                headers=_challenge_headers(self._metadata_url, request.url.path),
            )

        token = auth_header[7:]

        if secrets.compare_digest(token.encode(), self._key):
            return await call_next(request)

        if self.oauth_validator and self.oauth_validator(token):
            return await call_next(request)

        return JSONResponse(
            {"error": "Invalid authentication token"},
            status_code=401,
            headers=_challenge_headers(self._metadata_url, request.url.path),
        )


class OAuthOnlyMiddleware(BaseHTTPMiddleware):
    """Authenticate via OAuth Bearer tokens only (no static API key configured)."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        oauth_validator: Callable[[str], bool],
        resource_metadata_url: str | None = None,
        public_paths: Collection[str] | None = None,
    ) -> None:
        super().__init__(app)
        self.oauth_validator = oauth_validator
        self._metadata_url = resource_metadata_url
        self._public_paths = (
            _PUBLIC_PATHS if public_paths is None else _PUBLIC_PATHS | frozenset(public_paths)
        )

    async def dispatch(self, request, call_next):
        if request.url.path in self._public_paths:
            return await call_next(request)

        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
            if self.oauth_validator(token):
                return await call_next(request)

        return JSONResponse(
            {"error": "Unauthorized"},
            status_code=401,
            headers=_challenge_headers(self._metadata_url, request.url.path),
        )


def is_loopback_host(host: str) -> bool:
    """Return True if host refers only to a loopback interface."""
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False
