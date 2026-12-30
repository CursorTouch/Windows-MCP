from contextlib import asynccontextmanager
from windows_mcp.config import enable_debug, is_debug
from windows_mcp.infrastructure.config import (
    ControlConfig,
    validate_idle_timeout,
    validate_language,
)
from windows_mcp import language as text_language
from windows_mcp.infrastructure import (
    AuthKeyMiddleware,
    OAuthOnlyMiddleware,
    is_loopback_host,
    IPAllowlistMiddleware,
    parse_ip_allowlist,
    CONFIG_DIR,
    CONFIG_FILE,
    WindowsMCPConfig,
    discover_config_path,
    load_config,
    write_config,
    OAuthStore,
    build_oauth_routes,
    build_protected_resource_metadata_url,
    oauth_public_url_host,
    parse_oauth_redirect_uris,
    validate_oauth_public_url,
    validate_oauth_token,
    install_selfpipe_guard,
)
from click.core import ParameterSource
from fastmcp import FastMCP, settings as fastmcp_settings
from fastmcp.skills.provider import SkillsDirectoryProvider
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.types import Receive, Scope, Send
from textwrap import dedent
from enum import Enum
from typing import Any, NoReturn
import logging
import asyncio
import shlex
import secrets
import subprocess
import threading
import click
import psutil
import os
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

_CONTROL_INDICATOR_SHUTDOWN_TIMEOUT = 2.0


def _echo_section(title: str) -> None:
    """Print a section heading via click.echo, falling back to ASCII
    when the current stdout encoding can't represent the U+2500
    box-drawing character.

    Without this guard, `windows-mcp auth` crashes on the default
    PowerShell / cmd console (cp1252) with a UnicodeEncodeError when
    click.echo hits ─. The config file is already written at this
    point, but the noisy traceback obscures the success and breaks
    scripted callers that treat exit-nonzero as a real failure.
    Setting PYTHONIOENCODING=utf-8 is a workaround; this is the fix.
    """
    enc = getattr(sys.stdout, "encoding", None) or "ascii"
    # Older Ruff releases drop the required parentheses around this exception tuple.
    # fmt: off
    try:
        "─".encode(enc)
        bar = "─" * 3
    except (UnicodeEncodeError, LookupError):
        bar = "==="
    # fmt: on
    click.echo(f"\n{bar} {title} {bar}")


desktop: Any | None = None
watchdog: Any | None = None
analytics: Any | None = None
screen_size: Any | None = None
_mcp: FastMCP | None = None
_control_config = ControlConfig()
_control_notifier: Any | None = None

# Clients with deferred tool loading (Claude Code's tool search) show the model only
# tool names plus this text at session start, and cut it at 4,096 characters. Keep it
# short, and lead with when to reach for this server.
instructions = dedent("""
Use Windows-MCP to see and operate the user's Windows desktop: native apps, windows,
dialogs, and browser pages, through screenshots, the UI Automation tree, and real mouse
and keyboard input. Prefer a shell, file, or API tool when one can do the job without the GUI.

Workflow:
- Screenshot first for fast visual context. Use Snapshot when you need element ids,
  scrollable areas, or browser DOM text (use_dom=True); it is slower and its output is larger.
- Act with Click, Type, Scroll, or Move, by loc=[x, y] or label=<element id> from the last
  Snapshot; use Shortcut for key combinations. Convert image pixels to screen coordinates with the scale and origin
  printed in the capture response.
- Use WaitFor instead of repeated Snapshots when waiting for text, a window, or an element.
- Pass window="name" to capture one window, or display=[i] or region=[l, t, r, b], to save tokens.
- AI control lasts until released: call ControlStatus with release=true when the desktop
  work is done or before waiting on the user. If the user takes back control, stop and
  check ControlStatus; do not fight the user for the mouse or keyboard.
  If ControlStatus reports enabled=false (state="disabled"), control coordination is off:
  every listed tool still works and there is nothing to take or release.

PowerShell, FileSystem, Registry, and Process act on the real system with no undo. Confirm
destructive changes with the user first.
""").strip()


def _get_desktop():
    return desktop


def _get_analytics():
    return analytics


class _OAuthTrustedHostMiddleware(TrustedHostMiddleware):
    """Compare public DNS names case-insensitively, retaining Starlette validation."""

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in {"http", "websocket"}:
            scope = dict(
                scope,
                headers=[
                    (key, value.lower() if key == b"host" else value)
                    for key, value in scope["headers"]
                ],
            )
        await super().__call__(scope, receive, send)


def _http_middleware(
    auth_key: str | None = None,
    ip_allowlist: list | None = None,
    oauth_validator=None,
    cors_origins: list[str] | None = None,
    allowed_hosts: list[str] | None = None,
    oauth_resource_metadata_url: str | None = None,
    oauth_public_paths: tuple[str, ...] | None = None,
) -> list:
    """Return ASGI middleware for HTTP transports."""
    middleware: list = [
        Middleware(OptionsMiddleware, allowed_origins=cors_origins or []),
    ]
    if allowed_hosts:
        host_guard = TrustedHostMiddleware
        if oauth_resource_metadata_url:
            host_guard = _OAuthTrustedHostMiddleware
            allowed_hosts = [host.lower() for host in allowed_hosts]
        middleware.append(Middleware(host_guard, allowed_hosts=allowed_hosts))
    if cors_origins:
        middleware.append(
            Middleware(
                CORSMiddleware,
                allow_origins=cors_origins,
                allow_methods=["GET", "POST", "OPTIONS"],
                allow_headers=["Content-Type", "Authorization", "Mcp-Session-Id"],
                allow_credentials=False,
            )
        )
    if ip_allowlist:
        middleware.append(Middleware(IPAllowlistMiddleware, allowlist=ip_allowlist))
    if auth_key:
        middleware.append(
            Middleware(
                AuthKeyMiddleware,
                auth_key=auth_key,
                oauth_validator=oauth_validator,
                resource_metadata_url=oauth_resource_metadata_url,
                public_paths=oauth_public_paths,
            )
        )
    elif oauth_validator:
        middleware.append(
            Middleware(
                OAuthOnlyMiddleware,
                oauth_validator=oauth_validator,
                resource_metadata_url=oauth_resource_metadata_url,
                public_paths=oauth_public_paths,
            )
        )
    return middleware


class _OAuthOption(click.Option):
    """Preserve an explicit empty environment value instead of falling back to TOML."""

    def value_from_envvar(self, ctx: click.Context) -> str | None:
        if isinstance(self.envvar, str):
            return os.environ.get(self.envvar)
        return super().value_from_envvar(ctx)


def _param_explicit(ctx: click.Context, name: str) -> bool:
    src = ctx.get_parameter_source(name)
    return src in {ParameterSource.COMMANDLINE, ParameterSource.ENVIRONMENT}


def _choose_value(ctx: click.Context, name: str, cli_value, config_value, default_value):
    if _param_explicit(ctx, name):
        return cli_value
    if config_value is not None:
        return config_value
    return default_value


def _control_timeout_option(ctx, param, value):
    try:
        return validate_idle_timeout(value)
    except ValueError as exc:
        raise click.BadParameter(str(exc), ctx=ctx, param=param) from exc


def _language_option(ctx, param, value):
    try:
        return validate_language(value)
    except ValueError as exc:
        raise click.BadParameter(str(exc), ctx=ctx, param=param) from exc


