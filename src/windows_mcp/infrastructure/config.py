"""Configuration loading and merge utilities for windows-mcp."""

from __future__ import annotations

import math
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from windows_mcp.infrastructure.application_scope import ApplicationScope
from windows_mcp.infrastructure.oauth import (
    parse_oauth_redirect_uris,
    validate_oauth_public_url,
)


@dataclass
class ServerConfig:
    transport: str = "stdio"
    host: str = "localhost"
    port: int = 8000
    allow_insecure_remote: bool = False
    auth_key: str | None = None
    ssl_certfile: str | None = None
    ssl_keyfile: str | None = None
    # When True (and transport is streamable-http) FastMCP is run with
    # stateless_http=True: no Mcp-Session-Id header is issued and the
    # server does not maintain per-connection session state. Useful for
    # resilience against server restarts (a reconnecting client is not
    # rejected with "Session not found") and for horizontal scaling
    # behind a load balancer.
    stateless_http: bool = False
    # Language of the tool descriptions, server instructions and on-screen prompts.
    # English until the translations have been reviewed by native speakers; "auto"
    # follows the Windows display language, or a tag such as "zh-CN" picks one.
    language: str = "en"


@dataclass
class SecurityConfig:
    ip_allowlist: list[str] = field(default_factory=list)
    cors_origins: list[str] = field(default_factory=list)
    oauth_client_id: str | None = None
    oauth_client_secret: str | None = None
    oauth_public_url: str | None = None
    oauth_allowed_redirect_uris: list[str] | None = None


@dataclass
class ToolsConfig:
    exclude: list[str] = field(default_factory=list)


@dataclass
class ControlConfig:
    # Raw relative device units and hook screen pixels are intentionally separate.
    mouse_takeover_units: int = 500
    mouse_takeover_pixels: int = 500  # Accepted for compatibility; pixel fallback is disabled.
    enabled: bool = True
    idle_timeout_seconds: float = 10.0
    policy: str = "relaxed"
    # Countdown before AI starts a new control period; 0 disables the prompt.
    consent_countdown_seconds: int = 10


@dataclass
class WindowsMCPConfig:
    server: ServerConfig = field(default_factory=ServerConfig)
    security: SecurityConfig = field(default_factory=SecurityConfig)
    tools: ToolsConfig = field(default_factory=ToolsConfig)
    control: ControlConfig = field(default_factory=ControlConfig)
    source_path: Path | None = None
    applications: ApplicationScope | None = None


CONFIG_DIR = Path("~/.windows-mcp").expanduser()
CONFIG_FILE = CONFIG_DIR / "config.toml"


def discover_config_path(explicit_path: str | None) -> Path | None:
    """Find config path using precedence: explicit > ~/.windows-mcp/config.toml."""
    if explicit_path:
        return Path(explicit_path).expanduser()

    if CONFIG_FILE.exists():
        return CONFIG_FILE

    return None


def _list_of_strings(raw: object, key: str) -> list[str]:
    if raw is None:
        return []
    if not isinstance(raw, list) or not all(isinstance(i, str) for i in raw):
        raise ValueError(f"{key} must be an array of strings")
    return raw


def _table(data: dict, key: str) -> dict:
    raw = data.get(key, {})
    if not isinstance(raw, dict):
        raise ValueError(f"[{key}] must be a TOML table, not {type(raw).__name__}")
    return raw


def _strict_bool(raw: object, key: str) -> bool:
    if isinstance(raw, bool):
        return raw
    raise ValueError(f"{key} must be a TOML boolean, not {type(raw).__name__}")


def _strict_string(raw: object, key: str) -> str:
    if isinstance(raw, str):
        return raw
    raise ValueError(f"{key} must be a TOML string, not {type(raw).__name__}")


def _strict_int(raw: object, key: str) -> int:
    # TOML booleans are a subclass of int; reject them explicitly.
    if isinstance(raw, bool):
        raise ValueError(f"{key} must be a TOML integer, not bool")
    if isinstance(raw, int):
        return raw
    raise ValueError(f"{key} must be a TOML integer, not {type(raw).__name__}")


