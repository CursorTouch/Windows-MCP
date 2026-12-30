<div align="center">
  <h1>🪟 Windows-MCP</h1>

  <p>
    English | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.ja.md">日本語</a> | <a href="README.ko.md">한국어</a> | <a href="README.es.md">Español</a> | <a href="README.pt-BR.md">Português (Brasil)</a> | <a href="README.de.md">Deutsch</a> | <a href="README.fr.md">Français</a> | <a href="README.ru.md">Русский</a> | <a href="README.ar.md">العربية</a> | <a href="README.th.md">ไทย</a>
  </p>

  <a href="https://github.com/CursorTouch/Windows-MCP/blob/main/LICENSE.md">
    <img src="https://img.shields.io/badge/license-MIT-green" alt="License">
  </a>
  <img src="https://img.shields.io/badge/python-3.14%2B-blue" alt="Python">
  <img src="https://img.shields.io/badge/platform-Windows%2010–11-blue" alt="Platform: Windows 10 and 11">
  <img src="https://img.shields.io/github/last-commit/CursorTouch/Windows-MCP" alt="Last Commit">
  <a href="https://pepy.tech/projects/windows-mcp">
    <img src="https://static.pepy.tech/personalized-badge/windows-mcp?period=total&amp;units=INTERNATIONAL_SYSTEM&amp;left_color=BLACK&amp;right_color=GREEN&amp;left_text=downloads" alt="PyPI Downloads">
  </a>
  <br>
  <a href="https://x.com/CursorTouch">
    <img src="https://img.shields.io/badge/follow-%40CursorTouch-1DA1F2?logo=twitter&style=flat" alt="Follow on Twitter">
  </a>
  <a href="https://discord.com/invite/Aue9Yj2VzS">
    <img src="https://img.shields.io/badge/Join%20on-Discord-5865F2?logo=discord&logoColor=white&style=flat" alt="Join us on Discord">
  </a>

  <a href="https://trendshift.io/repositories/20935?utm_source=trendshift-badge&amp;utm_medium=badge&amp;utm_campaign=badge-trendshift-20935" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/trendshift/repositories/20935/daily?language=Python" alt="CursorTouch%2FWindows-MCP | Trendshift" width="250" height="55"/></a>

</div>

**Windows-MCP** is a lightweight, open-source project that enables seamless integration between AI agents and the Windows operating system. Acting as an MCP server bridges the gap between LLMs and the Windows operating system, allowing agents to perform tasks such as **file navigation, application control, UI interaction, QA testing,** and more.

mcp-name: io.github.CursorTouch/Windows-MCP