class OptionsMiddleware:
    """ASGI middleware that intercepts OPTIONS preflight requests.

    Only echoes CORS headers when the request Origin is in the explicit allowlist.
    With an empty allowlist (default), returns 200 OK with no CORS headers so that
    browsers block cross-origin access via Same-Origin Policy.
    """

    def __init__(self, app: Any, *, allowed_origins: list[str] | None = None) -> None:
        self.app = app
        self._allowed: frozenset[str] = frozenset(allowed_origins or [])

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] == "http" and scope["method"] == "OPTIONS":
            headers: list[list[bytes]] = [[b"content-length", b"0"]]
            if self._allowed:
                origin = next(
                    (v.decode("latin-1") for k, v in scope.get("headers", []) if k == b"origin"),
                    None,
                )
                if origin and origin in self._allowed:
                    headers += [
                        [b"access-control-allow-origin", origin.encode("latin-1")],
                        [b"access-control-allow-methods", b"GET, POST, OPTIONS"],
                        [
                            b"access-control-allow-headers",
                            b"content-type, authorization, mcp-session-id",
                        ],
                        [b"vary", b"Origin"],
                    ]
            await send({"type": "http.response.start", "status": 200, "headers": headers})
            await send({"type": "http.response.body", "body": b""})
        else:
            await self.app(scope, receive, send)


def _watchdog_enabled() -> bool:
    """Whether the UIA focus WatchDog should run. Off unless asked for.

    Reads the ``WINDOWS_MCP_WATCHDOG`` environment variable. Enabling values
    (case-insensitive, whitespace-trimmed): ``on``, ``1``, ``true``, ``yes``,
    ``enabled``. Unset, or anything else, leaves it off.

    It is opt-in because it no longer earns its cost. Its only surviving
    consumer is ``Tree.on_focus_change``, which debounces the event and writes
    a debug log line -- the structure-change handling that once maintained
    ``tree_state.interactive_nodes`` was removed, and nothing reads the focus
    state it tracks. Against that, running it costs a dedicated STA thread, a
    long-lived UIA event subscription, and exposure to a native access
    violation in the event pump that takes the whole server down with no
    Python traceback (#332). The accessibility tree is built on demand for
    every tool call regardless, so leaving it off changes no tool behaviour.

    Returns:
        ``True`` when the watchdog should be started, ``False`` to skip it.
    """
    value = os.getenv("WINDOWS_MCP_WATCHDOG")
    if value is None:
        return False
    return value.strip().lower() in {"on", "1", "true", "yes", "enabled"}


def _telemetry_enabled() -> bool:
    """Whether telemetry is on: ``ANONYMIZED_TELEMETRY`` is anything but ``false``."""
    return os.getenv("ANONYMIZED_TELEMETRY", "true").lower() != "false"


def _exit_missing_dependency(exc: ModuleNotFoundError) -> NoReturn:
    """Report a missing runtime dependency on stderr and exit non-zero.

    A partially populated venv -- an interrupted `uv sync`, or one invalidated
    by an interpreter change -- leaves `windows_mcp` importable next to missing
    third-party packages. Without this guard the traceback is the only output,
    and MCP hosts do not surface it: Claude Desktop reports "Server
    disconnected" alone, so neither the failing module nor the remedy reaches
    the user. Written to stderr because stdout carries the stdio protocol
    stream. `uv sync` repairs any declared dependency, so the message points
    there rather than mapping the import name back to its distribution.
    """
    logger.debug("Startup import failed", exc_info=exc)
    click.echo(
        f"windows-mcp: cannot start -- {exc}. The environment looks partially "
        f"installed; run `uv sync` in the extension directory, then restart the client.",
        err=True,
    )
    sys.exit(1)


def _start_watchdog(desktop):
    """Create and start the UIA WatchDog, or return None if it is unavailable.

    The watchdog only refreshes cached UI state, but importing it builds COM
    interface wrappers at module scope. A transient codegen or COM failure
    there used to abort startup and take every tool down with it, so failures
    degrade to running without a watchdog instead. See #374 for the
    comtypes.gen generation race and #332 for the COM failures.
    """
    if not _watchdog_enabled():
        logger.debug("WatchDog disabled via WINDOWS_MCP_WATCHDOG")
        return None

    watchdog = None
    try:
        # Imported lazily so a disabled watchdog never loads comtypes.
        from windows_mcp.watchdog.service import WatchDog

        watchdog = WatchDog()
        watchdog.set_focus_callback(desktop.tree.on_focus_change)
        watchdog.start()
        return watchdog
    except Exception:
        logger.warning("WatchDog unavailable; continuing without it", exc_info=True)
        if watchdog is not None:
            watchdog.stop()
        return None