_LANGUAGE_TAG = re.compile(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*")


def validate_language(raw: object) -> str:
    """Share language-setting validation between TOML, CLI and environment inputs."""
    if isinstance(raw, str) and (raw.lower() == "auto" or _LANGUAGE_TAG.fullmatch(raw)):
        return raw
    raise ValueError(
        f'server.language must be "auto" or a language tag such as "en" or "zh-CN", got {raw!r}'
    )


def validate_idle_timeout(raw: object) -> float:
    """Share finite, positive timeout validation between TOML and CLI inputs."""
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValueError("control.idle_timeout_seconds must be a finite positive number")
    try:
        value = float(raw)
    except OverflowError:
        raise ValueError("control.idle_timeout_seconds must be a finite positive number") from None
    if not math.isfinite(value) or value <= 0:
        raise ValueError("control.idle_timeout_seconds must be a finite positive number")
    return value


def load_config(path: Path | None) -> WindowsMCPConfig:
    """Load and validate TOML config file. Returns defaults when path is None."""
    cfg = WindowsMCPConfig()
    if path is None:
        return cfg

    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    # Accept a UTF-8 BOM, which Windows PowerShell 5.1 writes (Set-Content -Encoding UTF8).
    data = tomllib.loads(path.read_text(encoding="utf-8-sig"))

    server = _table(data, "server")
    security = _table(data, "security")
    tools = _table(data, "tools")
    control = _table(data, "control")
    if "applications" in data:
        apps = _table(data, "applications")
        if apps.keys() - {"allow", "exclude"}:
            raise ValueError("[applications] accepts only allow and exclude")
        if "allow" in apps and not apps["allow"]:
            raise ValueError("applications.allow must be a nonempty array of executable names")
        cfg.applications = ApplicationScope(
            allow=tuple(_list_of_strings(apps.get("allow"), "applications.allow")),
            exclude=tuple(_list_of_strings(apps.get("exclude"), "applications.exclude")),
        )

    _VALID_TRANSPORTS = {"stdio", "sse", "streamable-http"}
    if "transport" in server:
        t = _strict_string(server["transport"], "server.transport")
        if t not in _VALID_TRANSPORTS:
            raise ValueError(f"server.transport must be one of {_VALID_TRANSPORTS}, got {t!r}")
        cfg.server.transport = t
    if "host" in server:
        cfg.server.host = _strict_string(server["host"], "server.host")
    if "port" in server:
        cfg.server.port = _strict_int(server["port"], "server.port")
        if not 0 <= cfg.server.port <= 65535:
            raise ValueError("server.port must be between 0 and 65535")
    if "allow_insecure_remote" in server:
        cfg.server.allow_insecure_remote = _strict_bool(
            server["allow_insecure_remote"], "server.allow_insecure_remote"
        )
    if "auth_key" in server:
        cfg.server.auth_key = _strict_string(server["auth_key"], "server.auth_key") or None
    if "ssl_certfile" in server:
        raw = _strict_string(server["ssl_certfile"], "server.ssl_certfile") or None
        if raw:
            cfg.server.ssl_certfile = str((path.parent / raw).resolve())
    if "ssl_keyfile" in server:
        raw = _strict_string(server["ssl_keyfile"], "server.ssl_keyfile") or None
        if raw:
            cfg.server.ssl_keyfile = str((path.parent / raw).resolve())
    if "stateless_http" in server:
        cfg.server.stateless_http = _strict_bool(server["stateless_http"], "server.stateless_http")
    if "language" in server:
        cfg.server.language = validate_language(server["language"])

    if "ip_allowlist" in security:
        cfg.security.ip_allowlist = _list_of_strings(
            security["ip_allowlist"], "security.ip_allowlist"
        )
    if "cors_origins" in security:
        cfg.security.cors_origins = _list_of_strings(
            security["cors_origins"], "security.cors_origins"
        )
    if "oauth_client_id" in security:
        cfg.security.oauth_client_id = (
            _strict_string(security["oauth_client_id"], "security.oauth_client_id") or None
        )
    if "oauth_client_secret" in security:
        cfg.security.oauth_client_secret = (
            _strict_string(security["oauth_client_secret"], "security.oauth_client_secret") or None
        )
    if "oauth_public_url" in security:
        raw_public_url = _strict_string(security["oauth_public_url"], "security.oauth_public_url")
        try:
            cfg.security.oauth_public_url = validate_oauth_public_url(raw_public_url)
        except ValueError as exc:
            raise ValueError(f"security.oauth_public_url: {exc}") from None
    if "oauth_allowed_redirect_uris" in security:
        raw_redirect_uris = _list_of_strings(
            security["oauth_allowed_redirect_uris"], "security.oauth_allowed_redirect_uris"
        )
        try:
            cfg.security.oauth_allowed_redirect_uris = parse_oauth_redirect_uris(raw_redirect_uris)
            if raw_redirect_uris and not cfg.security.oauth_allowed_redirect_uris:
                raise ValueError("expected at least one redirect URI")
        except ValueError as exc:
            raise ValueError(f"security.oauth_allowed_redirect_uris: {exc}") from None

    if "exclude" in tools:
        cfg.tools.exclude = _list_of_strings(tools["exclude"], "tools.exclude")

    if "policy" in control:
        if control["policy"] not in ("relaxed", "balanced", "strict"):
            raise ValueError("control.policy must be relaxed, balanced, or strict")
        cfg.control.policy = control["policy"]

    if "enabled" in control:
        cfg.control.enabled = _strict_bool(control["enabled"], "control.enabled")
    if "idle_timeout_seconds" in control:
        cfg.control.idle_timeout_seconds = validate_idle_timeout(control["idle_timeout_seconds"])

    if "consent_countdown_seconds" in control:
        value = _strict_int(
            control["consent_countdown_seconds"], "control.consent_countdown_seconds"
        )
        if not 0 <= value <= 60:
            raise ValueError("control.consent_countdown_seconds must be between 0 and 60")
        cfg.control.consent_countdown_seconds = value

    for key in ("mouse_takeover_units", "mouse_takeover_pixels"):
        if key in control:
            value = _strict_int(control[key], f"control.{key}")
            if not 40 <= value <= 2000:
                raise ValueError(f"control.{key} must be between 40 and 2000")
            setattr(cfg.control, key, value)

    cfg.source_path = path
    return cfg


# TOML basic strings must escape the quote, the backslash and every control
# character except tab; unescaped Windows paths would make the file unparsable.
_TOML_ESCAPES = {
    ord('"'): '\\"',
    ord("\\"): "\\\\",
    **{code: f"\\u{code:04X}" for code in (*range(0x20), 0x7F) if code != 0x09},
}


def _toml_string(value: str) -> str:
    """Return *value* as a quoted TOML basic string."""
    return f'"{value.translate(_TOML_ESCAPES)}"'


def write_config(cfg: WindowsMCPConfig, path: Path) -> None:
    """Serialize *cfg* to TOML at *path*, writing only non-default values."""
    lines: list[str] = []

    sd, dd = cfg.server, ServerConfig()
    server_lines: list[str] = []
    if sd.transport != dd.transport:
        server_lines.append(f"transport = {_toml_string(sd.transport)}")
    if sd.host != dd.host:
        server_lines.append(f"host = {_toml_string(sd.host)}")
    if sd.port != dd.port:
        server_lines.append(f"port = {sd.port}")
    if sd.allow_insecure_remote:
        server_lines.append("allow_insecure_remote = true")
    if sd.auth_key:
        server_lines.append(f"auth_key = {_toml_string(sd.auth_key)}")
    if sd.ssl_certfile:
        server_lines.append(f"ssl_certfile = {_toml_string(sd.ssl_certfile)}")
    if sd.ssl_keyfile:
        server_lines.append(f"ssl_keyfile = {_toml_string(sd.ssl_keyfile)}")
    if sd.stateless_http:
        server_lines.append("stateless_http = true")
    if sd.language != dd.language:
        server_lines.append(f"language = {_toml_string(sd.language)}")
    if server_lines:
        lines += ["[server]"] + server_lines + [""]

    sec = cfg.security
    sec_lines: list[str] = []
    if sec.ip_allowlist:
        items = ", ".join(_toml_string(ip) for ip in sec.ip_allowlist)
        sec_lines.append(f"ip_allowlist = [{items}]")
    if sec.cors_origins:
        items = ", ".join(_toml_string(o) for o in sec.cors_origins)
        sec_lines.append(f"cors_origins = [{items}]")
    if sec.oauth_client_id:
        sec_lines.append(f"oauth_client_id = {_toml_string(sec.oauth_client_id)}")
    if sec.oauth_client_secret:
        sec_lines.append(f"oauth_client_secret = {_toml_string(sec.oauth_client_secret)}")
    if sec.oauth_public_url:
        sec_lines.append(f"oauth_public_url = {_toml_string(sec.oauth_public_url)}")
    if sec.oauth_allowed_redirect_uris is not None:
        items = ", ".join(_toml_string(uri) for uri in sec.oauth_allowed_redirect_uris)
        sec_lines.append(f"oauth_allowed_redirect_uris = [{items}]")
    if sec_lines:
        lines += ["[security]"] + sec_lines + [""]

    if cfg.tools.exclude:
        items = ", ".join(_toml_string(t) for t in cfg.tools.exclude)
        lines += ["[tools]", f"exclude = [{items}]", ""]

    if cfg.applications is not None:
        lines.append("[applications]")
        for key in ("allow", "exclude"):
            names = getattr(cfg.applications, key)
            if names:
                items = ", ".join(_toml_string(name) for name in names)
                lines.append(f"{key} = [{items}]")
        lines.append("")

    ctrl, default_ctrl = cfg.control, ControlConfig()
    control_lines = [
        f"{key} = {getattr(ctrl, key)}"
        for key in ("mouse_takeover_units", "mouse_takeover_pixels", "consent_countdown_seconds")
        if getattr(ctrl, key) != getattr(default_ctrl, key)
    ]
    if ctrl.policy != default_ctrl.policy:
        control_lines.append(f"policy = {_toml_string(ctrl.policy)}")
    if ctrl.enabled != default_ctrl.enabled:
        control_lines.append(f"enabled = {str(ctrl.enabled).lower()}")
    if ctrl.idle_timeout_seconds != default_ctrl.idle_timeout_seconds:
        control_lines.append(f"idle_timeout_seconds = {ctrl.idle_timeout_seconds}")
    if control_lines:
        lines += ["[control]", *control_lines, ""]

    path.write_text("\n".join(lines), encoding="utf-8")
