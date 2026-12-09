---
name: windows-mcp-troubleshooting
description: >
  Troubleshoot Windows-MCP: MCP startup timeouts, uvx path issues, Screenshot
  vs Snapshot latency, desktop control USER_CONTROL/CONTROL_DENIED, cursor
  positioning failures, UI tree truncation, telemetry, WatchDog, language, and
  HTTP auth/TLS problems.
---

# Windows-MCP troubleshooting

## MCP client never connects / startup timeout

- First `uvx windows-mcp serve` downloads dependencies; cold starts can exceed short client timeouts.
- Claude Code: default MCP start wait is 30s (`MCP_TIMEOUT`). Preinstall with `uv tool install windows-mcp` and register `windows-mcp.exe serve`, or raise timeout (for example `$env:MCP_TIMEOUT = "120000"; claude`).
- Codex: set `startup_timeout_sec=60` on the `windows-mcp` MCP server entry (README default recommendation); Codex's default wait is shorter.
- On Windows "Connection closed", point the client at the full `uvx.exe` path (`where uvx`).
- WSL Claude Code cannot host the server inside Linux: bridge with `powershell.exe` running Windows `uvx.exe … windows-mcp serve` (see README).

## Serve / CLI mistakes

- Flags like `--transport` belong on `windows-mcp serve …`. Passing them to the top-level command errors with a hint to use `serve`.
- Invalid `~/.windows-mcp/config.toml` fails at load (`FileNotFoundError` / `ValueError` surfaced as Click errors).
- HTTP without auth on non-loopback hosts is blocked unless configured securely or `--allow-insecure-remote` is used as documented.

## Screenshot / Snapshot performance and size

- Prefer `Screenshot` when you do not need element labels.
- Use `region` or `display` to shrink captures; `region` overrides `display`.
- Cap/scale: `WINDOWS_MCP_SCREENSHOT_SCALE` (`0.1`–`1.0`, default `1.0`); image cap `WINDOWS_MCP_MAX_IMAGE_SIZE` (default `1920x1080`, or `none`).
- Backend issues: try `WINDOWS_MCP_SCREENSHOT_BACKEND=pillow` (default `auto`: DXGI → MSS → Pillow).
- Huge trees: lower `WINDOWS_MCP_MAX_TREE_ELEMENTS` (default `500`); truncated trees note that in output.
- Timing logs: `WINDOWS_MCP_PROFILE_SNAPSHOT=1` (or `true`/`yes`/`on`).
- Flash overlay distracting captures: `WINDOWS_MCP_DISABLE_FLASH=1`.

## Desktop control messages

- `USER_CONTROL` / consent Deny → `CONTROL_DENIED`: user owns the desktop or denied the amber consent dialog. Wait for `idle_timeout_seconds` of user idle (default `10.0`), or ask the user to Allow. Query `ControlStatus` for `state`, `wait_seconds`, policy.
- Unexpected gating: check `[control]` / `--control-policy` (`relaxed`/`balanced`/`strict`) / `WINDOWS_MCP_CONTROL*`. Settings apply only after restart.
- Need ungated automation in a trusted VM: `windows-mcp serve --no-control`.
- Takeover hotkey: `Ctrl+Alt+Shift+Backspace`. Substantial physical mouse movement also returns control.
- Control is coordination, not a kill-switch: in-flight `PowerShell` / launches may continue after takeover.

## Click / Type / cursor failures

- `SetCursorPos` failures return errors (not silent success). Common causes: wrong input desktop, elevated target vs non-elevated server. Windows-MCP does not self-elevate.
- `Type` fails if the field readback does not contain the typed text (IME/focus/dialog steal). It will not press Enter in that case. `clear=True` uses Home/Shift+End/Backspace, not Ctrl+A.
- Labels only resolve after `Snapshot`. Coordinates are UIA space (aligned with BoundingRectangle; no DPI mismatch with mouse APIs used by the server).

## Process / UIA flakiness

- Optional WatchDog (`WINDOWS_MCP_WATCHDOG=on`/`1`/`true`/`yes`/`enabled`) only adds focus debug logging today; leave off unless debugging. After repeated COMErrors it rebuilds the UIA client with backoff.
- `WINDOWS_MCP_DEBUG=1`/`true`/`yes`/`on` or `--debug` for verbose logs (stdio also sets `NO_COLOR=1`).

## Language / telemetry

- Wrong tool-description language: set `WINDOWS_MCP_LANGUAGE` / `--language` / `[server] language` to `en`, `auto`, or a tag such as `zh-CN`; restart. Missing translations fall back to English.
- Disable telemetry: `ANONYMIZED_TELEMETRY=false`. Telemetry records tool names/errors only, never arguments or outputs. Empty `POSTHOG_API_KEY` skips PostHog client init.

## Security triage

- Never run with full tool set on production data. Exclude `PowerShell`/`Registry` when unused: `--exclude-tools PowerShell,Registry`.
- Remote: require `--auth-key`, prefer TLS cert/key pair, restrict `--ip-allowlist`, set CORS only for known browser origins.
- Recommended isolation: VM snapshot or Windows Sandbox (`SECURITY.md`).