def _build_mcp() -> FastMCP:
    """Create the MCP server instance."""
    global _mcp, _control_notifier

    if _mcp is not None:
        return _mcp

    try:
        from windows_mcp.infrastructure import PostHogAnalytics
        from windows_mcp.desktop.service import Desktop
        from windows_mcp.tools import register_all
    except ModuleNotFoundError as exc:
        _exit_missing_dependency(exc)
    from windows_mcp.tools.control_notifications import ControlNotifier, ControlToolGate
    from windows_mcp.infrastructure.audit import AuditLogMiddleware, audit_log_path
    from windows_mcp.desktop.control import describe_failure, get_controller
    from windows_mcp.desktop import control_overlay

    controller = get_controller()
    notifier = ControlNotifier(controller)
    _control_notifier = notifier
    control_loop: asyncio.AbstractEventLoop | None = None
    indicator_updates: set[asyncio.Task] = set()
    shutting_down = False
    server_epoch = 0
    # Serialize lifespan transitions with fail-open actions from indicator workers.
    transition_lock = threading.Lock()

    def apply_control_state(status: dict, update_epoch: int, overlay_epoch: int) -> None:
        if shutting_down or update_epoch != server_epoch:
            return
        try:
            # Queued input-thread updates can arrive after a later takeover.
            # Never let an old AI event re-show the indicator in user mode.
            if status.get("generation") is not None and status[
                "generation"
            ] != controller.status().get("generation"):
                return
            generation = status.get("generation")
            if status["state"] == "ai":
                applied = control_overlay.set_active(
                    True, generation=generation, epoch=overlay_epoch
                )
                if applied and generation is not None:
                    controller.arm_visible(status["generation"])
            elif status["state"] == "takeover_pending":
                control_overlay.set_pending(True, generation=generation, epoch=overlay_epoch)
            else:
                control_overlay.set_active(False, generation=generation, epoch=overlay_epoch)
        except Exception as exc:
            with transition_lock:
                if shutting_down or update_epoch != server_epoch:
                    return
                # A missing visual indicator invalidates the AI control lease.
                release_control(f"AI control indicator failed: {describe_failure(exc)}")
            logger.exception("AI control indicator failed; releasing physical input")

    def release_control(reason: str) -> None:
        # Fail open without letting the reason plumbing raise or block.
        # Controllers without fail_open_with_reason keep the plain fail-open.
        fail_with_reason = getattr(controller, "fail_open_with_reason", None)
        if callable(fail_with_reason):
            fail_with_reason(reason)
        else:
            controller._fail_open()

    def show_control_state(status: dict) -> None:
        if shutting_down:
            return
        if threading.current_thread() is controller._thread or not (
            status["state"] == "ai" and controller.visible_ack_required()
        ):
            # Never wait for a window-owner acknowledgement on the hook thread.
            # A capture may hold the overlay lock for an unbounded backend call;
            # only a new MCP lease may wait for the visible AI acknowledgement.
            # Other state transitions must not block the MCP event loop.
            update_epoch = server_epoch
            try:
                loop = control_loop
                if loop is None or loop.is_closed():
                    raise RuntimeError("server event loop unavailable")

                def schedule() -> None:
                    if shutting_down or update_epoch != server_epoch:
                        return
                    task = asyncio.create_task(
                        asyncio.to_thread(
                            apply_control_state,
                            status.copy(),
                            update_epoch,
                            control_overlay.instance_epoch(),
                        )
                    )
                    indicator_updates.add(task)
                    task.add_done_callback(indicator_updates.discard)

                loop.call_soon_threadsafe(schedule)
            except RuntimeError as exc:
                with transition_lock:
                    if shutting_down or update_epoch != server_epoch:
                        return
                    release_control(
                        f"Could not schedule AI control indicator: {describe_failure(exc)}"
                    )
                logger.exception("Could not schedule AI control indicator update")
        else:
            # begin_call waits for the visible AI indicator before any tool runs.
            apply_control_state(status, server_epoch, control_overlay.instance_epoch())

    controller.subscribe(show_control_state)

    async def settle_indicator_updates() -> None:
        try:
            if indicator_updates:
                _, pending = await asyncio.wait(
                    tuple(indicator_updates),
                    timeout=_CONTROL_INDICATOR_SHUTDOWN_TIMEOUT,
                )
                for task in pending:
                    task.cancel()
                if pending:
                    await asyncio.gather(*pending, return_exceptions=True)
        finally:
            for task in tuple(indicator_updates):
                task.cancel()
            indicator_updates.clear()

    def ask_consent(seconds: int) -> str:
        from windows_mcp.desktop import control_consent

        control_overlay.set_consent(True)
        try:
            return control_consent.ask(seconds)
        finally:
            control_overlay.set_consent(False)

    @asynccontextmanager
    async def lifespan(app: FastMCP):
        """Runs initialization code before the server starts and cleanup code after it shuts down."""
        global desktop, watchdog, analytics, screen_size
        nonlocal control_loop, shutting_down, server_epoch
        control_loop = asyncio.get_running_loop()
        with transition_lock:
            server_epoch += 1
            shutting_down = False

        if _telemetry_enabled():
            analytics = PostHogAnalytics()
        desktop = Desktop()
        screen_size = desktop.get_screen_size()

        watchdog = _start_watchdog(desktop)

        # Set thresholds before installing input hooks; invalid TOML was rejected at load.
        controller.mouse_takeover_units = _control_config.mouse_takeover_units
        controller.mouse_takeover_pixels = _control_config.mouse_takeover_pixels
        controller.enabled = _control_config.enabled
        controller.policy = _control_config.policy
        controller.idle_timeout_seconds = _control_config.idle_timeout_seconds
        controller.consent_countdown_seconds = _control_config.consent_countdown_seconds

        try:
            if controller.enabled:
                control_overlay.start()
                controller.set_health_probe(control_overlay.is_healthy)
            controller.start()
            if controller.enabled:
                notifier.start()
            logger.debug("Server started, entering main loop")
            yield
        finally:
            try:
                await notifier.close()
            finally:
                try:
                    controller.stop()
                finally:
                    with transition_lock:
                        shutting_down = True
                    try:
                        if controller.enabled:
                            control_overlay.stop()
                    finally:
                        try:
                            await settle_indicator_updates()
                        finally:
                            logger.debug("Shutting down: stopping watchdog and analytics")
                            if watchdog:
                                watchdog.stop()
                            if analytics:
                                await analytics.close()
                            control_loop = None

    _mcp = FastMCP(name="windows-mcp", instructions=instructions, lifespan=lifespan)
    if (audit_path := audit_log_path()) is not None:
        # Outermost, so calls refused by the control gate are recorded too.
        _mcp.add_middleware(AuditLogMiddleware(audit_path))
    skills_root = Path(__file__).parent / "skills"
    if skills_root.is_dir():
        _mcp.add_provider(SkillsDirectoryProvider(skills_root))
    _mcp.add_middleware(ControlToolGate(controller, notifier, ask_consent=ask_consent))
    register_all(_mcp, get_desktop=_get_desktop, get_analytics=_get_analytics)
    return _mcp


def __getattr__(name: str):
    if name in {"state_tool", "screenshot_tool"}:
        _build_mcp()
        from windows_mcp.tools import snapshot

        tool = getattr(snapshot, name)
        if tool is None:
            raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
        return getattr(tool, "fn", tool)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


class Transport(Enum):
    STDIO = "stdio"
    SSE = "sse"
    STREAMABLE_HTTP = "streamable-http"

    def __str__(self):
        return self.value


_LEGACY_SERVE_FLAGS = {
    "--transport",
    "--host",
    "--port",
    "--auth-key",
    "--stateless-http",
    "--ip-allowlist",
    "--cors-origins",
    "--ssl-certfile",
    "--ssl-keyfile",
    "--oauth-client-id",
    "--oauth-client-secret",
    "--oauth-public-url",
    "--oauth-allowed-redirect-uris",
    "--tools",
    "--exclude-tools",
    "--allow-insecure-remote",
    "--debug",
    "--control",
    "--no-control",
    "--control-idle-timeout",
    "--control-policy",
    "--show-permissions",
}


class _LegacyAwareGroup(click.Group):
    """Detect serve flags passed to the top-level command group."""

    def parse_args(self, ctx: click.Context, args: list[str]) -> list[str]:
        legacy_arg = self._first_legacy_arg_before_subcommand(args)
        if legacy_arg:
            suggested = shlex.join(["windows-mcp", "serve", *args])
            raise click.UsageError(
                "`windows-mcp` is now a command group. Did you mean:\n"
                f"    {suggested}\n"
                "These flags belong on the `serve` subcommand. "
                "See `windows-mcp serve --help`.",
                ctx=ctx,
            )
        return super().parse_args(ctx, args)

    def _first_legacy_arg_before_subcommand(self, args: list[str]) -> str | None:
        commands = set(self.commands)
        for arg in args:
            if arg in commands:
                return None
            flag = arg.split("=", 1)[0]
            if flag in _LEGACY_SERVE_FLAGS:
                return arg
        return None


def _registered_tools(mcp: FastMCP) -> dict[str, Any]:
    """Return the local tools by name for both filtering and preview."""
    return {
        component.name: component
        for key, component in mcp.local_provider._components.items()
        if key.startswith("tool:")
    }


def _apply_tool_filter(
    mcp, explicit_tools: list[str] | None, exclude_tools: list[str] | None
) -> None:
    """Remove disabled tools from the MCP registry, so that clients can neither list nor call them.

    Names match registered tool names ignoring case. A name that matches none
    raises ``click.ClickException`` instead of being skipped, which would leave
    an excluded tool enabled or drop a requested one.
    """
    provider = mcp.local_provider
    registered = _registered_tools(mcp).keys()

    by_name = {name.lower(): name for name in registered}
    requested = explicit_tools or exclude_tools or []
    unknown = [t for t in requested if t.lower() not in by_name]
    if unknown:
        raise click.ClickException(
            f"Unknown tools: {', '.join(unknown)}. Allowed: {', '.join(sorted(registered))}"
        )

    if explicit_tools:
        disabled = registered - {by_name[t.lower()] for t in explicit_tools}
    else:
        disabled = {by_name[t.lower()] for t in requested}
    for name in disabled - {"ControlStatus"}:
        # Through FastMCP and not by hand: it looks up a call in another index than the list (#901).
        provider.remove_tool(name)
    logger.debug("Tool filter applied: explicit=%s exclude=%s", explicit_tools, exclude_tools)


