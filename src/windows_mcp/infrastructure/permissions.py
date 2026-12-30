"""Plain-text preview of what a `serve` configuration exposes (`serve --show-permissions`)."""

from collections.abc import Mapping, Sequence

from windows_mcp.infrastructure.config import ControlConfig


def _on_off(value: bool) -> str:
    return "on" if value else "off"


def _tool_lines(name: str, modes: Sequence[str], control: ControlConfig) -> list[str]:
    """Describe one tool, with one line per ownership requirement among its modes."""
    # Imported here because the tools package itself imports infrastructure.
    from windows_mcp.tools.control_policy import requires_control

    groups: dict[bool, list[str]] = {}
    for mode in modes or [""]:
        arguments = {"mode": mode} if mode else None
        # With control off the gate lets every call through, whatever the policy says.
        required = control.enabled and requires_control(control.policy, name, arguments)
        groups.setdefault(required, []).append(mode)
    lines = []
    for required, group in groups.items():
        suffix = f" [{', '.join(group)}]" if modes else ""
        status = "ownership required" if required else "ownership not required"
        lines.append(f"  {name}{suffix}: {status}")
    return lines


def _control_lines(control: ControlConfig) -> list[str]:
    if not control.enabled:
        return [
            "Desktop control: off (no ownership, idle wait or consent prompt)",
            f"Control policy: {control.policy} (not applied)",
        ]
    lines = [
        "Desktop control: on",
        f"Control policy: {control.policy}",
    ]
    idle = f"Idle wait: {control.idle_timeout_seconds} s"
    if control.consent_countdown_seconds <= 0:
        return [*lines, f"{idle} after user input", "Consent prompt: off"]
    return [
        *lines,
        f"{idle} after you take back control or dismiss the prompt with input",
        f"Consent prompt: on, {control.consent_countdown_seconds} s countdown",
        "  Consent lasts until you take the desktop back. If you leave the prompt",
        "  unanswered and provide no input, control starts when the countdown ends.",
    ]


def format_permissions(
    enabled: Mapping[str, Sequence[str]],
    disabled: Sequence[str],
    control: ControlConfig,
    *,
    transport: str,
    loopback: bool,
    ip_allowlist: bool,
    auth_key: bool,
    oauth: bool,
    telemetry: bool,
    audit: bool,
) -> str:
    """Build the report. It takes flags, not values, so that no secret or path can reach it.

    Args:
        enabled: Modes of each enabled tool by tool name, empty for a tool without modes.
        disabled: Names of the tools the configuration removes.
        control: Effective desktop control settings.
        transport: Effective transport name.
        loopback: Whether the HTTP bind is local only.
        ip_allowlist: Whether HTTP requests are filtered by client address.
        auth_key: Whether a bearer key is configured.
        oauth: Whether OAuth is configured.
        telemetry: Whether telemetry would be sent.
        audit: Whether tool calls would be written to the audit log.
    """
    lines = [
        "Windows-MCP permissions preview (server not started)",
        "",
        f"Transport: {transport}",
    ]
    if transport == "stdio":
        lines.append("Authentication: not used by stdio")
    else:
        lines += [
            f"HTTP bind: {'loopback' if loopback else 'non-loopback'}",
            f"IP allowlist: {_on_off(ip_allowlist)}",
            f"Authentication: bearer key {_on_off(auth_key)}, OAuth {_on_off(oauth)}",
        ]
        if not (loopback or auth_key or oauth):
            lines.append("WARNING: Non-loopback HTTP access without authentication.")
    lines += [
        f"Telemetry: {_on_off(telemetry)}",
        f"Audit log: {_on_off(audit)}",
        "",
        *_control_lines(control),
        "",
        "Clients can call every enabled tool. Desktop ownership determines when",
        "a call must wait for control. Operations marked 'ownership not required'",
        "skip the idle wait and consent prompt, even if they change the system.",
        "",
        f"Enabled tools ({len(enabled)}):",
    ]
    for name in sorted(enabled):
        lines += _tool_lines(name, enabled[name], control)
    lines += ["", f"Disabled tools ({len(disabled)}):"]
    lines += [f"  {name}" for name in disabled] or ["  none"]
    return "\n".join(lines)
