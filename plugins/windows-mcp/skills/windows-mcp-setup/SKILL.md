---
name: windows-mcp-setup
description: >
  Install and configure Windows-MCP for AI agents on Windows. Trigger for uvx,
  windows-mcp install/serve, Claude Code/Desktop/Codex MCP config, transports
  stdio/sse/streamable-http, config.toml, env vars, auth, TLS, OAuth, language,
  or desktop control setup.
---

# Windows-MCP setup

Requires **Windows 10/11** and **Python 3.14+**. Package manager: **UV** (`pip install uv` or Astral's install script).

## Run the server

Default transport is **stdio**:

```shell
uvx windows-mcp serve
```

HTTP transports (defaults host `localhost`, port `8000` unless overridden):

```shell
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

CLI entrypoint is the `serve` subcommand (`windows-mcp serve …`). Serve flags belong on `serve`, not the top-level group.

### Run at login

```shell
windows-mcp install
windows-mcp install --transport sse --host 127.0.0.1 --port 8000
windows-mcp uninstall
```

Creates a scheduled task and `~/.windows-mcp/start-server.cmd`.

## Agent MCP config (stdio, as documented)

- Claude Code: `claude mcp add --transport stdio windows-mcp -- uvx windows-mcp serve`
- Codex (`%USERPROFILE%/.codex/config.toml`):

```toml
[mcp_servers.windows-mcp]
command="uvx"
args=["windows-mcp", "serve"]
startup_timeout_sec=60
```

This plugin's `.mcp.json` bundles the same `uvx` + `windows-mcp` + `serve` stdio command.

From source: `uv --directory "<path>" run windows-mcp serve`. On Windows path issues, use the full path to `uvx.exe`. First `uvx` launch can be slow; raise client startup timeouts (Codex `startup_timeout_sec`; Claude Code `MCP_TIMEOUT`) or preinstall with `uv tool install windows-mcp`.

## Config file

Search order: `--config /path/to/config.toml`, then `~/.windows-mcp/config.toml`. CLI flags override the file.

Common tables: `[server]` (`transport`, `host`, `port`, `auth_key`, `ssl_certfile`, `ssl_keyfile`, `language`, …), `[security]` (`ip_allowlist`, `cors_origins`, OAuth client id/secret), `[tools]` (`exclude = ["PowerShell", "Registry"]`), `[control]` (`enabled`, `policy`, `idle_timeout_seconds`, `consent_countdown_seconds`).

## Security flags (remote HTTP)

- Auth: `--auth-key` / `WINDOWS_MCP_AUTH_KEY`
- IP allowlist: `--ip-allowlist` / `WINDOWS_MCP_IP_ALLOWLIST`
- CORS: `--cors-origins` / `WINDOWS_MCP_CORS_ORIGINS` (opt-in; unset means no CORS headers)
- Tool filter: `--tools` / `WINDOWS_MCP_TOOLS`, `--exclude-tools` / `WINDOWS_MCP_EXCLUDE_TOOLS` (`ControlStatus` cannot be excluded)
- TLS: `--ssl-certfile` + `--ssl-keyfile` (or env equivalents)
- OAuth 2.0 + PKCE: `--oauth-client-id` + `--oauth-client-secret` (HTTP transports)
- Stateless streamable HTTP: `--stateless-http` / `WINDOWS_MCP_STATELESS_HTTP`

Binding beyond localhost without auth requires acknowledging insecure remote access (see README `--allow-insecure-remote`).

## Desktop control CLI

Defaults: enabled, policy `relaxed`, idle timeout `10.0` seconds.

```shell
windows-mcp serve --no-control
windows-mcp serve --control --control-idle-timeout 3
windows-mcp serve --control-policy strict
```

Env equivalents: `WINDOWS_MCP_CONTROL`, `WINDOWS_MCP_CONTROL_POLICY`, `WINDOWS_MCP_CONTROL_IDLE_TIMEOUT`. Restart required after changes.

## Notable environment variables

| Variable | Default | Notes |
|---|---|---|
| `WINDOWS_MCP_SCREENSHOT_SCALE` | `1.0` | Range `0.1`–`1.0` |
| `WINDOWS_MCP_SCREENSHOT_BACKEND` | `auto` | `auto`, `dxcam`, `mss`, `pillow` |
| `WINDOWS_MCP_DXCAM_IDLE_SECONDS` | `30` | Idle dxcam camera retention |
| `WINDOWS_MCP_MAX_TREE_ELEMENTS` | `500` | Snapshot/WaitFor tree budget |
| `WINDOWS_MCP_MAX_IMAGE_SIZE` | `1920x1080` | Or `none` to disable cap |
| `WINDOWS_MCP_PROFILE_SNAPSHOT` | off | `1`/`true`/`yes`/`on` for timing logs |
| `WINDOWS_MCP_DISABLE_FLASH` | off | Suppress post-screenshot flash |
| `WINDOWS_MCP_DEBUG` | `false` | Or `--debug` |
| `WINDOWS_MCP_LANGUAGE` | `en` | `en`, `auto`, or tags like `zh-CN`; also `--language` / `[server] language` |
| `WINDOWS_MCP_EXCLUDE_HOST_PROCESS` | on for `stdio`, off for `sse` / `streamable-http` | Keeps the windows of the program that launched the server out of UI Automation; `1` or `0` overrides on any transport |
| `WINDOWS_MCP_KEEP_AWAKE` | `false` | `true` keeps the PC and its display on during a call, and the PC awake for 15 minutes after it. For a remote PC that goes to sleep on its own |
| `WINDOWS_MCP_WATCHDOG` | off | Opt-in UIA focus watchdog (`on`/`1`/`true`/`yes`/`enabled`) |
| `ANONYMIZED_TELEMETRY` | `true` | `false` disables PostHog; never logs tool args/outputs |
| `POSTHOG_API_KEY` / `POSTHOG_HOST` | project defaults | Empty API key skips client init |

Priority for overlapping settings is generally CLI > environment > `config.toml` > default (language follows that rule; empty env counts as unset).

## Plugin marketplace (skills + bundled MCP)

Generic marketplace: `.agents/plugins/marketplace.json` (plugin `windows-mcp` → `./plugins/windows-mcp`).

- Claude Code: `/plugin marketplace add CursorTouch/Windows-MCP`, then install `windows-mcp`.
- Codex: `codex plugin marketplace add CursorTouch/Windows-MCP` then `codex plugin add windows-mcp@windows-mcp` (repo checkout also auto-discovers `.agents/plugins/marketplace.json`).