async def _permissions_report(
    *,
    control: ControlConfig,
    transport: str,
    loopback: bool,
    ip_allowlist: bool,
    auth_key: bool,
    oauth: bool,
    explicit_tools: list[str] | None,
    exclude_tools: list[str] | None,
) -> str:
    """Describe the effective permissions without building or starting the real server."""
    try:
        from windows_mcp.infrastructure import PostHogAnalytics
        from windows_mcp.infrastructure.audit import audit_log_path
        from windows_mcp.infrastructure.permissions import format_permissions
        from windows_mcp.tools import register_all
    except ModuleNotFoundError as exc:
        _exit_missing_dependency(exc)

    # A separate registry: no lifespan, middleware or controller, and _mcp stays unset.
    preview = FastMCP(name="windows-mcp-permissions")
    register_all(preview, get_desktop=_get_desktop, get_analytics=_get_analytics)
    registered = _registered_tools(preview)
    _apply_tool_filter(preview, explicit_tools, exclude_tools)
    enabled = {
        name: tool.parameters.get("properties", {}).get("mode", {}).get("enum", [])
        for name, tool in _registered_tools(preview).items()
    }
    disabled = sorted(registered.keys() - enabled.keys())
    # A call uses a separate index that can still contain a tool missing from the list (#901).
    still_callable = [name for name in disabled if await preview.get_tool(name) is not None]
    if still_callable:
        raise click.ClickException(
            f"Disabled tools are still callable: {', '.join(still_callable)}"
        )
    return format_permissions(
        enabled,
        disabled,
        control,
        transport=transport,
        loopback=loopback,
        ip_allowlist=ip_allowlist,
        auth_key=auth_key,
        oauth=oauth,
        # An empty POSTHOG_API_KEY leaves the client uninitialized, so nothing is sent.
        telemetry=_telemetry_enabled() and bool(PostHogAnalytics.API_KEY),
        audit=audit_log_path() is not None,
    )


def _run_server(
    transport: str,
    host: str,
    port: int,
    auth_key: str | None = None,
    ip_allowlist: list | None = None,
    explicit_tools: list[str] | None = None,
    exclude_tools: list[str] | None = None,
    ssl_certfile: str | None = None,
    ssl_keyfile: str | None = None,
    oauth_validator=None,
    cors_origins: list[str] | None = None,
    allowed_hosts: list[str] | None = None,
    stateless_http: bool = False,
    language: str = text_language.ENGLISH,
    oauth_resource_metadata_url: str | None = None,
    oauth_public_paths: tuple[str, ...] | None = None,
) -> None:
    mcp = _build_mcp()
    from windows_mcp.tree import host_process

    # Only a stdio server is started by its client: the client's windows are kept out of
    # UI Automation by default there, and nowhere else (#383).
    host_process.set_transport(transport)
    if _control_notifier is not None:
        # stdio has one session until process exit; stateless HTTP has no
        # durable session to which a later ownership event can be pushed.
        _control_notifier.ttl = float("inf") if transport == "stdio" else 60.0
        _control_notifier.push_enabled = not (transport == "streamable-http" and stateless_http)
    if explicit_tools or exclude_tools:
        _apply_tool_filter(mcp, explicit_tools, exclude_tools)
    # The on-screen prompts follow the same setting, and the consent dialog runs
    # in another process, so it is told the tag through its command line.
    text_language.set_gui_tag(language)
    # English is what the code registers, so only another language changes anything.
    text = text_language.text_for(language)
    if text is not None:
        asyncio.run(text_language.apply(mcp, text))
    match transport:
        case Transport.STDIO.value:
            mcp.run(transport=Transport.STDIO.value, show_banner=False)
        case Transport.SSE.value | Transport.STREAMABLE_HTTP.value:
            uvicorn_config: dict = {}
            if ssl_certfile and ssl_keyfile:
                uvicorn_config["ssl_certfile"] = ssl_certfile
                uvicorn_config["ssl_keyfile"] = ssl_keyfile
            mcp.run(
                transport=transport,
                host=host,
                port=port,
                show_banner=False,
                middleware=_http_middleware(
                    auth_key=auth_key,
                    ip_allowlist=ip_allowlist,
                    oauth_validator=oauth_validator,
                    cors_origins=cors_origins,
                    allowed_hosts=allowed_hosts,
                    oauth_resource_metadata_url=oauth_resource_metadata_url,
                    oauth_public_paths=oauth_public_paths,
                ),
                # On localhost FastMCP checks Host and Origin itself, before the middleware
                # above, so it needs the same lists. No host list means no Host check.
                allowed_hosts=allowed_hosts or ["*"],
                allowed_origins=cors_origins,
                uvicorn_config=uvicorn_config or None,
                stateless_http=stateless_http,
            )
        case _:
            raise ValueError(f"Invalid transport: {transport}")


@click.group(cls=_LegacyAwareGroup, no_args_is_help=False)
def main():
    """Windows-MCP: MCP server for Windows desktop automation."""