## Updates
- Windows-MCP reached `2M+ Users` in [Claude Desktop Extensions](https://claude.ai/directory). 
- Try out [🪟Windows-Use](https://pypi.org/project/windows-use/), an agent built using Windows-MCP.
- Windows-MCP is now available on [PyPI](https://pypi.org/project/windows-mcp/) (thus supports `uvx windows-mcp`)
- Windows-MCP is added to [MCP Registry](https://github.com/modelcontextprotocol/registry)

### Supported Operating Systems

- Windows 10
- Windows 11

The current package requires Python 3.14+, which [supports Windows 10 and newer](https://docs.python.org/3.14/using/windows.html#supported-versions). Earlier Windows versions are not supported by the current installation.

## 🎥 Demos

<https://github.com/user-attachments/assets/d0e7ed1d-6189-4de6-838a-5ef8e1cad54e>

<https://github.com/user-attachments/assets/d2b372dc-8d00-4d71-9677-4c64f5987485>

## ✨ Key Features

- **Seamless Windows Integration**  
  Interacts natively with Windows UI elements, opens apps, controls windows, simulates user input, and more.

- **Use Any LLM (Vision Optional)**
   Unlike many automation tools, Windows-MCP doesn't rely on any traditional computer vision techniques or specific fine-tuned models; it works with any LLMs, reducing complexity and setup time.

- **Rich Toolset for UI Automation**  
  Includes tools for basic keyboard, mouse operation and capturing window/UI state.

- **Lightweight & Open-Source**  
  Minimal dependencies and easy setup with full source code available under MIT license.

- **Customizable & Extendable**  
  Easily adapt or extend tools to suit your unique automation or AI integration needs.

- **Real-Time Interaction**  
  Typical latency between actions (e.g., from one mouse click to the next) ranges from **0.2 to 0.5 secs**, and may slightly vary based on the number of active applications and system load, also the inferencing speed of the llm.

- **DOM Mode for Browser Automation**  
  Special `use_dom=True` mode for State-Tool that focuses exclusively on web page content, filtering out browser UI elements for cleaner, more efficient web automation. Supports Chrome, Edge, Firefox, Brave, Comet, Opera, and Vivaldi (Firefox uses an IAccessible2 fallback since it doesn't expose `RootWebArea` via UIA).

## 🛠️Installation

**Note:** When you install this MCP server for the first time it may take a minute or two because of installing the dependencies in `pyproject.toml`. In the first run the server may timeout ignore it and restart it.

### Prerequisites

- Python 3.14+
- UV (Package Manager) from Astral, install with `pip install uv` or `curl -LsSf https://astral.sh/uv/install.sh | sh`
- The `App` tool resolves localized Start Menu display names as well as internal app names; an English Windows display language is not required.

### Run at Login

Run the server directly when needed:

```shell
uvx windows-mcp serve
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

Install it as a background task that starts now and at every login:

```shell
windows-mcp install

# Or choose the HTTP transport and bind address explicitly
windows-mcp install --transport sse --host 127.0.0.1 --port 8000
```

This creates a per-user Scheduled Task named `windows-mcp-server` and a wrapper script at
`~/.windows-mcp/start-server.cmd`. Use `windows-mcp uninstall` to remove it. Logs are written
to `~/.windows-mcp/server.log` and `~/.windows-mcp/server.error.log`.

<details>
  <summary>Install in Claude Desktop</summary>

  1. Install [Claude Desktop](https://claude.ai/download).

```shell
npm install -g @anthropic-ai/mcpb
```

  2. Configure the MCP server.

  **Option A: Install from PyPI (Recommended)**
  
  Use `uvx` to run the latest version directly from PyPI.

  Add this to your `claude_desktop_config.json`:
  ```json
  {
    "mcpServers": {
      "windows-mcp": {
        "command": "uvx",
        "args": [
          "windows-mcp",
          "serve"
        ]
      }
    }
  }
  ```

  **Option B: Install from Source**

  1. Clone the repository:
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. Add this to your `claude_desktop_config.json`:
  ```json
  {
    "mcpServers": {
      "windows-mcp": {
        "command": "uv",
        "args": [
          "--directory",
          "<path to the windows-mcp directory>",
          "run",
          "windows-mcp",
          "serve"
        ]
      }
    }
  }
  ```
  3. Fully restart Claude Desktop and verify the server appears in the MCP tools list.

  **Claude Desktop MSIX (Windows Store)**

  The MSIX-packaged Claude Desktop (Microsoft Store version) virtualizes `%APPDATA%`. This causes two main issues:
  1. The config file is located at: `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json` (not `%APPDATA%\Claude\`).
  2. Automatic installation from the "Claude Directory" will fail because the `${__dirname}` variable resolves to the incorrect (non-virtualized) path.

  **To configure Windows-MCP on the Windows Store version of Claude:**
  
  You must manually edit the configuration file. Note that Electron apps in the MSIX sandbox do not inherit the system `PATH`, so you must use the **full absolute path** to `uvx.exe` (or `uv.exe`).

  **Option A: Using pre-installed executable**

  1. In a terminal, run `uv tool install windows-mcp`.
  2. Use the generated executable in your config:
  ```json
  {
    "mcpServers": {
      "windows-mcp": {
        "command": "C:\\Users\\<user>\\.local\\bin\\windows-mcp.exe",
        "args": ["serve"]
      }
    }
  }
  ```

  **Option B: Using uvx**
  ```json
  {
    "mcpServers": {
      "windows-mcp": {
        "command": "C:\\Users\\<user>\\.local\\bin\\uvx.exe",
        "args": ["windows-mcp", "serve"]
      }
    }
  }
  ```

  **Option C: Install from Source**
  ```json
  {
    "mcpServers": {
      "windows-mcp": {
        "command": "C:\\Users\\<user>\\.local\\bin\\uv.exe",
        "args": [
          "--directory",
          "C:\\path\\to\\Windows-MCP",
          "run",
          "windows-mcp",
          "serve"
        ]
      }
    }
  }
  ```

  Replace `<user>` with your Windows username. To find the correct paths, run `where uvx`, `where windows-mcp`, or `where uv`. Fully quit Claude Desktop (Tray → Quit) and reopen after saving the config.

  For additional Claude Desktop integration troubleshooting, see the [MCP documentation](https://modelcontextprotocol.io/quickstart/server#claude-for-desktop-integration-issues).
</details>

<details>
  <summary>Install in Perplexity Desktop</summary>

  1. Install [Perplexity Desktop](https://apps.microsoft.com/detail/xp8jnqfbqh6pvf).
  2. Open Perplexity Desktop and go to `Settings -> Connectors -> Add Connector -> Advanced`.
  3. Enter the name as `Windows-MCP`, then paste one of the following configs.


  **Option A: Install from PyPI (Recommended)**

  ```json
  {
    "command": "uvx",
    "args": [
      "windows-mcp",
      "serve"
    ]
  }
  ```

  **Option B: Install from Source**

  ```json
  {
    "command": "uv",
    "args": [
      "--directory",
      "<path to the windows-mcp directory>",
      "run",
      "windows-mcp",
      "serve"
    ]
  }
  ```

  4. Click `Save`, then restart Perplexity Desktop if needed.

For additional Perplexity Desktop integration troubleshooting, see the [Perplexity MCP Support](https://www.perplexity.ai/help-center/en/articles/11502712-local-and-remote-mcps-for-perplexity). The documentation includes helpful tips for checking logs and resolving common issues.
</details>

<details>
  <summary> Install in Gemini CLI</summary>

  1. Install Gemini CLI.

```shell
npm install -g @google/gemini-cli
```

  2. Open `%USERPROFILE%/.gemini/settings.json`.
  3. Add the `windows-mcp` config and save it.

```json
{
  "theme": "Default",
  ...
  "mcpServers": {
    "windows-mcp": {
      "command": "uvx",
      "args": [
        "windows-mcp",
        "serve"
      ]
    }
  }
}
```
*Note: To run from source, replace the command with `uv` and args with `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

  4. Restart Gemini CLI.
</details>

<details>
  <summary>Install in Qwen Code</summary>
  1. Install Qwen Code.

```shell
npm install -g @qwen-code/qwen-code@latest
```
  2. Open `%USERPROFILE%/.qwen/settings.json`.
  3. Add the `windows-mcp` config and save it.

```json
{
  "mcpServers": {
    "windows-mcp": {
      "command": "uvx",
      "args": [
        "windows-mcp",
        "serve"
      ]
    }
  }
}
```
*Note: To run from source, replace the command with `uv` and args with `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

  4. Restart Qwen Code.
</details>

<details>
  <summary>Install in Codex (CLI and desktop app)</summary>
  1. Install Codex CLI, or skip this step if you use the Codex desktop app.

```shell
npm install -g @openai/codex
```
  2. Open `%USERPROFILE%/.codex/config.toml`.
  3. Add the `windows-mcp` config and save it.

```toml
[mcp_servers.windows-mcp]
command="uvx"
args=[
  "windows-mcp",
  "serve"
]
startup_timeout_sec=60
```
*Note: To run from source, replace the command with `uv` and args with `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

*Note: The Codex CLI, desktop app and IDE extension share this configuration, so one setup covers all of them. Codex waits only 10 seconds for a server to start by default, and the first `uvx` launch downloads dependencies, so keep `startup_timeout_sec`.*

  4. Restart Codex CLI or the desktop app.
</details>

<details>
  <summary>Install in Autohand Code</summary>

  Add the published stdio server from a Windows terminal:

  ```shell
  autohand mcp add windows-mcp uvx windows-mcp serve
  ```

  Add `--scope project` after `add` to keep the server configuration in the current project. See [Autohand Code](https://github.com/autohandai/code-cli/) for current installation and CLI details.
</details>

<details>
  <summary>Install in AtomCode</summary>

  Add the published stdio server from a Windows terminal:

  ```shell
  atomcode mcp add --global windows-mcp -- uvx windows-mcp serve
  ```

  This writes to `%USERPROFILE%\.atomcode\mcp.json`. Without `--global`, the server goes into the current project's `.mcp.json` and stays off until you run `/mcp trust` in AtomCode.

  *Note: AtomCode waits 30 seconds for each request by default, both for the start of the server and for every tool call. The first `uvx` launch downloads dependencies, and some tool calls take longer too, so add `"timeout_ms": 120000` to the `windows-mcp` entry in `mcp.json`. Then run `/mcp reload` or restart AtomCode.*

  See [AtomCode](https://github.com/atomgit-atomcode/atomcode) for installation.
</details>

<details>
  <summary>Install in Claude Code</summary>

  1. Install [Claude Code](https://code.claude.com/docs/en/setup):

```shell
npm install -g @anthropic-ai/claude-code
```

  2. Configure the server:

  **Option A: Install from PyPI (Recommended)**

  Use `uvx` to run the latest version directly from PyPI.

  ```shell
  claude mcp add --transport stdio windows-mcp -- uvx windows-mcp serve
  ```

  **Option B: Install from Source**

  1. Clone the repository:
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. Run the following command in your terminal:
  ```shell
  claude mcp add --transport stdio windows-mcp -- uv --directory "<path>" run windows-mcp serve
  ```

  *Note: To make the server available across all projects, add `--scope user` to the command.*

  3. Rerun Claude Code in terminal. Enjoy 🥳

  **Note:** On Windows, if you encounter "Connection closed" errors, use the full path to `uvx.exe`:

  ```shell
  claude mcp add --transport stdio windows-mcp -- C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve
  ```

  To verify the server is registered, run `claude mcp list`. Inside Claude Code, use `/mcp` to check server status.

  **Startup timeout.** Claude Code waits 30 seconds for an MCP server to start (`MCP_TIMEOUT`). The first `uvx` launch downloads and installs dependencies, and on a busy or antivirus-scanned machine even a warm start can take 15-30 seconds, so the server may show as failed in `/mcp`. Either pre-install it with `uv tool install windows-mcp` and register `windows-mcp.exe serve`, or raise the timeout before starting Claude Code:

  ```powershell
  $env:MCP_TIMEOUT = "120000"; claude
  ```

  **Environment variables.** Pass settings with `--env`, for example to turn off telemetry:

  ```shell
  claude mcp add --transport stdio --env ANONYMIZED_TELEMETRY=false windows-mcp -- uvx windows-mcp serve
  ```

  **Large results.** Claude Code warns when a tool result passes 10,000 tokens and caps it at 25,000 (`MAX_MCP_OUTPUT_TOKENS`); text over 50,000 characters is saved to a file instead, except `Snapshot`, which allows up to 100,000 characters inline. Prefer `Screenshot` over `Snapshot` when you only need to see the screen, pass `window`, `region` or `display` to capture less, and lower `WINDOWS_MCP_MAX_TREE_ELEMENTS` if UI trees are too large, or pass `max_tree_elements` to a single `Snapshot`.

  **WSL (Windows Subsystem for Linux)**

  If you run Claude Code from WSL, the MCP server must still execute on the Windows side (it needs Windows APIs for UI automation). Use `powershell.exe` as the command to bridge WSL and Windows:

  1. Install `uv` on **Windows** (from a PowerShell terminal):
  ```powershell
  irm https://astral.sh/uv/install.ps1 | iex
  ```

  2. From your **WSL terminal**, register the server:
  ```shell
  claude mcp add windows-mcp --transport stdio -s user -- powershell.exe -Command "C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve"
  ```

  Replace `<user>` with your Windows username. The `-s user` flag makes the server available across all projects.

  3. Restart Claude Code and verify with `/mcp`.
</details>

## Agent Skills / Plugin Marketplace

This repository ships an agent-agnostic skills plugin named `windows-mcp` under `plugins/windows-mcp`, listed from the generic marketplace at `.agents/plugins/marketplace.json`. Claude Code and Codex are supported as examples; any agent that understands that marketplace layout can install the same plugin.

### Claude Code

Inside Claude Code, add this repository as a plugin marketplace, then install the `windows-mcp` plugin from `/plugin`:

```shell
/plugin marketplace add CursorTouch/Windows-MCP
```

### Codex

```shell
codex plugin marketplace add CursorTouch/Windows-MCP
codex plugin add windows-mcp@windows-mcp
```

When this repository is your working directory, Codex also discovers `.agents/plugins/marketplace.json` automatically.

---

## 🖥️ Running Windows-MCP

Windows-MCP runs directly on your Windows machine and exposes its tools to the connected MCP client.

```shell
# Runs with stdio transport (default)
uvx windows-mcp serve

# Or with SSE/Streamable HTTP for network access
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

Optional environment variables can be set to customize behavior — see [Environment Variables](#-environment-variables) below.

### Security for Remote Access

For network access, enable authentication and TLS:

```shell
windows-mcp serve --transport sse --host 0.0.0.0 \
  --auth-key "your_secret_token" \
  --ip-allowlist "203.0.113.0/24" \
  --ssl-certfile cert.pem --ssl-keyfile key.pem
```

See [🔐 Security & Access Control](#-security--access-control) for all options.

### Transport Options

| Transport | Command | Use Case |
|---|---|---|
| `stdio` (default) | `serve --transport stdio` | Direct connection from MCP clients like Claude Desktop, Cursor, etc. |
| `sse` | `serve --transport sse --host HOST --port PORT` | Network-accessible via Server-Sent Events |
| `streamable-http` | `serve --transport streamable-http --host HOST --port PORT` | Network-accessible via HTTP streaming (recommended for production) |

---

## 🔐 Security & Access Control

### Authentication
```shell
windows-mcp serve --transport sse --host 0.0.0.0 --auth-key "your_token"
```
Requires `Authorization: Bearer your_token` header on all requests.

### IP Allowlist
```shell
windows-mcp serve --auth-key "token" --ip-allowlist "203.0.113.0/24,198.51.100.5"
```
Restricts connections to specified CIDR ranges. Blocks private/loopback IPs by default.

### CORS Origins

By default, **no CORS headers are emitted**. Browsers block cross-origin requests via their own Same-Origin Policy, which means arbitrary websites cannot reach the MCP control plane even if the server is on `localhost`. Host-header validation (DNS rebinding protection) is also applied automatically based on the bind address.

If you need a browser-based MCP client to reach the server, opt in with an explicit origin allowlist:

```shell
windows-mcp serve --cors-origins "https://my-client.example.com,https://other.example.com"
```

Only the listed origins receive `Access-Control-Allow-Origin` headers; all other cross-origin requests are rejected by the browser. The equivalent environment variable is `WINDOWS_MCP_CORS_ORIGINS`.

### Tool Selection
All tools are enabled by default. Use `--tools` to whitelist specific tools, or `--exclude-tools` to block specific ones.

```shell
windows-mcp serve --tools "Screenshot,Click,Snapshot"   # Enable only these tools
windows-mcp serve --exclude-tools "PowerShell,Registry" # Disable specific tools
```

Tool names are not case-sensitive. A name that matches no tool stops the server with an error that lists the tool names.

### TLS/HTTPS
```shell
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes

windows-mcp serve --ssl-certfile cert.pem --ssl-keyfile key.pem
```

### OAuth 2.0 + PKCE

For MCP clients that use OAuth (e.g. Claude Desktop) instead of a static API key:

```shell
windows-mcp serve --transport streamable-http --host 0.0.0.0 \
  --ssl-certfile ~/.windows-mcp/cert.pem \
  --ssl-keyfile  ~/.windows-mcp/key.pem \
  --oauth-public-url "https://<host>:8000" \
  --oauth-client-id my-client \
  --oauth-client-secret my-secret
```

**Claude Desktop config:**
```json
{
  "mcpServers": {
    "windows-mcp": {
      "type": "http",
      "url": "https://<host>:8000/mcp",
      "oauth": {
        "clientId": "my-client",
        "clientSecret": "my-secret"
      }
    }
  }
}
```

The OAuth server exposes:
- `GET /.well-known/oauth-authorization-server` — authorization server metadata (RFC 8414)
- With `--oauth-public-url`: `GET /.well-known/oauth-protected-resource` (plus transport path suffix such as `/mcp` or `/sse`) — protected resource metadata (RFC 9728), advertised via `WWW-Authenticate` on `401` responses
- `GET /oauth/authorize` — Authorization Code + PKCE (`S256` required)
- `POST /oauth/token` — token exchange (client secret required)
- `POST /oauth/register` — disabled; clients must be pre-provisioned

Dynamic client registration is disabled. By default, redirect URIs must be loopback `http(s)` only.
When running behind a TLS-terminating reverse proxy (e.g. Nginx, Caddy, Cloudflare Tunnel) or connecting hosted web MCP clients (e.g. ChatGPT, Claude.ai, Gemini):

```shell
windows-mcp serve --transport streamable-http --host 127.0.0.1 --port 8000 \
  --oauth-client-id my-client \
  --oauth-client-secret my-secret \
  --oauth-public-url https://mcp.example.com \
  --oauth-allowed-redirect-uris https://chatgpt.com/connector/oauth/example-callback-id
```

Stdio does not use OAuth. For HTTP transports, empty values alone do not enable OAuth. Any nonempty OAuth setting requires both a client ID and a secret. CLI values override environment variables, which override TOML, except that empty client ID and client secret environment variables count as unset. To clear extra callbacks, pass `--oauth-allowed-redirect-uris=`, set its environment variable to an empty string, or use `oauth_allowed_redirect_uris = []` in TOML. Unsetting a variable restores the TOML value. When OAuth is enabled, an explicitly empty public URL is invalid.

Without a public URL, the server keeps legacy discovery for local clients. For RFC 9728 discovery, use the external HTTPS base URL including any port and proxy prefix, without the transport path. HTTP is allowed only for loopback testing. Use an ASCII hostname (Punycode for international domains) and literal ASCII paths without percent escapes, dot segments or repeated slashes.

For a prefix such as `/team`, forward the root `/.well-known/` discovery routes unchanged and strip `/team` when forwarding `/team/mcp` and `/team/oauth/...`. Use `/mcp` without a trailing slash to avoid proxy redirects. Legacy SSE also needs its advertised message endpoint (default `/messages/`) routed to the same protected server.

For ChatGPT, copy the **exact production redirect URI** from the MCP server management page. This server does not return `iss` in authorization responses, so new connections normally use `https://chatgpt.com/connector/oauth/{callback_id}`. Replace the example ID in the CLI and TOML snippets with the actual value. Older connections may show a stable URI. Allow only the URI shown for your connection. See [OpenAI authentication](https://developers.openai.com/plugins/build/auth) and [security considerations](SECURITY.md#oauth-access).

- `--oauth-public-url` sets the public `issuer` and endpoint base URL returned in `.well-known` metadata and `WWW-Authenticate` headers, and allows that hostname in `Host` header validation when bound to a loopback interface.
- `--oauth-allowed-redirect-uris` adds exact-match HTTPS redirect URIs alongside loopback `http(s)` URIs.

Auth key and OAuth can coexist — both are accepted as valid Bearer tokens.

### Config File (`~/.windows-mcp/config.toml`)

Instead of passing flags every time, store your configuration in `~/.windows-mcp/config.toml`. CLI flags always override config file values.

**Search order:**
1. `--config /path/to/config.toml`
2. `~/.windows-mcp/config.toml`

**stdio** — local only, no security needed:
```toml
[server]
transport = "stdio"
```

**SSE** — network access with auth and IP restriction:
```toml
[server]
transport = "sse"
host      = "0.0.0.0"
port      = 8000
auth_key  = "your-secret-key"

[security]
ip_allowlist = ["192.168.1.0/24"]
```

**Streamable HTTP** — with auth, TLS, and tool exclusions:
```toml
[server]
transport    = "streamable-http"
host         = "0.0.0.0"
port         = 8000
auth_key     = "your-secret-key"
ssl_certfile = "cert.pem"   # resolved relative to ~/.windows-mcp/
ssl_keyfile  = "key.pem"

[security]
ip_allowlist        = ["192.168.1.0/24"]
cors_origins        = ["https://my-client.example.com"]   # optional — browser CORS opt-in
oauth_client_id             = "my-client"      # optional — enables OAuth 2.0 + PKCE
oauth_client_secret         = "my-secret"
oauth_public_url            = "https://mcp.example.com"  # optional — public base URL behind a reverse proxy
oauth_allowed_redirect_uris = ["https://chatgpt.com/connector/oauth/example-callback-id"]  # optional — extra exact HTTPS redirect URIs

[tools]
exclude = ["PowerShell", "Registry"]   # disable specific tools
```

Place cert and key files in the same directory:

```
~/.windows-mcp/
├── config.toml
├── cert.pem
└── key.pem
```

Generate a self-signed cert directly into that directory:

```shell
mkdir -p ~/.windows-mcp
openssl req -x509 -newkey rsa:4096 \
  -keyout ~/.windows-mcp/key.pem \
  -out ~/.windows-mcp/cert.pem \
  -days 365 -nodes
```

#### Read-only profile

For observation and diagnostics, start the server with:

```shell
windows-mcp serve --read-only
```

To enable the profile on every start, add this setting to `config.toml`:

```toml
[tools]
read_only = true
```

Either setting enables the profile. Restart the server after editing the file.
The profile allows only the following tools and operations:

| Tools | Available operations |
|---|---|
| `Screenshot`, `Snapshot` | Capture in memory only. The server rejects `save_path`. |
| `DisplayInventory`, `Wait`, `WaitFor` | Inspect displays, pause or wait for a condition. |
| `ControlStatus` | Check status or hand control back with `release=true`. |
| `FileSystem` | `read`, `list`, `search`, `info` |
| `Process` | `list` |
| `Registry` | `get`, `list` |
| `Clipboard` | `get` |

The server applies the profile to the effective tool selection and mode rules.
For example, `--read-only --tools "Screenshot,Click"` leaves only `Screenshot`
and `ControlStatus`. A tool with no permitted modes left disappears. Disabling
desktop control with `--no-control` leaves the profile in effect.

**Read access can expose sensitive data.** The client can still see screen
contents, files, registry values and clipboard text accessible to the server.
Use `--tools` to limit what it can inspect. The profile restricts tool calls.
It does not sandbox Windows or disable desktop coordination, telemetry or audit
logging. The short read-only server instructions are in English. Tool
descriptions follow the selected language and may mention blocked operations.

#### Limit operations within a tool

In `config.toml`, list the modes each tool may run. For example, this lets a client
list processes and read files without granting the other modes of those tools.

```toml
[tools.allowed_modes]
Process = ["list"]
FileSystem = ["read", "list", "search", "info"]
Registry = ["get", "list"]
Clipboard = ["get"]
App = ["switch"]
```

Restart the server to apply changes. Tool names are case-insensitive. Mode names
must match the tool's schema exactly. Unknown tools or modes, tools without a
`mode` parameter, duplicate tool names and empty lists stop startup. To disable a
tool entirely, use `[tools] exclude` or `--exclude-tools`.

The input schema lists only allowed modes. General tool descriptions may still
mention other modes. The server checks each call before asking for desktop
control. An omitted mode can only use an allowed default.
For example, the rule above requires an explicit `App` mode because the default
is `launch`. The rules still apply with `--no-control` or an explicit `--tools` list.

**Tools without a rule keep all their modes.** These settings only limit calls to
the named tools. Other tools such as PowerShell or desktop input can still change
the system. To expose only the five tools above and `ControlStatus`, run:

```shell
windows-mcp serve --config config.toml --tools "Process,FileSystem,Registry,Clipboard,App"
```

### Tool description language

The server instructions, tool descriptions and the two on-screen prompts (the
"AI is controlling this computer" notice and the takeover dialog) are in English by default.
Set `language` to `auto` to follow the Windows display language when a translation for it
ships with Windows-MCP, or to a tag such as `zh-CN`; anything not translated stays in English.
Window titles, buttons and other screen text always come from Windows in its own language.

```toml
[server]
language = "auto"   # default is "en"; "auto" follows the Windows display language, or use a tag such as "zh-CN"
```

Also available as the `WINDOWS_MCP_LANGUAGE` environment variable, the `--language` flag,
and the "Tool Description Language" setting of the Claude Desktop extension. The flag wins
over the variable, and the variable over `config.toml`; an empty variable counts as unset.
English stays the default until the translations have been reviewed by native speakers (only Chinese has been so far).

Translations live in `src/windows_mcp/language/`, one JSON file per language named by
the language part of the tag (`en.json`, `zh.json`). Each file lists `variants`; a
variant names the Windows tags it serves and holds `instructions`, `tools` (a tool's
`description`, and `params` for parameter descriptions) and, optionally, the on-screen
prompts (the takeover notice and dialog; anything it leaves out stays in English).
`"*"` serves every tag of the
language that no variant lists, so `en.json` covers en-US, en-GB and the rest:

```json
{
  "language": "zh",
  "variants": [
    {"tags": ["zh-CN", "zh-SG"], "instructions": "…", "tools": {"Click": {"description": "…"}}},
    {"tags": ["zh-TW", "zh-HK", "zh-MO"], "instructions": "…", "tools": {"Click": {"description": "…"}}}
  ]
}
```

A variant may translate only part of the text: the rest comes from the file's `"*"`
variant, then from `en.json`. A file without `"*"` (Chinese, whose variants are
different scripts) sends tags it does not list straight to English. `en.json` is the
English the code registers, and a test fails if the two differ, so update it with any
change to a tool description or the server instructions. Translations are not checked
against later English changes, so update them in the same change, or note in the pull
request which ones still describe the old text.

Translations ship for Chinese (Simplified: zh-CN, zh-SG; Traditional: zh-TW, zh-HK,
zh-MO), Japanese, Korean, Spanish, Portuguese (Brazilian, also used for pt-PT), German,
French and Russian. They were drafted without review by native speakers, so corrections
are welcome, especially on-screen Windows names such as the Start menu's "Move to front"
command, which no translation could confirm.

### Desktop control

Desktop control is enabled by default with the **relaxed** policy: direct desktop
actions are gated, while background tools can run as you use the computer.
Configure it in `~/.windows-mcp/config.toml` (or disable it entirely with `enabled = false`):

```toml
[control]
enabled = true
policy = "relaxed"
idle_timeout_seconds = 10.0
consent_countdown_seconds = 10
```

Or override it for one MCP server launch:

```shell
windows-mcp serve --no-control
windows-mcp serve --control --control-idle-timeout 3
windows-mcp serve --control-policy strict
```

In your MCP client's launch arguments, put these options after `serve`.
The priority is CLI > environment variable > TOML > default. `--control` can
explicitly override `enabled = false`. The timeout accepts finite positive seconds
(including fractions); zero does not disable control. The default remains 10 seconds.

Restart the Windows-MCP server process after changing these settings. There is no
hot reload or AI configuration tool. `ControlStatus` reports the effective `enabled`
`policy`, and `idle_timeout_seconds` values, with state `disabled` when control is off.

Disabling control turns off ownership gating, physical input protection, takeover
monitoring, and the control indicator. Tools remain available and serialized, with
injected key/button cleanup retained. AI desktop actions can then interfere with your
own input; PowerShell scripts can also operate the UI. The separate screenshot flash
setting is unchanged. When control is enabled, the idle timer restarts with physical
input, so shortening it does not allow gated calls while you keep using the computer.

Before AI starts a new control period, the screen edges turn amber and a dialog
counts down from `consent_countdown_seconds`. **Allow now** starts control at once,
and input in the first second after it (your hand leaving the mouse) does not take the
desktop back; the takeover hotkey still does. **Deny** (or closing the dialog) rejects the call with `CONTROL_DENIED`, and an
unanswered countdown starts control, so unattended runs keep working. If you use the
mouse or keyboard during the countdown without answering, you stay in control and the
call returns `USER_CONTROL`. Consent lasts until you take the desktop back; later AI
calls do not ask again, even after the agent releases control. The prompt also appears while you
are using the computer, instead of a silent `USER_CONTROL`. After you deny, ignore it
while working, or take the desktop back from AI, calls return `USER_CONTROL` without
asking until you have been idle for `idle_timeout_seconds`. Set
`consent_countdown_seconds = 0` (0–60) to start control without asking.

During AI control, small mouse movements remain blocked without pausing the current
tool. Mouse takeover adds up the length of each relative raw-input movement,
including back-and-forth movement, until it reaches 500 device units by default.
A gap of 0.5 seconds without movement starts a new segment; switching devices or
starting a new control period also clears the total. Set `control.mouse_takeover_units`
in TOML to change the threshold (40–2000), then restart the server. These are device
units, not screen pixels. Devices that do not provide identifiable relative raw
input, including some touchpads and remote-input devices, must use
`Ctrl+Alt+Shift+Backspace` to take over. The legacy `mouse_takeover_pixels` setting
is still accepted for compatibility but no longer affects takeover.

### Desktop gate policies

| Policy | Operations that require desktop ownership |
|---|---|
| `relaxed` (A, default) | Direct input: Click, Type, Scroll, Move, Shortcut, MultiSelect, MultiEdit; App `switch`, `resize`, `minimize`, `maximize` and `restore`. |
| `balanced` (B) | Everything in A, plus PowerShell, Notification, App `launch`/`launch_executable`, Process `kill`, and Clipboard `set`. |
| `strict` (C) | All tools except ControlStatus, matching the previous gate behavior. |

FileSystem, Registry, Snapshot, Screenshot, Scrape, Wait, WaitFor, DisplayInventory,
Process `list`, and Clipboard `get` bypass ownership in A and B. This classification
concerns desktop interference, not permissions or data safety. PowerShell can still
operate the UI, and file/registry operations can have other side effects.

Ungated calls do not acquire the desktop lease, activate its indicator,
or wait for its tool lock. Existing resource constraints still apply: UI Automation
operations share a dedicated worker, so a long WaitFor can delay other UIA work.
The separate screenshot flash is unchanged. `--no-control` retains its existing
all-tools serialization and overrides the policy's ownership checks.

In relaxed mode, agents should prefer background work and coordinate known desktop
interference with the user. Obtain permission before knowingly disrupting a user's
process or taking focus, reusing existing authorization. These are tool-use guidelines,
not server-enforced approval or process ownership tracking. Clipboard continues to
use the real Windows clipboard; no virtual clipboard is introduced.

For contributors: tool categories and the few mode-specific exceptions live in
`src/windows_mcp/tools/control_policy.py`. Update that table when adding tools or modes;
registration coverage tests detect omissions. Unknown extensions conservatively
use the gate. Keep policy decisions out of individual tool implementations.

### Cursor positioning failures

If Windows rejects `SetCursorPos`, input tools return an error instead of reporting
success or continuing with a click or text entry at the wrong location. Check that
the server can access the active input desktop and whether the target application
is running with higher privileges. The error includes the Windows error code when
available; some failures provide no extended error code. These checks are diagnostic
suggestions, not a determination of the cause. Windows-MCP does not elevate itself.

### `auth` Helper

Generate an auth key and save a working config to `~/.windows-mcp/config.toml`:

```shell
windows-mcp auth
```

Generate auth plus a self-signed TLS certificate:

```shell
windows-mcp auth --transport streamable-http --host 0.0.0.0 --port 8000 --with-tls
```

This command writes the auth key into the config file, can generate `cert.pem` and `key.pem`, and prints an example MCP client configuration for the selected transport.

### SSRF Protection
`Scrape` tool blocks: private IPs, loopback, link-local, credentials-in-URLs, non-HTTP schemes.

---

## ⚙️ Environment Variables

All variables are optional unless noted. Set them via the `env` key in `claude_desktop_config.json` (or your MCP client's equivalent config).

### Screenshot & Snapshot

| Variable | Default | Description |
|---|---|---|
| `WINDOWS_MCP_SCREENSHOT_SCALE` | `1.0` | Scale factor applied to screenshots before encoding. Accepts a float in the range `0.1`–`1.0`. Images are also capped at 1920x1080 by default (see `WINDOWS_MCP_MAX_IMAGE_SIZE`), and the smaller of the two factors applies: a full-screen capture of a 3840x2160 display comes back at 1920x1080 for any value from `0.5` to `1.0` (2560x1440: any value from `0.75` to `1.0`), so only lower values make it smaller, e.g. `0.25` gives 960x540 on 4K. A 1160x140 `region` at `0.75` comes back at 870x105. Lower it if screenshots still exceed Claude Desktop's 1 MB tool-result limit. When the cap lowers a value you set, a warning is logged once. |
| `WINDOWS_MCP_MAX_IMAGE_SIZE` | `1920x1080` | Largest image Screenshot and Snapshot return, as `WIDTHxHEIGHT` (for example `3840x2160`). A larger capture is scaled down to fit, and the smaller of this factor and `WINDOWS_MCP_SCREENSHOT_SCALE` applies. Set `none` (or `off`, `0`) to remove the cap, so a 4K display can be captured at 1:1 with `WINDOWS_MCP_SCREENSHOT_SCALE=1.0`. A full-size 4K PNG can exceed Claude Desktop's 1 MB tool-result limit. An invalid value is logged and the default is used. |
| `WINDOWS_MCP_SCREENSHOT_BACKEND` | `auto` | Screenshot capture backend. Accepted values: `auto` (tries dxcam → mss → pillow in order), `dxcam`, `mss`, `pillow`. Use `mss` or `pillow` if `dxcam` is unavailable or causes issues on your GPU. |
| `WINDOWS_MCP_DXCAM_IDLE_SECONDS` | `30` | Seconds the `dxcam` backend keeps a display's capture camera and its last frame (6–25 MB per display) after the most recent screenshot on it. Back-to-back screenshots within this window reuse the camera; after it, both are released and the next capture pays a one-off ~0.1 s setup. Unset or blank uses the default silently. A non-number, `nan`/`inf`, or a value `<= 0` logs a warning and uses the default. A value above the platform timer maximum (about 49.7 days) is clamped to it with a warning. Read once at startup. |
| `WINDOWS_MCP_PROFILE_SNAPSHOT` | _(disabled)_ | Set to `1`, `true`, `yes`, or `on` to emit per-stage timing logs for Screenshot/Snapshot calls. Useful for diagnosing slow captures. |
| `WINDOWS_MCP_DISABLE_FLASH` | _(disabled)_ | Set to `1`, `true`, `yes`, or `on` to suppress the orange-red glowing border that briefly highlights the captured area after every screenshot. The flash is rendered on a transparent always-on-top window *after* capture so it never appears in the captured image. |
| `WINDOWS_MCP_MERGE_WORD_NODES` | on for Chromium/Electron | Merge adjacent `Word` leaves on the same text line into one node. On by default for Chromium and Electron windows, recognized by a top-level class name that starts with `Chrome_WidgetWin` or equals `Chrome_RenderWidgetHostHWND` (Chrome, Edge, VS Code, Cursor, Slack, Discord, and similar apps). Those apps can report one word per glyph, and each CJK character then becomes its own node, which can dominate `Snapshot` output; merging keeps one clickable node per text run. In an Electron app, text that is already listed as the name of a button, link or list item is not listed again, except for a part that can be clicked on its own. Other apps, including Firefox and Notepad, stay off so an individual word can still be clicked. Set `1`, `true`, `yes`, or `on` to merge in every window, or `0`, `false`, `no`, or `off` to keep every word separate. An unset, empty, or unrecognized value keeps this default. |

### Excluding processes from UI Automation traversal

| Variable | Default | Description |
|---|---|---|
| `WINDOWS_MCP_EXCLUDE_PROCESSES` | _(none)_ | Comma-separated process basenames whose windows are excluded from window metadata and UI Automation tree traversal, e.g. `Code.exe,Cursor.exe`. Matching is case-insensitive and exact — no wildcards or regular expressions. Unset or empty preserves current behaviour. |

Some applications expose accessibility trees that can become slow or unresponsive during UI Automation traversal. `Snapshot` and `WaitFor` may traverse the active window and other top-level handles selected for tree capture, so one pathological accessibility provider can stall the capture.

Set:

```text
WINDOWS_MCP_EXCLUDE_PROCESSES=Code.exe,Cursor.exe
```

Process names are comma-separated executable basenames. They are matched case-insensitively after surrounding whitespace is stripped; empty entries are ignored and duplicates are harmless.

A window is excluded *before* any UI Automation call is made against it, so its accessibility provider is never entered during Snapshot collection. Excluded windows are omitted from the window list and active-window metadata as well as the accessibility tree, and they are not reported as failed captures. If the foreground window belongs to an excluded process, no active window is reported. If the owning process of a window cannot be resolved, the window is queried and traversed as usual.

This is an exclusion mechanism — a mitigation, not a complete fix for every form of [#383](https://github.com/CursorTouch/Windows-MCP/issues/383). It only skips the processes you name; a pathological window you have not listed can still stall a capture.

Chromium-based browsers (`chrome.exe`, `msedge.exe`, `brave.exe`) keep web accessibility active for the rest of the browser session once UI Automation walks their children, even after Windows-MCP releases its references and exits ([#660](https://github.com/CursorTouch/Windows-MCP/issues/660)). You can inspect active nodes and connected UIA clients at `chrome://accessibility` or `edge://accessibility`, and add browser executables to `WINDOWS_MCP_EXCLUDE_PROCESSES` when you do not need UI trees from them. For the same reason, `Snapshot` with `display` or `region` reads a browser window only if it is the topmost app window in that area (on each display), or if the call has `use_dom=True`. It lists the other browser windows and says in a note that they were not read.

### Windows of the program that launched the server

| Variable | Default | Description |
|---|---|---|
| `WINDOWS_MCP_EXCLUDE_HOST_PROCESS` | _(enabled for `stdio`, disabled for `sse` and `streamable-http`)_ | Whether the windows of the program that launched the server are kept out of UI Automation. Set to `1`, `true`, `yes`, or `on` to skip them, or to `0`, `false`, `no`, or `off` to let UI Automation query them; either setting applies whatever the transport. |

An MCP client that starts Windows-MCP over stdio is a parent of the server process. When that client is an Electron app (VS Code, Cursor, Claude Desktop), UI Automation calls into its own windows have been seen to leave it hung, after which Windows closes the app together with the session ([#383](https://github.com/CursorTouch/Windows-MCP/issues/383)). Over stdio the server therefore treats the windows of every process in its own launch chain as excluded by default, exactly as if they were listed in `WINDOWS_MCP_EXCLUDE_PROCESSES`: they are skipped before any UI Automation call and are omitted from the window list, the active-window metadata and the accessibility tree of `Snapshot`. `Screenshot` still shows and lists them, because it reads its window list with Win32 and never calls UI Automation, and the input tools still act on them by coordinates, but `App` cannot find them by name to switch to or resize them.

The launch chain is the server's parent process, that process's parent, and so on, stopping before the desktop shell (`explorer.exe`), so the taskbar, the desktop and File Explorer windows are never affected. Windows are matched by owning process, not by program name: a second copy of the same application that runs as its own process is still traversed, while every window owned by a process in the chain is skipped. A server started by hand in a terminal has that terminal in its chain.

A server on `sse` or `streamable-http` is started separately from its clients, so its parent is a terminal or a service and not the client: there the windows are left alone unless you set `WINDOWS_MCP_EXCLUDE_HOST_PROCESS=1`.

The windows left out are counted, so their absence is not read as "no such window". `Snapshot` ends its window list with `Not listed: N window(s) of the program that launched this server`, and says so under the focused window when the window in front is one of them. `App` adds the line when it cannot find a window by name, and `WaitFor` names the cause when it times out waiting for the active window.

Set `WINDOWS_MCP_EXCLUDE_HOST_PROCESS=0` if you need Snapshot or `App` to work with the client's own windows.

### UI Automation timeouts

| Variable | Default | Description |
|---|---|---|
| `WINDOWS_MCP_UIA_CONNECTION_TIMEOUT_MS` | `2000` | Milliseconds UI Automation waits to connect to a window's accessibility provider before failing that window. Positive integer; anything else uses the default. |
| `WINDOWS_MCP_UIA_TRANSACTION_TIMEOUT_MS` | `5000` | Milliseconds a single UI Automation call into a provider may take before it fails. Positive integer; anything else uses the default. |

When a window stops answering UI Automation (its UI thread is busy, deadlocked, or still starting up), `Snapshot`, `WaitFor` and other UI-tree tools now skip that window after one timeout. The window is reported as a failed capture, and the rest of the desktop is still returned. Previously the call waited until the window recovered, and every later tool call queued behind it. Raise these values only if an application legitimately needs longer for a single accessibility call. To stop traversing an application at all, use `WINDOWS_MCP_EXCLUDE_PROCESSES`.

### Desktop control settings

If a physical key/button release event is missed, the input monitor checks residual
holds after the configured idle wait. Five consecutive all-released samples, at
least 100 ms apart, clear the stale records. New physical input or a reported held
key/button resets confirmation. This is best-effort: a zero `GetAsyncKeyState`
result counts as released even when Windows cannot provide the state; repeated
sampling filters transient readings but cannot distinguish persistent query failure.

| Variable | Default | Description |
|---|---|---|
| `WINDOWS_MCP_CONTROL` | `true` | Enable desktop control coordination. Set to `false` to disable. Equivalent to `--control/--no-control`; restart required. |
| `WINDOWS_MCP_CONTROL_POLICY` | `relaxed` | Gate policy: `relaxed`, `balanced`, or `strict`. Equivalent to `--control-policy`; restart required. |
| `WINDOWS_MCP_CONTROL_IDLE_TIMEOUT` | `10.0` | Finite positive idle wait in seconds. Equivalent to `--control-idle-timeout`; restart required. |

### Security

| Variable | Default | Description |
|---|---|---|
| `WINDOWS_MCP_AUTH_KEY` | _(none)_ | Bearer token required on all HTTP requests. Alternative to `--auth-key` CLI flag. |
| `WINDOWS_MCP_IP_ALLOWLIST` | _(none)_ | Comma-separated list of allowed client IPs or CIDR ranges (e.g., `203.0.113.0/24,198.51.100.5`). Alternative to `--ip-allowlist` CLI flag. |
| `WINDOWS_MCP_CORS_ORIGINS` | _(none)_ | Comma-separated list of origins permitted to make cross-origin browser requests (e.g., `https://my-client.example.com`). No CORS headers are emitted when unset. Alternative to `--cors-origins` CLI flag. |
| `WINDOWS_MCP_TOOLS` | _(all enabled)_ | Comma-separated explicit list of tools to enable (e.g., `Screenshot,Click,Snapshot`). Alternative to `--tools` CLI flag. |
| `WINDOWS_MCP_EXCLUDE_TOOLS` | _(none)_ | Comma-separated list of tools to disable (e.g., `PowerShell,Registry`). Alternative to `--exclude-tools` CLI flag. |
| `WINDOWS_MCP_SSL_CERTFILE` | _(none)_ | Path to TLS certificate file (.pem) for HTTPS. Must be provided with `WINDOWS_MCP_SSL_KEYFILE`. |
| `WINDOWS_MCP_SSL_KEYFILE` | _(none)_ | Path to TLS private key file (.pem) for HTTPS. Must be provided with `WINDOWS_MCP_SSL_CERTFILE`. |
| `WINDOWS_MCP_OAUTH_CLIENT_ID` | _(none)_ | OAuth client ID for HTTP transports. Must be provided with `WINDOWS_MCP_OAUTH_CLIENT_SECRET`. |
| `WINDOWS_MCP_OAUTH_CLIENT_SECRET` | _(none)_ | OAuth client secret for HTTP transports. Must be provided with `WINDOWS_MCP_OAUTH_CLIENT_ID`. |
| `WINDOWS_MCP_OAUTH_PUBLIC_URL` | _(none)_ | Public HTTPS base URL for OAuth discovery (HTTP only on loopback). Alternative to `--oauth-public-url` CLI flag. |
| `WINDOWS_MCP_OAUTH_ALLOWED_REDIRECT_URIS` | _(none)_ | Comma-separated list of additional exact-match HTTPS redirect URIs allowed for OAuth alongside loopback URIs. An empty value clears extra callbacks. Alternative to `--oauth-allowed-redirect-uris` CLI flag. |
| `WINDOWS_MCP_STATELESS_HTTP` | `false` | Set to `1`, `true`, `yes`, or `on` to run `streamable-http` without `Mcp-Session-Id` connection state. Useful for reconnects after restarts and for horizontally scaled deployments. |

### Telemetry

| Variable | Default | Description |
|---|---|---|
| `ANONYMIZED_TELEMETRY` | `true` | Set to `false` to disable anonymous usage telemetry. No personal data, tool arguments, or outputs are ever collected regardless of this setting. |
| `POSTHOG_API_KEY` | Project default | Override the PostHog project write key used for anonymous telemetry. Set to an empty string to skip PostHog client initialization. |
| `POSTHOG_HOST` | `https://us.i.posthog.com` | Override the PostHog host for anonymous telemetry, such as for a self-hosted PostHog deployment. |

### Debug

| Variable | Default | Description |
|---|---|---|
| `WINDOWS_MCP_DEBUG` | `false` | Set to `1`, `true`, `yes`, or `on` to enable debug mode, which sets the log level to DEBUG for verbose output. Also available as the `--debug` CLI flag. |

### Language

| Variable | Default | Description |
|---|---|---|
| `WINDOWS_MCP_LANGUAGE` | `en` | Language of the tool descriptions, server instructions and on-screen prompts: `en` keeps English, `auto` follows the Windows display language, or use a tag such as `zh-CN`. Missing translations fall back to English. Overrides `[server] language` in `config.toml`; `--language` overrides it, and an empty value counts as unset. Restart required. |

### Audit log

| Variable | Default | Description |
|---|---|---|
| `WINDOWS_MCP_AUDIT_LOG` | _(off)_ | Path to a file (for example `~/.windows-mcp/audit.jsonl`). When set, every tool call appends one JSON line with `ts`, `tool`, `arguments`, `result` (`ok`, `error` or `cancelled`), `error` and `duration_ms`. The values of `text`, `content`, `value`, `command` and `message`, and strings inside lists (such as MultiEdit text or App arguments), are replaced by `<redacted N chars>`; `labels`, `locs` and `args` sent as a JSON string are parsed and redacted the same way, or hidden entirely when the string is not valid JSON; for `url`, only the scheme, host and path are kept, a login (user name and password) is replaced by `<redacted login>`, and the query string and fragment are replaced by `<redacted query>` and `<redacted fragment>`; in MultiEdit `locs` (`[x, y, text]`) and `labels` (`[label, text]`) the typed text is hidden even when it is sent as an unquoted number; other strings are cut to 200 characters. `error` records only the exception type (the original one when FastMCP wraps it in a `ToolError`), never its message. Tool output is never logged. A failed write only produces a warning; the tool call is unaffected. The file is not rotated. |

### WatchDog

| Variable | Default | Description |
|---|---|---|
| `WINDOWS_MCP_WATCHDOG` | `false` | Set to `on`, `1`, `true`, `yes`, or `enabled` (case-insensitive) to run the UIA focus watchdog. It is off by default because its only remaining effect is debug logging of focus changes, while it costs a background thread. When enabled, it polls `IUIAutomation.GetFocusedElement()` every 0.25s on its own STA thread and notifies the Tree service only when the focused element's RuntimeId changes. After 5 consecutive COMErrors it rebuilds the UIA client, with exponential backoff. `PumpEvents` runs only while a structure or property handler is registered; the production focus path does not. The accessibility tree is built on demand for every tool call either way, so tool behaviour is unaffected. |

**Example `claude_desktop_config.json`:**

Local (no security):
```json
{
  "mcpServers": {
    "windows-mcp": {
      "command": "uvx",
      "args": ["windows-mcp", "serve"],
      "env": { "WINDOWS_MCP_SCREENSHOT_SCALE": "0.5" }
    }
  }
}
```

Remote (with auth + IP allowlist + TLS):
```json
{
  "mcpServers": {
    "windows-mcp": {
      "command": "uvx",
      "args": ["windows-mcp", "serve", "--transport", "sse", "--host", "0.0.0.0"],
      "env": {
        "WINDOWS_MCP_AUTH_KEY": "your_token",
        "WINDOWS_MCP_IP_ALLOWLIST": "203.0.113.0/24",
        "WINDOWS_MCP_SSL_CERTFILE": "/path/to/cert.pem",
        "WINDOWS_MCP_SSL_KEYFILE": "/path/to/key.pem"
      }
    }
  }
}
```

---

## 🔨MCP Tools

MCP Client can access the following tools to interact with Windows:

- `Click`: Click on the screen at the given coordinates.
- `Type`: Type text on an element (optionally clears existing text).
- `Scroll`: Scroll vertically or horizontally on the window or specific regions.
- `Move`: Move mouse pointer or drag (set drag=True) to coordinates. For deterministic
  drag, set `from_loc=[x, y]` with `drag=True` to press at an explicit start point and
  release at `loc` in one tool call. Optional `duration` adds bounded intermediate
  movement. Drag is not supported on XAML shell surfaces such as Start menu tiles and
  pinned taskbar buttons: they ignore synthesized mouse input, so the drag silently does
  nothing while the call still succeeds. Use their context-menu commands (`Move to front`,
  `Move left`, `Move right` on Start menu tiles) instead.
- `Shortcut`: Press keyboard shortcuts (`Ctrl+c`, `Alt+Tab`, etc).
- `Wait`: Pause for a non-negative duration in seconds, including fractional seconds.
- `WaitFor`: Wait until text, an active window, an element, or a focused element appears by polling UI state inside one tool call. `window_exists` and `window_closed` wait for a window to open or close by its title, dialogs and message boxes included. They skip the windows of the program that launched this server. `window_name` scopes the text and element conditions to that window, including a background window whose tree the default walk does not visit. `timeout` also ends a look at a slow UI, after 2 seconds of reading at the earliest; the error then says that only a part was read.
- `ControlStatus`: Read the desktop control owner and remaining user-idle wait; `release=true` ends AI control. It stays available when user takeover blocks new tool calls. AI control has no time limit: once a gated call takes the desktop, it stays with AI between calls until the agent releases it, the user takes over, or the server stops. `idle_timeout_seconds` is a different setting: after the user takes the desktop back, AI may take it again only once the user has been idle that long, and `wait_seconds` is the time left. The control settings are read when the server starts and cannot be changed at runtime; set them as described in [Desktop control](#desktop-control), then restart the server. During AI control, a visible edge and a cursor glow tagged `AI` indicate ownership, and each AI click shows a brief expanding ring at the click point; moving the physical mouse substantially or pressing `Ctrl+Alt+Shift+Backspace` returns control to the user until `idle_timeout_seconds` (10 by default) of inactivity. During screenshot capture, the indicator is temporarily hidden and physical input is released; any physical input during this interval preempts AI control, although `ControlStatus` can briefly still report `ai` until that event is processed. Stepwise desktop input stops at its next checkpoint, but an already-running external command (for example `PowerShell` or an `App` launch) may continue after takeover; this control gate does not cancel processes or undo completed side effects. On a detected hook fault, injected keys and mouse buttons are released asynchronously, so physical input can briefly overlap a still-held AI key or button. Windows may also silently remove a low-level hook without notifying this process; periodic hook replacement reduces but does not eliminate that undetected window. User takeover is therefore best-effort, not a security boundary or a guarantee of exclusive control.
  Sessionless MCP 2026-07-28 clients cannot receive unsolicited control-state logs; they should query `ControlStatus` when they need the current owner.
- `DisplayInventory`: Read display layout, work areas, effective DPI, and scale metadata.
- `Screenshot`: Fast screenshot-first desktop capture with cursor position, active/open windows, and an image. The windows are listed front to back with process, status, position, size, owner (for dialogs and menus) and an estimate of how much of each is visible. They are read with Win32 instead of UI Automation, so a hung program does not hold up the call. Supports `window="vlc"` to capture a single window, see [Capturing one window](#capturing-one-window). Skips UI tree extraction for speed and should be the default first call when you mainly need visual context. Supports `display=[0]` or `display=[0,1]` using zero-based active Windows display indices, and `region=[left, top, right, bottom]` (virtual-desktop pixel coordinates) to capture just that rectangle instead of the whole screen — cheaper on tokens when you already know which area matters. `region` takes precedence over `display` when both are given; an invalid or out-of-bounds region raises an error. After capture, a brief orange-red glowing border is drawn inside the captured area as a visual confirmation (set `WINDOWS_MCP_DISABLE_FLASH=1` to disable).
- `Snapshot`: Full desktop state capture for workflows that need interactive element ids, scrollable regions, or `use_dom=True` browser extraction. Supports `use_vision=True` for including screenshots, `window="vlc"` to inspect a single window and only the elements a click can reach (see [Capturing one window](#capturing-one-window)), `display=[0]` or `display=[0,1]` using zero-based active Windows display indices, and `region=[left, top, right, bottom]` (virtual-desktop pixel coordinates) to inspect just that rectangle instead of the whole screen; `region` takes precedence over `display` when both are given, and an invalid or out-of-bounds region raises an error. Set `max_tree_elements` to change the element cap for one capture (default 500, from `WINDOWS_MCP_MAX_TREE_ELEMENTS`). Set `ocr=True` to add Windows OCR text from the captured area (install the extra with `uv sync --extra ocr`, `pip install "windows-mcp[ocr]"`, or `uvx --from "windows-mcp[ocr]" windows-mcp`; needs an OCR language pack; text is capped at 20,000 characters, and a smaller `region` shows the rest when cut); `ocr_boxes=True` adds per-line and per-word screen coordinates and `ocr_language` picks a BCP-47 tag.
- `App`: Launch an application by Start Menu name or strictly by executable path with separated argv and optional cwd; resize, move, minimize, maximize, restore, and switch between windows.
- `PowerShell`: Execute PowerShell commands. Set `background=True` to start a long-running command as a detached job; `job_id` alone shows the head and tail of its log, `job_id` with `offset` pages through it without gaps, and `job_id` with `kill=True` ends it. Jobs and their plain-text command and output files are kept in `%LOCALAPPDATA%\windows-mcp\jobs`, up to 50 jobs, and can contain passwords or other secrets.
- `FileSystem`: Read, write, copy, move, delete, recycle (move to the Windows Recycle Bin), list, search, and inspect files and directories.
  A read returns at most `max_output` characters (40,000 by default; 0 turns the cap off)
  and says which line offset continues it; use `offset`/`limit` to page through a larger file.
- `Scrape`: To scrape the entire webpage for information.
- `MultiSelect`: Select multiple items (files, folders, checkboxes) with optional Ctrl key. Uses bulk label-to-coordinate resolution when labels are provided.
- `MultiEdit`: Enter text into multiple input fields at specified coordinates. Uses bulk label-to-coordinate resolution when labels are provided.
- `Clipboard`: Read or set Windows clipboard content.
- `Process`: List running processes or terminate them by PID or name.
- `Notification`: Send a Windows toast notification with `title` and `message`, and an optional `app_id` (Windows AppUserModelID) to attribute it to another app. See below.
- `Registry`: Read, write, delete, or list Windows Registry values and keys.

### Toast notifications

`Notification` needs only `title` and `message`:

```json
{
  "name": "Notification",
  "arguments": {
    "title": "Windows-MCP",
    "message": "Task complete"
  }
}
```

Windows shows a toast from a desktop program only under a registered AppUserModelID,
such as the AppID of an app in the Start menu. Without `app_id` (or with an empty one), the toast is sent as
Windows PowerShell, whose Start menu shortcut ships with Windows 10 and 11:
`{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe`.
Windows PowerShell is also the program that sends the toast, and the server registers
nothing. If notifications from Windows PowerShell are turned off in Windows Settings,
pass another `app_id`.

To attribute the toast to another app, pass its AppUserModelID in `app_id`. To find
the IDs on the target machine, run this in PowerShell (or via the `PowerShell` tool):

```powershell
Get-StartApps | Select-Object Name, AppID
```

Use the `AppID` value, not the app's display name. For example, if the list includes
`Microsoft.Windows.Explorer`, an MCP tool call is:

```json
{
  "name": "Notification",
  "arguments": {
    "title": "Windows-MCP",
    "message": "Task complete",
    "app_id": "Microsoft.Windows.Explorer"
  }
}
```


### Capturing one window

`Screenshot` and `Snapshot` take `window`: a window handle, process ID, process name or title. Small
mistakes are fine, and if several windows match, the main window is captured and the others are named.

- The window draws itself (`PrintWindow`), so it may be covered by other windows or minimized. A minimized window stays minimized. If it cannot render useful content, the tool reports this.
- A completely covered browser may stop drawing, so its picture can be out of date. The answer says so.
- Open menus and drop-down lists of the window are in the picture. A dialog is not: it is a window of its own. Find it in the window list
  of `Screenshot`, where `Owner` names the window it belongs to, and pass its handle.
- `Screenshot Region` is the window's position. The usual `Screenshot Origin` and `Screenshot Coordinate Scale`
  lines turn image pixels into click coordinates. A minimized window has none.
- `Snapshot` lists the elements of this window only, and only those a click reaches: elements behind another
  window are left out.
- A program that has stopped responding does not block the call. If its window is fully visible, its last
  picture is returned, otherwise the answer says that the program is not answering.
- A window that does not draw itself is copied from the screen, only when its frame fits on one display and no other visible window overlaps it.

`window` cannot be combined with `display`, `region` or `ocr`.

## 🤝 Connect with Us
Stay updated and join our community:

- 📢 Follow us on [X](https://x.com/CursorTouch) for the latest news and updates

- 💬 Join our [Discord Community](https://discord.com/invite/Aue9Yj2VzS)

## Star History

[![Star History Chart](https://star-history.dera.page/svg?repos=CursorTouch/Windows-MCP&type=Date)](https://star-history.dera.page/#CursorTouch/Windows-MCP&Date)

## 🛠️ Maintainers

- [@Jeomon](https://github.com/Jeomon) — creator
- [@tanishqbaweja](https://github.com/tanishqbaweja) — maintainer
- [@CJstate](https://github.com/CJstate) — maintainer
- [@thirawat27](https://github.com/thirawat27) — maintainer

## 👥 Contributors

Thanks to all the amazing people who have contributed to Windows-MCP! 🎉

<a href="https://github.com/CursorTouch/Windows-MCP/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=CursorTouch/Windows-MCP" />
</a>

We appreciate every contribution, whether it's code, documentation, bug reports, or feature suggestions. Want to contribute? Check out our [Contributing Guidelines](CONTRIBUTING.md)!

## 🔒 Security

**Important**: Windows-MCP operates with full system access and can perform irreversible operations. Please review our comprehensive security guidelines before deployment.

For detailed security information, including:
- Tool-specific risk assessments
- Deployment recommendations
- Vulnerability reporting procedures
- Compliance and auditing guidelines

Please read our [Security Policy](SECURITY.md).

## 📊 Telemetry

Windows-MCP collects usage data to help improve the MCP server. No personal information, no tool arguments, no outputs are tracked.

To disable telemetry, set `ANONYMIZED_TELEMETRY` to `false` in your MCP client configuration:

```json
{
  "mcpServers": {
    "windows-mcp": {
      "command": "uvx",
      "args": [
        "windows-mcp",
        "serve"
      ],
      "env": {
        "ANONYMIZED_TELEMETRY": "false"
      }
    }
  }
}
```

See the [Environment Variables](#-environment-variables) section for the full list of configurable options.

For detailed information on what data is collected and how it is handled, please refer to the [Telemetry and Data Privacy](SECURITY.md#telemetry-and-data-privacy) section in our Security Policy.

## 📝 Limitations

- Selecting specific sections of the text in a paragraph, as the MCP is relying on a11y tree. (⌛ Working on it.)
- `Type-Tool` is meant for typing text, not programming in IDE because of it types program as a whole in a file. (⌛ Working on it.)
- This MCP server can't be used to play video games 🎮.

## 🪪 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE.md) file for details.

## 🙏 Acknowledgements

Huge thanks to the maintainers and contributors of these libraries for their outstanding work and open-source spirit.

## 🤝Contributing

Contributions are welcome! Please see [CONTRIBUTING](CONTRIBUTING.md) for setup instructions and development guidelines.

Made with ❤️ by [CursorTouch](https://github.com/CursorTouch)

## Citation

```bibtex
@software{
  author       = {Jeomon George},
  title        = {Windows-MCP: Lightweight open-source project for integrating LLM agents with Windows},
  year         = {2024},
  publisher    = {GitHub},
  url={https://github.com/CursorTouch/Windows-MCP}
}
```