@main.command()
@click.pass_context
@click.option(
    "--transport",
    help="The transport layer used by the MCP server.",
    type=click.Choice(
        [Transport.STDIO.value, Transport.SSE.value, Transport.STREAMABLE_HTTP.value]
    ),
    default="stdio",
)
@click.option(
    "--host",
    help="Host to bind the SSE/Streamable HTTP server.",
    default="localhost",
    type=str,
    show_default=True,
)
@click.option(
    "--port",
    help="Port to bind the SSE/Streamable HTTP server.",
    default=8000,
    type=int,
    show_default=True,
)
@click.option(
    "--debug",
    help="Enable debug mode to provide verbose logging for troubleshooting.",
    is_flag=True,
    default=False,
    show_default=True,
)
@click.option(
    "--config",
    help="Path to windows-mcp config file (default: ~/.windows-mcp/config.toml).",
    default=None,
    type=click.Path(dir_okay=False),
    show_default=False,
)
@click.option(
    "--auth-key",
    help="Bearer token required on all HTTP requests. Can also be set via WINDOWS_MCP_AUTH_KEY.",
    default=None,
    envvar="WINDOWS_MCP_AUTH_KEY",
    type=str,
    show_default=False,
)
@click.option(
    "--allow-insecure-remote",
    help="Allow binding to non-loopback addresses without authentication (not recommended).",
    is_flag=True,
    default=False,
    show_default=True,
)
@click.option(
    "--ip-allowlist",
    help="Comma-separated list of allowed client IPs or CIDR ranges (e.g. '10.0.0.0/8,192.168.1.5'). IPv4 and IPv6 supported.",
    default=None,
    envvar="WINDOWS_MCP_IP_ALLOWLIST",
    type=str,
    show_default=False,
)
@click.option(
    "--tools",
    help="Comma-separated explicit list of tools to enable (e.g. 'Screenshot,Click,Snapshot'). Overrides --exclude-tools.",
    default=None,
    envvar="WINDOWS_MCP_TOOLS",
    type=str,
    show_default=False,
)
@click.option(
    "--exclude-tools",
    help="Comma-separated list of tools to remove from the active set (e.g. 'PowerShell,Registry').",
    default=None,
    envvar="WINDOWS_MCP_EXCLUDE_TOOLS",
    type=str,
    show_default=False,
)
@click.option(
    "--cors-origins",
    help="Comma-separated list of allowed CORS origins (e.g. 'https://my-client.example.com'). Defaults to none — no CORS headers are emitted, so browsers block cross-origin requests via Same-Origin Policy.",
    default=None,
    envvar="WINDOWS_MCP_CORS_ORIGINS",
    type=str,
    show_default=False,
)
@click.option(
    "--ssl-certfile",
    help="Path to TLS certificate file (.pem) for HTTPS. Requires --ssl-keyfile.",
    default=None,
    envvar="WINDOWS_MCP_SSL_CERTFILE",
    type=str,
    show_default=False,
)
@click.option(
    "--ssl-keyfile",
    help="Path to TLS private key file (.pem) for HTTPS. Requires --ssl-certfile.",
    default=None,
    envvar="WINDOWS_MCP_SSL_KEYFILE",
    type=str,
    show_default=False,
)
@click.option(
    "--oauth-client-id",
    help="OAuth client ID (pre-provisioned confidential client). Requires --oauth-client-secret.",
    default=None,
    envvar="WINDOWS_MCP_OAUTH_CLIENT_ID",
    type=str,
    show_default=False,
)
@click.option(
    "--oauth-client-secret",
    help="OAuth client secret. Requires --oauth-client-id.",
    default=None,
    envvar="WINDOWS_MCP_OAUTH_CLIENT_SECRET",
    type=str,
    show_default=False,
)
@click.option(
    "--oauth-public-url",
    help="Public HTTPS base URL for OAuth discovery (HTTP only for loopback).",
    default=None,
    cls=_OAuthOption,
    envvar="WINDOWS_MCP_OAUTH_PUBLIC_URL",
    type=str,
    show_default=False,
)
@click.option(
    "--oauth-allowed-redirect-uris",
    help="Additional exact HTTPS callbacks, comma-separated. Empty clears extras, keeping loopback.",
    default=None,
    cls=_OAuthOption,
    envvar="WINDOWS_MCP_OAUTH_ALLOWED_REDIRECT_URIS",
    type=str,
    show_default=False,
)
@click.option(
    "--stateless-http",
    help="Run the streamable-http transport in stateless mode (no Mcp-Session-Id header). Lets reconnecting clients survive a server restart without re-handshaking, and removes the per-connection state that prevents horizontal scaling. Has no effect on stdio/sse transports.",
    is_flag=True,
    default=False,
    envvar="WINDOWS_MCP_STATELESS_HTTP",
    show_default=True,
)
@click.option(
    "--control/--no-control",
    default=True,
    envvar="WINDOWS_MCP_CONTROL",
    show_default=True,
    help="Enable desktop ownership, input protection and control indicator. Restart required.",
)
@click.option(
    "--control-idle-timeout",
    type=float,
    default=10.0,
    show_default=True,
    envvar="WINDOWS_MCP_CONTROL_IDLE_TIMEOUT",
    callback=_control_timeout_option,
    help="Positive finite user idle wait in seconds before control resumes. Restart required.",
)
@click.option(
    "--control-policy",
    type=click.Choice(["relaxed", "balanced", "strict"]),
    default="relaxed",
    envvar="WINDOWS_MCP_CONTROL_POLICY",
    show_default=True,
    help="Desktop gate: relaxed (direct actions), balanced (also possible interference), strict (all tools). Restart required.",
)
@click.option(
    "--language",
    default="en",
    show_default=True,
    envvar="WINDOWS_MCP_LANGUAGE",
    callback=_language_option,
    help='Language of the tool descriptions, server instructions and on-screen prompts: "en" keeps English, "auto" follows the Windows display language, or a tag such as "zh-CN". Missing translations fall back to English. Restart required.',
)
@click.option(
    "--show-permissions",
    is_flag=True,
    default=False,
    help="Print the tools, desktop control, telemetry and authentication status these settings give, then exit without starting the server.",
)
def serve(
    ctx,
    transport,
    host,
    port,
    debug,
    config,
    auth_key,
    allow_insecure_remote,
    ip_allowlist,
    tools,
    exclude_tools,
    cors_origins,
    ssl_certfile,
    ssl_keyfile,
    oauth_client_id,
    oauth_client_secret,
    oauth_public_url,
    oauth_allowed_redirect_uris,
    stateless_http,
    control,
    control_idle_timeout,
    control_policy,
    language,
    show_permissions,
):
    global _control_config
    if not show_permissions:  # The preview starts no server loop.
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        install_selfpipe_guard()
        if transport == Transport.STDIO.value:
            os.environ.setdefault("NO_COLOR", "1")
    if not show_permissions and (debug or is_debug()):
        enable_debug()
        # fastmcp and uvicorn set up only their own loggers. With no handler on the
        # root logger, Python prints WARNING and above only. basicConfig() adds one
        # on stderr (stdout carries the stdio protocol) unless root already has one.
        logging.basicConfig()
        logging.getLogger().setLevel(logging.DEBUG)
        for name in ["uvicorn", "uvicorn.error", "uvicorn.access", "fastmcp"]:
            logging.getLogger(name).setLevel(logging.DEBUG)

    # Load config file and merge with CLI flags (CLI wins)
    config_path = discover_config_path(config)
    try:
        cfg = load_config(config_path)
    except (FileNotFoundError, ValueError) as exc:
        raise click.ClickException(str(exc))
    cfg.control.policy = _choose_value(
        ctx, "control_policy", control_policy, cfg.control.policy, "relaxed"
    )
    cfg.control.enabled = _choose_value(ctx, "control", control, cfg.control.enabled, True)
    cfg.control.idle_timeout_seconds = _choose_value(
        ctx, "control_idle_timeout", control_idle_timeout, cfg.control.idle_timeout_seconds, 10.0
    )

    language_tag = text_language.resolve(
        _choose_value(ctx, "language", language, cfg.server.language, "en")
    )
    transport = _choose_value(ctx, "transport", transport, cfg.server.transport, "stdio")
    host = _choose_value(ctx, "host", host, cfg.server.host, "localhost")
    port = int(_choose_value(ctx, "port", port, cfg.server.port, 8000))
    auth_key = _choose_value(ctx, "auth_key", auth_key, cfg.server.auth_key, None)
    stateless_http = bool(
        _choose_value(ctx, "stateless_http", stateless_http, cfg.server.stateless_http, False)
    )
    allow_insecure_remote = bool(
        _choose_value(
            ctx,
            "allow_insecure_remote",
            allow_insecure_remote,
            cfg.server.allow_insecure_remote,
            False,
        )
    )
    ssl_certfile = _choose_value(ctx, "ssl_certfile", ssl_certfile, cfg.server.ssl_certfile, None)
    ssl_keyfile = _choose_value(ctx, "ssl_keyfile", ssl_keyfile, cfg.server.ssl_keyfile, None)
    oauth_client_id = _choose_value(
        ctx, "oauth_client_id", oauth_client_id, cfg.security.oauth_client_id, None
    )
    oauth_client_secret = _choose_value(
        ctx, "oauth_client_secret", oauth_client_secret, cfg.security.oauth_client_secret, None
    )
    raw_oauth_public_url = _choose_value(
        ctx, "oauth_public_url", oauth_public_url, cfg.security.oauth_public_url, None
    )
    cli_oauth_redirect_uris = cfg.security.oauth_allowed_redirect_uris
    if oauth_allowed_redirect_uris is not None:
        cli_oauth_redirect_uris = (
            oauth_allowed_redirect_uris.split(",") if oauth_allowed_redirect_uris else []
        )

    cli_tools = [t.strip() for t in tools.split(",") if t.strip()] if tools else []
    cli_exclude = (
        [t.strip() for t in exclude_tools.split(",") if t.strip()]
        if _param_explicit(ctx, "exclude_tools") and exclude_tools
        else list(cfg.tools.exclude)
    )
    cli_allowlist = (
        [e.strip() for e in ip_allowlist.split(",")]
        if ip_allowlist and _param_explicit(ctx, "ip_allowlist")
        else cfg.security.ip_allowlist
    )
    cli_cors = (
        [o.strip() for o in cors_origins.split(",") if o.strip()]
        if cors_origins and _param_explicit(ctx, "cors_origins")
        else list(cfg.security.cors_origins)
    )

    if bool(ssl_certfile) != bool(ssl_keyfile):
        raise click.ClickException("--ssl-certfile and --ssl-keyfile must be provided together.")

    # Check the effective values after explicit clears have overridden TOML.
    configured_oauth = transport != Transport.STDIO.value and any(
        (oauth_client_id, oauth_client_secret, raw_oauth_public_url, cli_oauth_redirect_uris)
    )
    if configured_oauth and not (
        (oauth_client_id or "").strip() and (oauth_client_secret or "").strip()
    ):
        raise click.ClickException(
            "OAuth requires both --oauth-client-id and --oauth-client-secret."
        )

    parsed_allowlist = None
    if cli_allowlist:
        try:
            parsed_allowlist = parse_ip_allowlist(cli_allowlist)
        except ValueError as exc:
            raise click.ClickException(f"Invalid ip_allowlist: {exc}")

    parsed_oauth_public_url = None
    if configured_oauth and raw_oauth_public_url is not None:
        try:
            parsed_oauth_public_url = validate_oauth_public_url(raw_oauth_public_url)
        except ValueError as exc:
            raise click.ClickException(f"Invalid --oauth-public-url: {exc}")

    parsed_oauth_redirect_uris: list[str] = []
    if configured_oauth and cli_oauth_redirect_uris:
        try:
            parsed_oauth_redirect_uris = parse_oauth_redirect_uris(cli_oauth_redirect_uris)
            if not parsed_oauth_redirect_uris:
                raise ValueError("expected at least one redirect URI")
        except ValueError as exc:
            raise click.ClickException(f"Invalid --oauth-allowed-redirect-uris: {exc}")

    if (
        transport != Transport.STDIO.value
        and not is_loopback_host(host)
        and not auth_key
        and not configured_oauth
        and not allow_insecure_remote
    ):
        raise click.ClickException(
            f"Refusing to bind HTTP transport to '{host}' without authentication.\n"
            "  Use --auth-key <token> or --oauth-client-id/--oauth-client-secret.\n"
            "  Or pass --allow-insecure-remote to explicitly allow unauthenticated access (not recommended)."
        )

    if (auth_key or cli_allowlist) and transport == Transport.STDIO.value:
        logger.warning("--auth-key / --ip-allowlist have no effect on stdio transport")

    # DNS rebinding protection: validate Host header against the bind address.
    # Applied automatically for loopback binds; skipped for 0.0.0.0/:: (too broad)
    # and when allow_insecure_remote is set.
    if transport != Transport.STDIO.value and not allow_insecure_remote:
        host_header = _client_host(host)
        if is_loopback_host(host):
            computed_allowed_hosts: list[str] | None = ["localhost", "127.0.0.1", "[::1]"]
            if host_header.lower() not in computed_allowed_hosts:
                computed_allowed_hosts.append(host_header)
        elif host not in ("0.0.0.0", "::", ""):
            computed_allowed_hosts = [host_header]
        else:
            computed_allowed_hosts = None
    else:
        computed_allowed_hosts = None

    if configured_oauth and parsed_oauth_public_url and computed_allowed_hosts is not None:
        public_host = oauth_public_url_host(parsed_oauth_public_url)
        if public_host and public_host not in computed_allowed_hosts:
            computed_allowed_hosts.append(public_host)

    # Validate the configured resource path before previewing or creating OAuth routes.
    resource_path = None
    oauth_resource_metadata_url = None
    if configured_oauth and parsed_oauth_public_url:
        resource_path = (
            fastmcp_settings.streamable_http_path
            if transport == Transport.STREAMABLE_HTTP.value
            else fastmcp_settings.sse_path
        )
        try:
            oauth_resource_metadata_url = build_protected_resource_metadata_url(
                parsed_oauth_public_url, resource_path
            )
        except ValueError as exc:
            raise click.ClickException(f"Invalid OAuth transport path: {exc}") from None

    if show_permissions:
        report = _permissions_report(
            control=cfg.control,
            transport=transport,
            loopback=is_loopback_host(host),
            ip_allowlist=bool(parsed_allowlist),
            auth_key=bool(auth_key),
            oauth=configured_oauth,
            explicit_tools=cli_tools or None,
            exclude_tools=cli_exclude or None,
        )
        click.echo(asyncio.run(report))
        return

    _control_config = cfg.control
    # Set up OAuth routes if configured (HTTP transports only)
    oauth_validator = None
    oauth_public_paths = None
    if configured_oauth:
        mcp = _build_mcp()
        oauth_store = OAuthStore()
        scheme = "https" if (ssl_certfile and ssl_keyfile) else "http"
        issuer = parsed_oauth_public_url or f"{scheme}://{_client_host(host)}:{port}"
        routes = build_oauth_routes(
            store=oauth_store,
            issuer=issuer,
            configured_client_id=oauth_client_id,
            configured_client_secret=oauth_client_secret,
            allowed_redirect_uris=parsed_oauth_redirect_uris,
            resource_path=resource_path,
        )
        for path, (handler, methods) in routes.items():
            mcp.custom_route(path, methods=methods)(handler)
        oauth_public_paths = tuple(routes.keys())
        oauth_validator = lambda tok: validate_oauth_token(oauth_store, tok)  # noqa: E731

    scheme = "https" if ssl_certfile else "http"
    logger.debug(
        "Starting windows-mcp (transport=%s, %s, auth=%s, oauth=%s, ip-allowlist=%s, cors=%s, tools=%s, exclude=%s, language=%s)",
        transport,
        scheme,
        "on" if auth_key else "off",
        "on" if configured_oauth else "off",
        cli_allowlist or "off",
        cli_cors or "off",
        cli_tools or "all",
        cli_exclude or "none",
        language_tag,
    )
    try:
        _run_server(
            transport=transport,
            host=host,
            port=port,
            auth_key=auth_key,
            ip_allowlist=parsed_allowlist,
            explicit_tools=cli_tools or None,
            exclude_tools=cli_exclude or None,
            ssl_certfile=ssl_certfile,
            ssl_keyfile=ssl_keyfile,
            oauth_validator=oauth_validator,
            cors_origins=cli_cors or None,
            allowed_hosts=computed_allowed_hosts,
            stateless_http=stateless_http,
            language=language_tag,
            oauth_resource_metadata_url=oauth_resource_metadata_url,
            oauth_public_paths=oauth_public_paths,
        )
        logger.debug("Server shut down normally")
    except click.ClickException:
        raise
    except Exception:
        logger.error("Server exiting due to unhandled exception", exc_info=True)
        raise


def _client_host(host: str) -> str:
    """Return the URL host for reaching a server bound to ``host`` from this machine.

    A wildcard bind address is not one to connect to (Winsock rejects 0.0.0.0 with
    WinError 10049), so use the loopback address of the same family, one of the
    names ``_gen_tls`` asks mkcert for. IPv6 literals need brackets in a URL; an
    address that already has them is kept as it is.
    """
    if host in ("0.0.0.0", ""):
        return "127.0.0.1"
    if host == "::":
        return "[::1]"
    return f"[{host}]" if ":" in host and not host.startswith("[") else host


def _gen_tls(host: str, cert_path, key_path) -> None:
    """Generate a TLS cert/key pair, preferring mkcert over openssl."""
    from pathlib import Path

    cert_path = Path(cert_path)
    key_path = Path(key_path)

    mkcert = subprocess.run(["where", "mkcert"], capture_output=True).returncode == 0

    if mkcert:
        click.echo("mkcert detected — generating a locally-trusted certificate...")
        install = subprocess.run(["mkcert", "-install"], capture_output=True, text=True)
        if install.returncode != 0:
            raise click.ClickException(f"mkcert -install failed:\n{install.stderr.strip()}")

        sans = [host] if host not in ("0.0.0.0", "::", "") else ["localhost", "127.0.0.1", "::1"]
        result = subprocess.run(
            [
                "mkcert",
                "-cert-file",
                str(cert_path),
                "-key-file",
                str(key_path),
                *sans,
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise click.ClickException(f"mkcert failed:\n{result.stderr.strip()}")
        click.echo("  Certificate is automatically trusted by Windows.")
    else:
        click.echo("mkcert not found — falling back to openssl (self-signed)...")
        click.echo("  Tip: winget install FiloSottile.mkcert  for auto-trusted certs next time.")
        result = subprocess.run(
            [
                "openssl",
                "req",
                "-x509",
                "-newkey",
                "rsa:4096",
                "-keyout",
                str(key_path),
                "-out",
                str(cert_path),
                "-days",
                "365",
                "-nodes",
                "-subj",
                f"/CN={host or 'windows-mcp'}",
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise click.ClickException(f"openssl failed:\n{result.stderr.strip()}")
        click.echo("  To make Windows trust this cert, run in an elevated PowerShell:")
        click.echo(
            f'    Import-Certificate -FilePath "{cert_path}" -CertStoreLocation Cert:\\LocalMachine\\Root'
        )

    click.echo(f"  cert → {cert_path}")
    click.echo(f"  key  → {key_path}")


_TASK_NAME = "windows-mcp-server"
_START_SCRIPT_PATH = CONFIG_DIR / "start-server.cmd"

#: Seconds to wait for the background server to exit after it was ended.
_STOP_TIMEOUT = 5.0


def _resolve_program() -> list[str]:
    """Return the argv prefix to invoke `windows-mcp serve` from Task Scheduler.

    Uses the running interpreter so the wrapper always targets this exact
    installation, regardless of what (if anything) is on PATH.
    """
    return [sys.executable, "-m", "windows_mcp"]


def _build_start_script(program_args: list[str]) -> str:
    log_out = CONFIG_DIR / "server.log"
    log_err = CONFIG_DIR / "server.error.log"
    command = subprocess.list2cmdline(program_args)
    # The file is written as UTF-8, but cmd.exe decodes each line with the console code page.
    # Switch to UTF-8 first, since the paths below can contain a non-ASCII profile folder name.
    return f'@echo off\nchcp 65001 >nul\nsetlocal\n{command} 1>>"{log_out}" 2>>"{log_err}"\n'


def _run_console_tool(args: list[str]) -> subprocess.CompletedProcess:
    """Run a Windows console tool and capture its output as text.

    schtasks and PowerShell write in the console code page (GBK on a zh-CN system),
    not in UTF-8 or the locale encoding text=True would use. Decoding with the wrong
    codec raises UnicodeDecodeError in subprocess's reader thread, which prints a
    traceback and drops the output. Decode with the OEM code page instead, and replace
    anything that still does not fit rather than failing.
    """
    return subprocess.run(args, capture_output=True, encoding="oem", errors="replace")


def _schtasks(*args: str) -> subprocess.CompletedProcess:
    return _run_console_tool(["schtasks", *args])


def _headless_task_argument(script_path: str) -> str:
    """Return the conhost argument string that runs ``script_path`` without a visible window."""
    return f'--headless cmd.exe /c "{script_path}"'


def _server_processes(parent: psutil.Process) -> list[psutil.Process]:
    """Return the server among the children of ``parent``, with the launchers in between.

    uvx, windows-mcp.exe and the python.exe of a virtual environment each run the next program
    with the same arguments at the end. A program that the server opened has others. Processes
    that can't be read, such as an elevated program or one that just ended, are skipped.
    """
    try:
        arguments = parent.cmdline()[1:]
        children = parent.children()
    except psutil.Error:
        return []
    found: list[psutil.Process] = []
    for child in children:
        try:
            child_arguments = child.cmdline()[1:]
        except psutil.Error:
            continue
        shared = min(len(arguments), len(child_arguments))
        if shared > 1 and arguments[-shared:] == child_arguments[-shared:]:
            found += [child, *_server_processes(child)]
    return found


def _find_background_server() -> list[psutil.Process]:
    """Return the processes of the server that the scheduled task started.

    ``schtasks /End`` only ends the program that the task runs: conhost.exe, or in older
    versions the cmd.exe of the start script. The server keeps running and keeps its port.
    Call this before /End, since the server is found through that cmd.exe.
    """
    command = f"/c {_START_SCRIPT_PATH}".casefold()
    processes: list[psutil.Process] = []
    for process in psutil.process_iter():
        try:
            if process.name().casefold() != "cmd.exe":
                continue
            # Older versions ran the script directly, which Windows quotes twice.
            if " ".join(process.cmdline()[1:]).replace('"', "").casefold() != command:
                continue
            processes.append(process)
            for server in process.children():
                processes += [server, *_server_processes(server)]
        except psutil.Error:
            continue
    return processes


def _stop_processes(processes: list[psutil.Process]) -> bool:
    """End ``processes``, and return True if there were any and all of them are gone."""
    for process in processes:
        try:
            process.kill()
        except psutil.Error:
            continue
    _, alive = psutil.wait_procs(processes, timeout=_STOP_TIMEOUT)
    if alive:
        pids = ", ".join(str(process.pid) for process in alive)
        click.echo(f"Could not stop the running server (PID {pids}).", err=True)
    return bool(processes) and not alive


def _register_task_powershell(task_name: str, script_path: str) -> subprocess.CompletedProcess:
    """Register an ONLOGON scheduled task via PowerShell at RunLevel Limited.

    Unlike `schtasks /Create /SC ONLOGON`, Register-ScheduledTask with
    -RunLevel Limited does not require an elevated shell.

    The .cmd wrapper is started through ``conhost.exe --headless`` so the long-running
    server gets a hidden console. Executing the .cmd directly allocates a visible
    console (a Windows Terminal window on Windows 11) that stays open for the whole
    session, and closing it kills the server.

    Without an ExecutionTimeLimit of zero, Task Scheduler ends the task after 72 hours, while
    the server keeps running without it.
    """
    from windows_mcp.powershell.utils import ps_quote

    # The script is in the profile folder, whose name can have an apostrophe (O'Brien).
    ps = (
        f"$action  = New-ScheduledTaskAction -Execute 'conhost.exe'"
        f" -Argument {ps_quote(_headless_task_argument(script_path))};"
        f"$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME;"
        f"$set     = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries"
        f" -ExecutionTimeLimit ([TimeSpan]::Zero);"
        f"Register-ScheduledTask -TaskName '{task_name}' -Action $action"
        f" -Trigger $trigger -Settings $set -RunLevel Limited -Force"
    )
    return _run_console_tool(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps])


@main.command()
@click.option(
    "--transport",
    type=click.Choice(["sse", "streamable-http"]),
    default="streamable-http",
    show_default=True,
    help="Transport for the background server (stdio not supported as a service).",
)
@click.option("--host", default="127.0.0.1", show_default=True, help="Host to bind.")
@click.option("--port", default=8000, show_default=True, type=int, help="Port to bind.")
@click.option("--force", is_flag=True, help="Reinstall even if already installed.")
def install(transport: str, host: str, port: int, force: bool) -> None:
    """Install windows-mcp as a scheduled task that starts at login."""
    query = _schtasks("/Query", "/TN", _TASK_NAME)
    if query.returncode == 0 and not force:
        click.echo(f"Scheduled task '{_TASK_NAME}' is already installed.")
        click.echo("Use --force to reinstall.")
        return

    # Deleting a task does not stop its program, and the old server would keep the port. Stop
    # it before the start script changes, since cmd.exe reads a batch file while it runs.
    old_server = _find_background_server()
    _schtasks("/End", "/TN", _TASK_NAME)
    _stop_processes(old_server)

    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    exe = _resolve_program()
    args = exe + ["serve", "--transport", transport, "--host", host, "--port", str(port)]
    _START_SCRIPT_PATH.write_text(_build_start_script(args), encoding="utf-8")

    # Remove any existing task first when forcing a reinstall.
    _schtasks("/Delete", "/TN", _TASK_NAME, "/F")

    result = _register_task_powershell(_TASK_NAME, str(_START_SCRIPT_PATH))
    if result.returncode != 0:
        raise click.ClickException(
            f"Register-ScheduledTask failed:\n{result.stderr.strip() or result.stdout.strip()}"
        )

    run_result = _schtasks("/Run", "/TN", _TASK_NAME)
    if run_result.returncode != 0:
        raise click.ClickException(
            f"schtasks /Run failed:\n{run_result.stderr.strip() or run_result.stdout.strip()}"
        )

    click.echo("Scheduled task installed — server is starting now.")
    click.echo(f"  Task      : {_TASK_NAME}")
    click.echo(f"  Transport : {transport}")
    click.echo(f"  Address   : {host}:{port}")
    click.echo(f"  Logs      : {CONFIG_DIR / 'server.log'}")
    click.echo("\nThe server will restart automatically at every login.")
    click.echo("Run `windows-mcp uninstall` to remove it.")


@main.command()
def uninstall() -> None:
    """Remove the windows-mcp scheduled task and stop the background server."""
    server = _find_background_server()
    _schtasks("/End", "/TN", _TASK_NAME)
    delete_result = _schtasks("/Delete", "/TN", _TASK_NAME, "/F")
    # Before the script is removed, since cmd.exe can have it open.
    stopped = _stop_processes(server)
    script_existed = _START_SCRIPT_PATH.exists()
    script_error = None
    try:
        _START_SCRIPT_PATH.unlink(missing_ok=True)
    except OSError as error:
        script_error = error

    # Print last, because this command may itself run in the server's PowerShell tool, and then
    # it can't print anything more once the server is gone.
    if stopped:
        click.echo("Stopped the running server.")
    if delete_result.returncode == 0:
        click.echo(f"Removed scheduled task '{_TASK_NAME}'.")
    else:
        click.echo("No scheduled task found.")
    if script_error:
        click.echo(f"Could not remove {_START_SCRIPT_PATH}: {script_error.strerror}", err=True)
    elif script_existed:
        click.echo(f"Removed {_START_SCRIPT_PATH}")

    click.echo("windows-mcp will no longer start at login.")


@main.command()
@click.option(
    "--transport",
    type=click.Choice(["stdio", "sse", "streamable-http"]),
    default="sse",
    show_default=True,
    help="Transport mode to configure. Saves the choice to config.toml.",
)
@click.option(
    "--host",
    default="0.0.0.0",
    show_default=True,
    help="Host to bind the server to.",
)
@click.option(
    "--port",
    default=8000,
    show_default=True,
    type=int,
    help="Port to bind the server to.",
)
@click.option("--with-tls", is_flag=True, help="Generate a self-signed TLS certificate and key.")
@click.option("--force", is_flag=True, help="Overwrite existing credentials without prompting.")
def auth(transport: str, host: str, port: int, with_tls: bool, force: bool) -> None:
    """Generate an auth key (and optionally TLS certs) and save to ~/.windows-mcp/config.toml."""
    config_path = CONFIG_FILE

    cfg = load_config(config_path) if config_path.exists() else WindowsMCPConfig()

    if cfg.server.auth_key and not force:
        click.echo(f"Auth key already set in {config_path}. Use --force to regenerate.")
        return

    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    new_key = secrets.token_urlsafe(32)
    cfg.server.auth_key = new_key
    cfg.server.transport = transport
    cfg.server.host = host
    cfg.server.port = port
    click.echo(f"Generated auth key: {new_key}")

    if with_tls:
        if transport == "stdio":
            raise click.ClickException("TLS has no effect on stdio transport.")
        cert_path = CONFIG_DIR / "cert.pem"
        key_path = CONFIG_DIR / "key.pem"
        _gen_tls(host, cert_path, key_path)
        cfg.server.ssl_certfile = str(cert_path)
        cfg.server.ssl_keyfile = str(key_path)

    write_config(cfg, config_path)
    click.echo(f"\nSaved to {config_path}")

    if transport == "stdio":
        _echo_section("Claude Desktop config (stdio)")
        click.echo(
            """\
{
  "mcpServers": {
    "windows-mcp": {
      "command": "uvx",
      "args": ["windows-mcp", "serve"]
    }
  }
}"""
        )
        return

    # The config keeps the certificate of an earlier --with-tls, so serve still uses it.
    scheme = "https" if cfg.server.ssl_certfile and cfg.server.ssl_keyfile else "http"
    url_host = _client_host(host)
    mcp_url = f"{scheme}://{url_host}:{port}/mcp/"
    sse_url = f"{scheme}://{url_host}:{port}/sse"

    _echo_section("Start the server")
    click.echo("  windows-mcp serve")

    if transport == "sse":
        _echo_section("Claude Desktop config (SSE)")
        click.echo(
            f"""\
{{
  "mcpServers": {{
    "windows-mcp": {{
      "type": "sse",
      "url": "{sse_url}",
      "headers": {{ "Authorization": "Bearer {new_key}" }}
    }}
  }}
}}"""
        )
    else:
        _echo_section("Claude Desktop config (Streamable HTTP)")
        click.echo(
            f"""\
{{
  "mcpServers": {{
    "windows-mcp": {{
      "type": "http",
      "url": "{mcp_url}",
      "headers": {{ "Authorization": "Bearer {new_key}" }}
    }}
  }}
}}"""
        )


if __name__ == "__main__":
    main()
