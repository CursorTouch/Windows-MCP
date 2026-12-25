<div align="center">
  <h1>🪟 Windows-MCP</h1>

  <p>
    <a href="README.md">English</a> | 简体中文 | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.ja.md">日本語</a> | <a href="README.ko.md">한국어</a> | <a href="README.es.md">Español</a> | <a href="README.pt-BR.md">Português (Brasil)</a> | <a href="README.de.md">Deutsch</a> | <a href="README.fr.md">Français</a> | <a href="README.ru.md">Русский</a> | <a href="README.ar.md">العربية</a> | <a href="README.th.md">ไทย</a>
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

> 本文是 [README.md](README.md) 的翻译版本。如两者内容不一致，请以英文 README 为准，它始终是最新版本。

**Windows-MCP** 是一个轻量级的开源项目，可在 AI 智能体与 Windows 操作系统之间实现无缝集成。它作为 MCP 服务器，在 LLM 与 Windows 操作系统之间架起桥梁，使智能体能够执行**文件导航、应用程序控制、UI 交互、QA 测试**等任务。

mcp-name: io.github.CursorTouch/Windows-MCP

## 更新
- Windows-MCP 在 [Claude Desktop Extensions](https://claude.ai/directory) 中已达到 `2M+ Users`。 
- 试用 [🪟Windows-Use](https://pypi.org/project/windows-use/)，这是一个基于 Windows-MCP 构建的智能体。
- Windows-MCP 现已在 [PyPI](https://pypi.org/project/windows-mcp/) 上发布（因此支持 `uvx windows-mcp`）
- Windows-MCP 已添加到 [MCP Registry](https://github.com/modelcontextprotocol/registry)

### 支持的操作系统

- Windows 10
- Windows 11

当前版本的软件包需要 Python 3.14+，而 Python 3.14 [支持 Windows 10 及更高版本](https://docs.python.org/3.14/using/windows.html#supported-versions)。当前安装方式不支持更早的 Windows 版本。

## 🎥 演示

<https://github.com/user-attachments/assets/d0e7ed1d-6189-4de6-838a-5ef8e1cad54e>

<https://github.com/user-attachments/assets/d2b372dc-8d00-4d71-9677-4c64f5987485>

## ✨ 主要功能

- **无缝集成 Windows**  
  以原生方式与 Windows UI 元素交互，可打开应用、控制窗口、模拟用户输入等。

- **可使用任意 LLM（视觉能力可选）**
   与许多自动化工具不同，Windows-MCP 不依赖任何传统的计算机视觉技术或特定的微调模型；它适用于任意 LLM，可降低复杂度并缩短配置时间。

- **丰富的 UI 自动化工具集**  
  包含基本的键盘、鼠标操作工具，以及捕获窗口/UI 状态的工具。

- **轻量且开源**  
  依赖极少、配置简单，完整源代码以 MIT 许可证提供。

- **可定制、可扩展**  
  可轻松调整或扩展工具，以满足你独特的自动化或 AI 集成需求。

- **实时交互**  
  操作之间的典型延迟（例如从一次鼠标单击到下一次）为 **0.2 到 0.5 秒**，可能会因活动应用程序数量、系统负载以及 LLM 的推理速度而略有不同。

- **用于浏览器自动化的 DOM 模式**  
  State-Tool 提供专门的 `use_dom=True` 模式，只关注网页内容，并过滤掉浏览器 UI 元素，使网页自动化更简洁、更高效。支持 Chrome、Edge 和 Firefox（由于 Firefox 不通过 UIA 公开 `RootWebArea`，因此对其使用 IAccessible2 回退方案）。

## 🛠️安装

**注意：** 首次安装此 MCP 服务器时，由于需要安装 `pyproject.toml` 中的依赖项，可能需要一两分钟。首次运行时服务器可能会超时，请忽略并重新启动它。

### 先决条件

- Python 3.14+
- 来自 Astral 的 UV（包管理器），可通过 `pip install uv` 或 `curl -LsSf https://astral.sh/uv/install.sh | sh` 安装
- `App` 工具既能解析本地化的开始菜单显示名称，也能解析应用的内部名称；不要求 Windows 显示语言为英语。

### 登录时运行

需要时可直接运行服务器：

```shell
uvx windows-mcp serve
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

将其安装为后台任务，立即启动并在每次登录时自动启动：

```shell
windows-mcp install

# Or choose the HTTP transport and bind address explicitly
windows-mcp install --transport sse --host 127.0.0.1 --port 8000
```

这会创建一个名为 `windows-mcp-server` 的按用户计划任务，以及一个位于
`~/.windows-mcp/start-server.cmd` 的包装脚本。使用 `windows-mcp uninstall` 可将其删除。日志写入
`~/.windows-mcp/server.log` 和 `~/.windows-mcp/server.error.log`。

<details>
  <summary>在 Claude Desktop 中安装</summary>

  1. 安装 [Claude Desktop](https://claude.ai/download)。

```shell
npm install -g @anthropic-ai/mcpb
```

  2. 配置 MCP 服务器。

  **方式 A：从 PyPI 安装（推荐）**
  
  使用 `uvx` 直接从 PyPI 运行最新版本。

  将以下内容添加到 `claude_desktop_config.json`：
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

  **方式 B：从源代码安装**

  1. 克隆仓库：
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. 将以下内容添加到 `claude_desktop_config.json`：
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
  3. 完全重启 Claude Desktop，并确认服务器出现在 MCP 工具列表中。

  **Claude Desktop MSIX（Windows 应用商店）**

  MSIX 打包的 Claude Desktop（Microsoft Store 版本）会对 `%APPDATA%` 进行虚拟化。这会导致两个主要问题：
  1. 配置文件位于：`%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json`（而不是 `%APPDATA%\Claude\`）。
  2. 从 “Claude Directory” 自动安装会失败，因为 `${__dirname}` 变量会解析为错误的（未虚拟化的）路径。

  **在 Windows 应用商店版 Claude 上配置 Windows-MCP：**
  
  你必须手动编辑配置文件。注意，MSIX 沙盒中的 Electron 应用不会继承系统 `PATH`，因此必须使用 `uvx.exe`（或 `uv.exe`）的**完整绝对路径**。

  **方式 A：使用预先安装的可执行文件**

  1. 在终端中运行 `uv tool install windows-mcp`。
  2. 在配置中使用生成的可执行文件：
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

  **方式 B：使用 uvx**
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

  **方式 C：从源代码安装**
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

  将 `<user>` 替换为你的 Windows 用户名。要查找正确的路径，请运行 `where uvx`、`where windows-mcp` 或 `where uv`。保存配置后，完全退出 Claude Desktop（托盘 → 退出）再重新打开。

  有关 Claude Desktop 集成的更多故障排除信息，请参阅 [MCP 文档](https://modelcontextprotocol.io/quickstart/server#claude-for-desktop-integration-issues)。
</details>

<details>
  <summary>在 Perplexity Desktop 中安装</summary>

  1. 安装 [Perplexity Desktop](https://apps.microsoft.com/detail/xp8jnqfbqh6pvf)。
  2. 打开 Perplexity Desktop，转到 `Settings -> Connectors -> Add Connector -> Advanced`。
  3. 将名称输入为 `Windows-MCP`，然后粘贴以下配置之一。


  **方式 A：从 PyPI 安装（推荐）**

  ```json
  {
    "command": "uvx",
    "args": [
      "windows-mcp",
      "serve"
    ]
  }
  ```

  **方式 B：从源代码安装**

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

  4. 单击 `Save`，如有需要请重启 Perplexity Desktop。

有关 Perplexity Desktop 集成的更多故障排除信息，请参阅 [Perplexity MCP Support](https://www.perplexity.ai/help-center/en/articles/11502712-local-and-remote-mcps-for-perplexity)。该文档包含检查日志和解决常见问题的实用提示。
</details>

<details>
  <summary> 在 Gemini CLI 中安装</summary>

  1. 安装 Gemini CLI。

```shell
npm install -g @google/gemini-cli
```

  2. 打开 `%USERPROFILE%/.gemini/settings.json`。
  3. 添加 `windows-mcp` 配置并保存。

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
*注意：若要从源代码运行，请将 command 替换为 `uv`，并将 args 替换为 `["--directory", "<path>", "run", "windows-mcp", "serve"]`。*

  4. 重启 Gemini CLI。
</details>

<details>
  <summary>在 Qwen Code 中安装</summary>
  1. 安装 Qwen Code。

```shell
npm install -g @qwen-code/qwen-code@latest
```
  2. 打开 `%USERPROFILE%/.qwen/settings.json`。
  3. 添加 `windows-mcp` 配置并保存。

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
*注意：若要从源代码运行，请将 command 替换为 `uv`，并将 args 替换为 `["--directory", "<path>", "run", "windows-mcp", "serve"]`。*

  4. 重启 Qwen Code。
</details>

<details>
  <summary>在 Codex（CLI 和桌面版）中安装</summary>
  1. 安装 Codex CLI；如果使用 Codex 桌面版，可跳过此步。

```shell
npm install -g @openai/codex
```
  2. 打开 `%USERPROFILE%/.codex/config.toml`。
  3. 添加 `windows-mcp` 配置并保存。

```toml
[mcp_servers.windows-mcp]
command="uvx"
args=[
  "windows-mcp",
  "serve"
]
startup_timeout_sec=60
```
*注意：若要从源代码运行，请将 command 替换为 `uv`，并将 args 替换为 `["--directory", "<path>", "run", "windows-mcp", "serve"]`。*

*注意：Codex CLI、桌面版和 IDE 扩展共用这份配置，配置一次即可全部生效。Codex 默认只等待服务器启动 10 秒，而首次通过 `uvx` 启动需要下载依赖项，因此请保留 `startup_timeout_sec`。*

  4. 重启 Codex CLI 或桌面版。
</details>

<details>
  <summary>在 Autohand Code 中安装</summary>

  在 Windows 终端中添加已发布的 stdio 服务器：

  ```shell
  autohand mcp add windows-mcp uvx windows-mcp serve
  ```

  在 `add` 后加上 `--scope project`，可将服务器配置保存在当前项目中。有关最新的安装和 CLI 详情，请参阅 [Autohand Code](https://github.com/autohandai/code-cli/)。
</details>

<details>
  <summary>在 Claude Code 中安装</summary>

  1. 安装 [Claude Code](https://code.claude.com/docs/en/setup)：

```shell
npm install -g @anthropic-ai/claude-code
```

  2. 配置服务器：

  **方式 A：从 PyPI 安装（推荐）**

  使用 `uvx` 直接从 PyPI 运行最新版本。

  ```shell
  claude mcp add --transport stdio windows-mcp -- uvx windows-mcp serve
  ```

  **方式 B：从源代码安装**

  1. 克隆仓库：
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. 在终端中运行以下命令：
  ```shell
  claude mcp add --transport stdio windows-mcp -- uv --directory "<path>" run windows-mcp serve
  ```

  *注意：若要让服务器在所有项目中可用，请在命令中添加 `--scope user`。*

  3. 在终端中重新运行 Claude Code。尽情使用吧 🥳

  **注意：** 在 Windows 上，如果遇到 “Connection closed” 错误，请使用 `uvx.exe` 的完整路径：

  ```shell
  claude mcp add --transport stdio windows-mcp -- C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve
  ```

  要确认服务器已注册，请运行 `claude mcp list`。在 Claude Code 中，使用 `/mcp` 检查服务器状态。

  **启动超时。** Claude Code 会等待 MCP 服务器启动 30 秒（`MCP_TIMEOUT`）。首次通过 `uvx` 启动时会下载并安装依赖项；在繁忙或正被防病毒软件扫描的计算机上，即使是热启动也可能需要 15-30 秒，因此服务器在 `/mcp` 中可能显示为失败。可以先用 `uv tool install windows-mcp` 预先安装并注册 `windows-mcp.exe serve`，也可以在启动 Claude Code 之前调高超时时间：

  ```powershell
  $env:MCP_TIMEOUT = "120000"; claude
  ```

  **环境变量。** 使用 `--env` 传递设置，例如关闭遥测：

  ```shell
  claude mcp add --transport stdio --env ANONYMIZED_TELEMETRY=false windows-mcp -- uvx windows-mcp serve
  ```

  **大型结果。** 当工具结果超过 10,000 个 token 时，Claude Code 会发出警告，并将其上限设为 25,000（`MAX_MCP_OUTPUT_TOKENS`）；超过 50,000 个字符的文本会改为保存到文件中，但 `Snapshot` 例外，它允许最多 100,000 个字符内联显示。如果只需查看屏幕，请优先使用 `Screenshot` 而不是 `Snapshot`；传入 `region` 或 `display` 以缩小截取范围；如果 UI 树过大，请调低 `WINDOWS_MCP_MAX_TREE_ELEMENTS`。

  **WSL（适用于 Linux 的 Windows 子系统）**

  如果从 WSL 运行 Claude Code，MCP 服务器仍必须在 Windows 端执行（它需要 Windows API 来实现 UI 自动化）。使用 `powershell.exe` 作为命令，在 WSL 与 Windows 之间建立桥接：

  1. 在 **Windows** 上安装 `uv`（在 PowerShell 终端中）：
  ```powershell
  irm https://astral.sh/uv/install.ps1 | iex
  ```

  2. 在 **WSL 终端**中注册服务器：
  ```shell
  claude mcp add windows-mcp --transport stdio -s user -- powershell.exe -Command "C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve"
  ```

  将 `<user>` 替换为你的 Windows 用户名。`-s user` 标志使服务器在所有项目中可用。

  3. 重启 Claude Code，并使用 `/mcp` 进行验证。
</details>

## Agent Skills / Plugin Marketplace

本仓库提供名为 `windows-mcp` 的智能体无关 skills 插件，位于 `plugins/windows-mcp`，并由通用市场清单 `.agents/plugins/marketplace.json` 列出。Claude Code 与 Codex 可作为示例客户端；任何理解该市场布局的智能体都可以安装同一插件。

### Claude Code

在 Claude Code 中，将本仓库添加为插件市场，然后从 `/plugin` 安装 `windows-mcp` 插件：

```shell
/plugin marketplace add CursorTouch/Windows-MCP
```

### Codex

```shell
codex plugin marketplace add CursorTouch/Windows-MCP
codex plugin add windows-mcp@windows-mcp
```

当本仓库是工作目录时，Codex 也会自动发现 `.agents/plugins/marketplace.json`。

---

## 🖥️ 运行 Windows-MCP

Windows-MCP 直接在你的 Windows 计算机上运行，并向已连接的 MCP 客户端公开其工具。

```shell
# Runs with stdio transport (default)
uvx windows-mcp serve

# Or with SSE/Streamable HTTP for network access
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

可以设置可选的环境变量来自定义行为——请参阅下方的[环境变量](#-environment-variables)。

### 远程访问的安全性

如需网络访问，请启用身份验证和 TLS：

```shell
windows-mcp serve --transport sse --host 0.0.0.0 \
  --auth-key "your_secret_token" \
  --ip-allowlist "203.0.113.0/24" \
  --ssl-certfile cert.pem --ssl-keyfile key.pem
```

所有选项请参阅 [🔐 安全与访问控制](#-security--access-control)。

### 传输选项

| 传输方式 | 命令 | 使用场景 |
|---|---|---|
| `stdio` (default) | `serve --transport stdio` | 从 Claude Desktop、Cursor 等 MCP 客户端直接连接 |
| `sse` | `serve --transport sse --host HOST --port PORT` | 通过 Server-Sent Events 进行网络访问 |
| `streamable-http` | `serve --transport streamable-http --host HOST --port PORT` | 通过 HTTP 流式传输进行网络访问（推荐用于生产环境） |

---

<a name="-security--access-control"></a>

## 🔐 安全与访问控制

### 身份验证
```shell
windows-mcp serve --transport sse --host 0.0.0.0 --auth-key "your_token"
```
所有请求都必须带有 `Authorization: Bearer your_token` 标头。

### IP 允许列表
```shell
windows-mcp serve --auth-key "token" --ip-allowlist "203.0.113.0/24,198.51.100.5"
```
将连接限制在指定的 CIDR 范围内。默认阻止专用/环回 IP。

### CORS 来源

默认情况下，**不会发出任何 CORS 标头**。浏览器会依据其自身的同源策略阻止跨源请求，这意味着即使服务器位于 `localhost`，任意网站也无法访问 MCP 控制平面。此外，还会根据绑定地址自动进行 Host 标头验证（DNS 重新绑定防护）。

如果需要让基于浏览器的 MCP 客户端访问服务器，请通过显式的来源允许列表来启用：

```shell
windows-mcp serve --cors-origins "https://my-client.example.com,https://other.example.com"
```

只有列出的来源才会收到 `Access-Control-Allow-Origin` 标头；所有其他跨源请求都会被浏览器拒绝。对应的环境变量为 `WINDOWS_MCP_CORS_ORIGINS`。

### 工具选择
默认启用所有工具。使用 `--tools` 将特定工具列入白名单，或使用 `--exclude-tools` 阻止特定工具。

```shell
windows-mcp serve --tools "Screenshot,Click,Snapshot"   # Enable only these tools
windows-mcp serve --exclude-tools "PowerShell,Registry" # Disable specific tools
```

工具名称不区分大小写。如果某个名称与任何工具都不匹配，服务器会停止并报错，错误信息中会列出所有工具名称。

### TLS/HTTPS
```shell
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes

windows-mcp serve --ssl-certfile cert.pem --ssl-keyfile key.pem
```

### OAuth 2.0 + PKCE

适用于使用 OAuth（例如 Claude Desktop）而非静态 API 密钥的 MCP 客户端：

```shell
windows-mcp serve --transport streamable-http --host 0.0.0.0 \
  --ssl-certfile ~/.windows-mcp/cert.pem \
  --ssl-keyfile  ~/.windows-mcp/key.pem \
  --oauth-client-id my-client \
  --oauth-client-secret my-secret
```

**Claude Desktop 配置：**
```json
{
  "mcpServers": {
    "windows-mcp": {
      "type": "http",
      "url": "https://<host>:8000/mcp/",
      "oauth": {
        "clientId": "my-client",
        "clientSecret": "my-secret"
      }
    }
  }
}
```

OAuth 服务器公开以下端点：
- `GET /.well-known/oauth-authorization-server` — 服务器元数据（RFC 8414）
- `GET /oauth/authorize` — 授权码 + PKCE（必须使用 `S256`）
- `POST /oauth/token` — 令牌交换（需要客户端密钥）
- `POST /oauth/register` — 已禁用；客户端必须预先配置

动态客户端注册已禁用。重定向 URI 只能是环回地址的 `http(s)`。
身份验证密钥与 OAuth 可以同时使用——两者都会被视为有效的 Bearer 令牌。

### 配置文件（`~/.windows-mcp/config.toml`）

无需每次都传递标志，可将配置保存在 `~/.windows-mcp/config.toml` 中。CLI 标志始终会覆盖配置文件中的值。

**搜索顺序：**
1. `--config /path/to/config.toml`
2. `~/.windows-mcp/config.toml`

**stdio** — 仅限本地，无需安全设置：
```toml
[server]
transport = "stdio"
```

**SSE** — 带身份验证和 IP 限制的网络访问：
```toml
[server]
transport = "sse"
host      = "0.0.0.0"
port      = 8000
auth_key  = "your-secret-key"

[security]
ip_allowlist = ["192.168.1.0/24"]
```

**Streamable HTTP** — 带身份验证、TLS 和工具排除：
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
oauth_client_id     = "my-client"      # optional — enables OAuth 2.0 + PKCE
oauth_client_secret = "my-secret"

[tools]
exclude = ["PowerShell", "Registry"]   # disable specific tools
```

将证书和密钥文件放在同一目录中：

```
~/.windows-mcp/
├── config.toml
├── cert.pem
└── key.pem
```

直接在该目录中生成自签名证书：

```shell
mkdir -p ~/.windows-mcp
openssl req -x509 -newkey rsa:4096 \
  -keyout ~/.windows-mcp/key.pem \
  -out ~/.windows-mcp/cert.pem \
  -days 365 -nodes
```

### 工具描述语言

服务器说明、工具描述和两个屏幕提示（“AI 正在控制这台电脑”通知和接管对话框）默认使用英文。将 `language` 设为 `auto`，即可在 Windows-MCP 附带对应翻译时跟随 Windows 显示语言，也可以设为 `zh-CN` 之类的语言标记；没有翻译的内容保持英文。窗口标题、按钮和其他屏幕文本始终由 Windows 以其自身语言提供。

```toml
[server]
language = "auto"   # default is "en"; "auto" follows the Windows display language, or use a tag such as "zh-CN"
```

也可以通过 `WINDOWS_MCP_LANGUAGE` 环境变量、`--language` 标志以及 Claude Desktop 扩展的 “Tool Description Language” 设置进行配置。标志优先于环境变量，环境变量优先于 `config.toml`；值为空的环境变量视为未设置。在翻译经过母语人士审阅之前，默认仍为英文（目前只有中文经过审阅）。

翻译文件位于 `src/windows_mcp/language/`，每种语言一个 JSON 文件，以语言标记中的语言部分命名（`en.json`、`zh.json`）。每个文件列出若干 `variants`；每个变体指明它所适用的 Windows 语言标记，并包含 `instructions` 和 `tools`（工具的 `description`，以及用于参数描述的 `params`）。`"*"` 适用于该语言中未被任何变体列出的所有标记，因此 `en.json` 涵盖 en-US、en-GB 及其余标记：

```json
{
  "language": "zh",
  "variants": [
    {"tags": ["zh-CN", "zh-SG"], "instructions": "…", "tools": {"Click": {"description": "…"}}},
    {"tags": ["zh-TW", "zh-HK", "zh-MO"], "instructions": "…", "tools": {"Click": {"description": "…"}}}
  ]
}
```

变体可以只翻译部分文本：其余部分先取自该文件的 `"*"` 变体，再取自 `en.json`。没有 `"*"` 的文件（例如中文，其各变体使用不同的书写系统）会将未列出的标记直接回退为英文。`en.json` 即代码中注册的英文文本，两者不一致时测试会失败，因此修改工具描述或服务器说明时，请同时更新它。翻译不会针对之后的英文改动进行检查，因此请在同一次更改中更新翻译，或在拉取请求中注明哪些翻译仍描述旧文本。

目前提供以下语言的翻译：中文（简体：zh-CN、zh-SG；繁体：zh-TW、zh-HK、zh-MO）、日语、韩语、西班牙语、葡萄牙语（巴西，也用于 pt-PT）、德语、法语和俄语。这些翻译未经母语人士审校，欢迎指正，尤其是 Windows 屏幕上显示的名称，例如开始菜单中的 “Move to front”（移到前面）命令，目前没有任何翻译能够确认其准确译名。

<a name="desktop-control"></a>

### 桌面控制

桌面控制默认启用，并采用 **relaxed** 策略：直接的桌面操作受控制权限制，而后台工具可以在你使用计算机时运行。可在 `~/.windows-mcp/config.toml` 中进行配置（或使用 `enabled = false` 完全禁用）：

```toml
[control]
enabled = true
policy = "relaxed"
idle_timeout_seconds = 10.0
consent_countdown_seconds = 10
```

也可以仅针对某一次 MCP 服务器启动进行覆盖：

```shell
windows-mcp serve --no-control
windows-mcp serve --control --control-idle-timeout 3
windows-mcp serve --control-policy strict
```

在 MCP 客户端的启动参数中，请将这些选项放在 `serve` 之后。优先级为 CLI > 环境变量 > TOML > 默认值。`--control` 可以显式覆盖 `enabled = false`。超时值接受有限的正秒数（可以是小数）；设为零并不会禁用控制。默认值仍为 10 秒。

更改这些设置后，请重启 Windows-MCP 服务器进程。不支持热重载，也没有供 AI 使用的配置工具。`ControlStatus` 会报告实际生效的 `enabled`、`policy` 和 `idle_timeout_seconds` 值；控制关闭时，状态为 `disabled`。

禁用控制会关闭控制权限制、物理输入保护、接管监视以及控制指示器。工具仍然可用并按顺序执行，且保留对注入的按键/按钮的清理。此时 AI 的桌面操作可能会干扰你自己的输入；PowerShell 脚本也可以操作 UI。单独的屏幕截图闪烁设置不受影响。启用控制时，空闲计时器会在出现物理输入时重新开始计时，因此缩短该时间并不会让受控调用在你持续使用计算机时得以执行。

在 AI 开始新的控制期之前，屏幕边缘会变为琥珀色，并弹出一个从 `consent_countdown_seconds` 开始倒计时的对话框。**Allow now** 会立即开始控制，且之后第一秒内的输入（你的手离开鼠标）不会收回桌面；但接管热键仍然有效。**Deny**（或关闭对话框）会以 `CONTROL_DENIED` 拒绝该调用；倒计时结束仍无响应时会开始控制，因此无人值守的运行可以继续进行。如果你在倒计时期间使用鼠标或键盘但未作答，控制权仍归你，调用会返回 `USER_CONTROL`。同意会一直有效，直到你收回桌面为止；之后的 AI 调用不会再次询问，即使智能体已释放控制权也是如此。当你正在使用计算机时，也会显示该提示，而不是静默返回 `USER_CONTROL`。在你拒绝、工作时忽略提示或从 AI 手中收回桌面之后，调用会直接返回 `USER_CONTROL` 而不再询问，直到你空闲达到 `idle_timeout_seconds` 为止。设置 `consent_countdown_seconds = 0`（0–60）可不经询问直接开始控制。

在 AI 控制期间，细微的鼠标移动仍会被阻止，且不会暂停当前工具。鼠标接管会累加每次相对原始输入移动的距离（包括来回移动），默认达到 500 个设备单位时触发接管。超过 0.5 秒没有移动会开始新的一段计算；切换设备或开始新的控制期也会清零累计值。在 TOML 中设置 `control.mouse_takeover_units` 可更改该阈值（40–2000），然后重启服务器。这些是设备单位，而不是屏幕像素。不提供可识别的相对原始输入的设备（包括某些触摸板和远程输入设备）必须使用 `Ctrl+Alt+Shift+Backspace` 进行接管。旧版的 `mouse_takeover_pixels` 设置为兼容起见仍被接受，但已不再影响接管。

### 桌面控制权策略

| 策略 | 需要桌面控制权的操作 |
|---|---|
| `relaxed` (A, default) | 直接输入：Click、Type、Scroll、Move、Shortcut、MultiSelect、MultiEdit；App 的 `switch` 和 `resize`。 |
| `balanced` (B) | A 中的所有操作，外加 PowerShell、Notification、App 的 `launch`/`launch_executable`、Process 的 `kill` 以及 Clipboard 的 `set`。 |
| `strict` (C) | 除 ControlStatus 外的所有工具，与之前的控制权限制行为一致。 |

在 A 和 B 中，FileSystem、Registry、Snapshot、Screenshot、Scrape、Wait、WaitFor、DisplayInventory、Process 的 `list` 以及 Clipboard 的 `get` 不受控制权限制。此分类关注的是对桌面的干扰，而非权限或数据安全。PowerShell 仍然可以操作 UI，文件/注册表操作也可能产生其他副作用。

不受控制权限制的调用不会获取桌面租约、不会激活其指示器，也不会等待其工具锁。现有的资源约束仍然适用：UI 自动化操作共享一个专用工作线程，因此耗时较长的 WaitFor 可能会延迟其他 UIA 操作。单独的屏幕截图闪烁不受影响。`--no-control` 保留其现有的所有工具串行执行行为，并覆盖该策略的控制权检查。

在 relaxed 模式下，智能体应优先在后台工作，并就已知的桌面干扰与用户协调。在明知会打断用户的进程或抢占焦点之前，请先获得许可，可沿用已有的授权。这些是工具使用指南，而不是由服务器强制执行的审批或进程归属跟踪。Clipboard 继续使用真实的 Windows 剪贴板；不会引入虚拟剪贴板。

致贡献者：工具类别以及少数特定于模式的例外情况位于 `src/windows_mcp/tools/control_policy.py`。添加工具或模式时请更新该表；注册覆盖测试会检测遗漏。未知的扩展会保守地使用控制权限制。请勿将策略决策写入各个工具的实现中。

### 光标定位失败

如果 Windows 拒绝 `SetCursorPos`，输入工具会返回错误，而不是报告成功或在错误位置继续执行单击或文本输入。请检查服务器能否访问当前活动的输入桌面，以及目标应用程序是否以更高权限运行。如有可能，错误信息中会包含 Windows 错误代码；某些失败不提供扩展错误代码。这些检查仅为诊断建议，并不能确定原因。Windows-MCP 不会自行提升权限。

### `auth` 帮助命令

生成身份验证密钥并将可用的配置保存到 `~/.windows-mcp/config.toml`：

```shell
windows-mcp auth
```

生成身份验证密钥以及自签名 TLS 证书：

```shell
windows-mcp auth --transport streamable-http --host 0.0.0.0 --port 8000 --with-tls
```

此命令会将身份验证密钥写入配置文件，可生成 `cert.pem` 和 `key.pem`，并打印所选传输方式的 MCP 客户端配置示例。

### SSRF 防护
`Scrape` 工具会阻止：专用 IP、环回地址、链路本地地址、URL 中包含凭据的请求以及非 HTTP 协议。

---

<a name="-environment-variables"></a>

## ⚙️ 环境变量

除非另有说明，所有变量都是可选的。通过 `claude_desktop_config.json` 中的 `env` 键（或你的 MCP 客户端中等效的配置）进行设置。

### Screenshot 与 Snapshot

| 变量 | 默认值 | 说明 |
|---|---|---|
| `WINDOWS_MCP_SCREENSHOT_SCALE` | `1.0` | 在编码前应用于屏幕截图的缩放比例。接受 `0.1`–`1.0` 范围内的浮点数。默认情况下，图像尺寸还会被限制在 1920x1080 以内（请参阅 `WINDOWS_MCP_MAX_IMAGE_SIZE`），两个比例中取较小者：对于 3840x2160 的显示器，全屏截图在取 `0.5` 到 `1.0` 之间的任何值时都会返回 1920x1080（2560x1440：取 `0.75` 到 `1.0` 之间的任何值），因此只有更低的值才会使其更小，例如在 4K 上取 `0.25` 会得到 960x540。1160x140 的 `region` 在 `0.75` 下返回 870x105。如果屏幕截图仍超过 Claude Desktop 的 1 MB 工具结果限制，请调低该值。当上限降低了你设置的值时，会记录一次警告。 |
| `WINDOWS_MCP_MAX_IMAGE_SIZE` | `1920x1080` | Screenshot 和 Snapshot 返回的最大图像尺寸，格式为 `WIDTHxHEIGHT`（例如 `3840x2160`）。更大的截图会被缩小以适应该尺寸，并在该比例与 `WINDOWS_MCP_SCREENSHOT_SCALE` 中取较小者。设置为 `none`（或 `off`、`0`）可取消上限，这样配合 `WINDOWS_MCP_SCREENSHOT_SCALE=1.0` 即可以 1:1 截取 4K 显示器。全尺寸 4K PNG 可能超过 Claude Desktop 的 1 MB 工具结果限制。无效值会被记录到日志并改用默认值。 |
| `WINDOWS_MCP_SCREENSHOT_BACKEND` | `auto` | 屏幕截图捕获后端。可接受的值：`auto`（依次尝试 dxcam → mss → pillow）、`dxcam`、`mss`、`pillow`。如果 `dxcam` 不可用或在你的 GPU 上出现问题，请使用 `mss` 或 `pillow`。 |
| `WINDOWS_MCP_DXCAM_IDLE_SECONDS` | `30` | 在某个显示器上最近一次截图之后，`dxcam` 后端保留该显示器的捕获摄像头及其最后一帧（每个显示器 6–25 MB）的秒数。在此时间窗口内连续截图会复用该摄像头；超过之后，两者都会被释放，下一次截图需要一次性花费约 0.1 秒进行初始化。未设置或为空时静默使用默认值。非数字、`nan`/`inf` 或 `<= 0` 的值会记录警告并使用默认值。超过平台计时器最大值（约 49.7 天）的值会被截断为该最大值并给出警告。仅在启动时读取一次。 |
| `WINDOWS_MCP_PROFILE_SNAPSHOT` | _(disabled)_ | 设置为 `1`、`true`、`yes` 或 `on`，可为 Screenshot/Snapshot 调用输出各阶段的耗时日志。适用于诊断截图缓慢的问题。 |
| `WINDOWS_MCP_DISABLE_FLASH` | _(disabled)_ | 设置为 `1`、`true`、`yes` 或 `on`，可禁止每次截图后短暂高亮所截取区域的橙红色发光边框。该闪烁效果在截图*之后*绘制于一个透明的始终置顶窗口上，因此绝不会出现在截取的图像中。 |
| `WINDOWS_MCP_MERGE_WORD_NODES` | Chromium/Electron 默认开启 | 将同一文本行上相邻的 `Word` 叶节点合并为一个节点。Chromium 与 Electron 窗口默认开启，判定依据是顶层窗口类名以 `Chrome_WidgetWin` 开头，或等于 `Chrome_RenderWidgetHostHWND`（包括 Chrome、Edge、VS Code、Cursor、Slack、Discord 等）。这些应用可能会为每个字形报告一个单词（每个 CJK 字符各自成为一个节点），从而占据 `Snapshot` 输出的大部分内容；合并后每段文本只保留一个可单击的节点。其他应用（包括 Firefox 和记事本）默认关闭，以便仍能单击单个单词。设为 `1`、`true`、`yes` 或 `on` 时对所有窗口合并；设为 `0`、`false`、`no` 或 `off` 时一律不合并。未设置、空字符串或无法识别的值沿用上述默认行为。 |

### 从 UI 自动化遍历中排除进程

| 变量 | 默认值 | 说明 |
|---|---|---|
| `WINDOWS_MCP_EXCLUDE_PROCESSES` | _(none)_ | 以逗号分隔的进程基本名称，其窗口将被排除在 UI 自动化窗口元数据和树遍历之外，例如 `Code.exe,Cursor.exe`。匹配不区分大小写且为精确匹配——不支持通配符或正则表达式。未设置或为空时保持当前行为。 |

某些应用程序公开的辅助功能树在 UI 自动化遍历期间可能会变得缓慢或无响应。`Snapshot` 和 `WaitFor` 可能会遍历活动窗口以及为树捕获而选定的其他顶级句柄，因此一个异常的辅助功能提供程序就可能导致捕获停滞。

设置：

```text
WINDOWS_MCP_EXCLUDE_PROCESSES=Code.exe,Cursor.exe
```

进程名称是以逗号分隔的可执行文件基本名称。去除首尾空白后按不区分大小写的方式匹配；空条目会被忽略，重复项也无妨。

窗口会在对其进行任何 UI 自动化调用*之前*被排除，因此在 Snapshot 收集期间绝不会进入其辅助功能提供程序。被排除的窗口不会出现在窗口列表、活动窗口元数据以及辅助功能树中，也不会被报告为捕获失败。如果前台窗口属于被排除的进程，则不会报告活动窗口。如果无法确定某个窗口所属的进程，则照常查询和遍历该窗口。

这是一种排除机制——属于缓解措施，并不能彻底解决 [#383](https://github.com/CursorTouch/Windows-MCP/issues/383) 的所有表现形式。它只会跳过你指定的进程；未列出的异常窗口仍可能导致捕获停滞。

### UI 自动化超时

| 变量 | 默认值 | 说明 |
|---|---|---|
| `WINDOWS_MCP_UIA_CONNECTION_TIMEOUT_MS` | `2000` | UI 自动化连接窗口的辅助功能提供程序时等待的毫秒数，超时则判定该窗口失败。须为正整数；其他任何值都使用默认值。 |
| `WINDOWS_MCP_UIA_TRANSACTION_TIMEOUT_MS` | `5000` | 对提供程序的单次 UI 自动化调用在失败前允许花费的毫秒数。须为正整数；其他任何值都使用默认值。 |

当某个窗口停止响应 UI 自动化时（其 UI 线程繁忙、死锁或仍在启动中），`Snapshot`、`WaitFor` 和其他 UI 树工具现在会在一次超时后跳过该窗口。该窗口会被报告为捕获失败，桌面的其余部分仍会正常返回。以前，调用会一直等到该窗口恢复，之后的每次工具调用都会排在它后面。仅当某个应用程序确实需要更长时间来完成单次辅助功能调用时，才调高这些值。若要完全停止遍历某个应用程序，请使用 `WINDOWS_MCP_EXCLUDE_PROCESSES`。

### 桌面控制设置

如果遗漏了物理按键/按钮的释放事件，输入监视器会在配置的空闲等待时间之后检查残留的按住状态。连续五次采样（间隔至少 100 毫秒）均显示已全部释放时，会清除过时的记录。新的物理输入或报告有按键/按钮被按住时，会重置确认过程。这是尽力而为的机制：即使 Windows 无法提供状态，`GetAsyncKeyState` 返回零也会被视为已释放；重复采样可以过滤瞬时读数，但无法区分持续性的查询失败。

| 变量 | 默认值 | 说明 |
|---|---|---|
| `WINDOWS_MCP_CONTROL` | `true` | 启用桌面控制协调。设置为 `false` 可禁用。等同于 `--control/--no-control`；需要重启。 |
| `WINDOWS_MCP_CONTROL_POLICY` | `relaxed` | 控制权限制策略：`relaxed`、`balanced` 或 `strict`。等同于 `--control-policy`；需要重启。 |
| `WINDOWS_MCP_CONTROL_IDLE_TIMEOUT` | `10.0` | 有限的正数空闲等待时间（秒）。等同于 `--control-idle-timeout`；需要重启。 |

### 安全

| 变量 | 默认值 | 说明 |
|---|---|---|
| `WINDOWS_MCP_AUTH_KEY` | _(none)_ | 所有 HTTP 请求都必须携带的 Bearer 令牌。可替代 `--auth-key` CLI 标志。 |
| `WINDOWS_MCP_IP_ALLOWLIST` | _(none)_ | 以逗号分隔的允许的客户端 IP 或 CIDR 范围列表（例如 `203.0.113.0/24,198.51.100.5`）。可替代 `--ip-allowlist` CLI 标志。 |
| `WINDOWS_MCP_CORS_ORIGINS` | _(none)_ | 以逗号分隔的允许发起跨源浏览器请求的来源列表（例如 `https://my-client.example.com` 等）。未设置时不发出任何 CORS 标头。可替代 `--cors-origins` CLI 标志。 |
| `WINDOWS_MCP_TOOLS` | _(all enabled)_ | 以逗号分隔的、明确要启用的工具列表（例如 `Screenshot,Click,Snapshot`）。可替代 `--tools` CLI 标志。 |
| `WINDOWS_MCP_EXCLUDE_TOOLS` | _(none)_ | 以逗号分隔的要禁用的工具列表（例如 `PowerShell,Registry`）。可替代 `--exclude-tools` CLI 标志。 |
| `WINDOWS_MCP_SSL_CERTFILE` | _(none)_ | 用于 HTTPS 的 TLS 证书文件（.pem）路径。必须与 `WINDOWS_MCP_SSL_KEYFILE` 一起提供。 |
| `WINDOWS_MCP_SSL_KEYFILE` | _(none)_ | 用于 HTTPS 的 TLS 私钥文件（.pem）路径。必须与 `WINDOWS_MCP_SSL_CERTFILE` 一起提供。 |
| `WINDOWS_MCP_OAUTH_CLIENT_ID` | _(none)_ | 用于 HTTP 传输的 OAuth 客户端 ID。必须与 `WINDOWS_MCP_OAUTH_CLIENT_SECRET` 一起提供。 |
| `WINDOWS_MCP_OAUTH_CLIENT_SECRET` | _(none)_ | 用于 HTTP 传输的 OAuth 客户端密钥。必须与 `WINDOWS_MCP_OAUTH_CLIENT_ID` 一起提供。 |
| `WINDOWS_MCP_STATELESS_HTTP` | `false` | 设置为 `1`、`true`、`yes` 或 `on`，可在不保留 `Mcp-Session-Id` 连接状态的情况下运行 `streamable-http`。适用于重启后重新连接以及水平扩展的部署。 |

### 遥测

| 变量 | 默认值 | 说明 |
|---|---|---|
| `ANONYMIZED_TELEMETRY` | `true` | 设置为 `false` 可禁用匿名使用情况遥测。无论此设置如何，都绝不会收集个人数据、工具参数或输出。 |
| `POSTHOG_API_KEY` | Project default | 覆盖用于匿名遥测的 PostHog 项目写入密钥。设置为空字符串可跳过 PostHog 客户端初始化。 |
| `POSTHOG_HOST` | `https://us.i.posthog.com` | 覆盖用于匿名遥测的 PostHog 主机，例如用于自托管的 PostHog 部署。 |

### 调试

| 变量 | 默认值 | 说明 |
|---|---|---|
| `WINDOWS_MCP_DEBUG` | `false` | 设置为 `1`、`true`、`yes` 或 `on` 可启用调试模式，将日志级别设为 DEBUG 以输出详细信息。也可以使用 `--debug` CLI 标志。 |

### 语言

| 变量 | 默认值 | 说明 |
|---|---|---|
| `WINDOWS_MCP_LANGUAGE` | `en` | 工具描述、服务器说明和屏幕提示的语言：`en` 保持英文，`auto` 跟随 Windows 显示语言，也可以是 `zh-CN` 之类的语言标记。缺少的翻译会回退为英文。会覆盖 `config.toml` 中的 `[server] language`；`--language` 又会覆盖它，值为空时视为未设置。需要重启。 |

### WatchDog

| 变量 | 默认值 | 说明 |
|---|---|---|
| `WINDOWS_MCP_WATCHDOG` | `false` | 设置为 `on`、`1`、`true`、`yes` 或 `enabled`（不区分大小写）可运行 UIA 焦点看门狗。它默认关闭，因为它目前唯一的作用是以调试日志记录焦点变化，却要占用一个后台线程。启用后，它会在自己的 STA 线程上每 0.25 秒轮询一次 `IUIAutomation.GetFocusedElement()`，并且仅在焦点元素的 RuntimeId 发生变化时通知 Tree 服务。连续出现 5 次 COMError 后，它会以指数退避方式重建 UIA 客户端。`PumpEvents` 仅在注册了结构或属性处理程序时运行；生产环境的焦点路径不会注册。无论哪种情况，辅助功能树都会针对每次工具调用按需构建，因此工具行为不受影响。 |

**`claude_desktop_config.json` 示例：**

本地（无安全设置）：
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

远程（带身份验证 + IP 允许列表 + TLS）：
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

## 🔨MCP 工具

MCP 客户端可以使用以下工具与 Windows 交互：

- `Click`：在屏幕上的指定坐标处单击。
- `Type`：在元素中键入文本（可选择先清除现有文本）。
- `Scroll`：在窗口或特定区域上垂直或水平滚动。
- `Move`：将鼠标指针移动到指定坐标，或拖动到该坐标（设置 drag=True）。如需确定性的拖动，请将 `from_loc=[x, y]` 与 `drag=True` 一起设置，从而在一次工具调用中从明确的起点按下，并在 `loc` 处释放。可选的 `duration` 会添加有限度的中间移动过程。
  XAML shell 界面（例如开始菜单磁贴和任务栏上的固定按钮）不支持拖动：它们会忽略合成的鼠标输入，因此拖动会静默地不产生任何效果，而调用仍会成功。请改用它们的上下文菜单命令（开始菜单磁贴上的 `Move to front`、`Move left`、`Move right`）。
- `Shortcut`：按下键盘快捷键（`Ctrl+c`、`Alt+Tab` 等）。
- `Wait`：暂停指定的时长。
- `WaitFor`：在一次工具调用中轮询 UI 状态，直到出现文本、活动窗口、元素或焦点元素。
- `ControlStatus`：读取桌面控制权的持有者以及剩余的用户空闲等待时间；`release=true` 会结束 AI 控制。当用户接管而阻止新的工具调用时，它仍然可用。AI 控制没有时间限制：一旦某个受控调用获取了桌面，桌面就会在各次调用之间一直归 AI 所有，直到智能体释放它、用户接管或服务器停止。`idle_timeout_seconds` 是另一项设置：用户收回桌面后，只有在用户空闲达到该时长之后，AI 才能再次获取桌面，`wait_seconds` 是剩余时间。控制设置在服务器启动时读取，无法在运行时更改；请按照[桌面控制](#desktop-control)中的说明进行设置，然后重启服务器。在 AI 控制期间，屏幕上可见的边框以及标有 `AI` 的光标光晕会表明控制权归属，每次 AI 单击都会在单击点显示一个短暂扩散的圆环；大幅移动物理鼠标或按下 `Ctrl+Alt+Shift+Backspace` 会将控制权交还给用户，直到无活动时间达到 `idle_timeout_seconds`（默认为 10）为止。截图期间，指示器会暂时隐藏，物理输入也会被放行；这段时间内的任何物理输入都会抢占 AI 控制，不过在该事件处理完之前，`ControlStatus` 可能仍会短暂报告 `ai`。逐步执行的桌面输入会在其下一个检查点停止，但已在运行的外部命令（例如 `PowerShell` 或 `App` 启动）可能会在接管后继续运行；此控制权限制不会取消进程，也不会撤销已完成的副作用。检测到钩子故障时，注入的按键和鼠标按钮会被异步释放，因此物理输入可能会与仍被 AI 按住的按键或按钮短暂重叠。Windows 还可能在不通知此进程的情况下静默移除低级钩子；定期替换钩子可以缩短但无法消除这种未被检测到的时间窗口。因此，用户接管只是尽力而为的机制，既不是安全边界，也不能保证独占控制。
  无会话的 MCP 2026-07-28 客户端无法接收主动推送的控制状态日志；需要了解当前持有者时，应查询 `ControlStatus`。
- `DisplayInventory`：读取显示器布局、工作区、有效 DPI 和缩放元数据。
- `Screenshot`：以截图为先的快速桌面捕获，包含光标位置、活动/已打开的窗口以及一张图像。为提高速度会跳过 UI 树提取，当你主要需要视觉上下文时，应将其作为默认的第一个调用。支持使用从零开始的活动 Windows 显示器索引指定 `display=[0]` 或 `display=[0,1]`，也支持使用 `region=[left, top, right, bottom]`（虚拟桌面像素坐标）仅截取该矩形区域而非整个屏幕——当你已知道哪个区域重要时，可以节省 token。同时提供两者时，`region` 优先于 `display`；无效或越界的区域会引发错误。截图后，会在所截取区域内绘制短暂的橙红色发光边框作为视觉确认（设置 `WINDOWS_MCP_DISABLE_FLASH=1` 可禁用）。
- `Snapshot`：完整的桌面状态捕获，适用于需要可交互元素 id、可滚动区域或 `use_dom=True` 浏览器提取的工作流。支持 `use_vision=True` 以包含屏幕截图，支持使用从零开始的活动 Windows 显示器索引指定 `display=[0]` 或 `display=[0,1]`，也支持使用 `region=[left, top, right, bottom]`（虚拟桌面像素坐标）仅检查该矩形区域而非整个屏幕；同时提供两者时，`region` 优先于 `display`，无效或越界的区域会引发错误。
- `App`：按开始菜单名称启动应用程序，或严格按可执行文件路径启动（参数以分开的 argv 传入，可选 cwd）；调整窗口大小、移动窗口以及在窗口之间切换。
- `PowerShell`：执行 PowerShell 命令。
- `FileSystem`：读取、写入、复制、移动、删除、列出、搜索和检查文件及目录。
- `Scrape`：抓取整个网页以获取信息。
  一次读取最多返回 `max_output` 个字符（默认 40,000，设为 0 则关闭上限），并说明继续读取的行偏移量；使用 `offset`/`limit` 分页读取更大的文件。
- `MultiSelect`：选择多个项目（文件、文件夹、复选框），可选择按住 Ctrl 键。提供 label 时会批量将 label 解析为坐标。
- `MultiEdit`：在指定坐标处的多个输入字段中输入文本。提供 label 时会批量将 label 解析为坐标。
- `Clipboard`：读取或设置 Windows 剪贴板内容。
- `Process`：列出正在运行的进程，或按 PID 或名称终止进程。
- `Notification`：发送带有 `title` 和 `message` 的 Windows toast 通知，可选的 `app_id`（Windows AppUserModelID）可将通知归属到其他应用。见下文。
- `Registry`：读取、写入、删除或列出 Windows 注册表值和项。

### Toast 通知

`Notification` 只需要 `title` 和 `message`：

```json
{
  "name": "Notification",
  "arguments": {
    "title": "Windows-MCP",
    "message": "Task complete"
  }
}
```

Windows 只会显示桌面程序以已注册的 AppUserModelID（例如开始菜单中某个应用的 AppID）发出的 toast 通知。如果不提供 `app_id`（或为空），toast 通知会以 Windows PowerShell 的名义发送，Windows 10 和 11 自带其开始菜单快捷方式：
`{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe`。
发送 toast 通知的程序也是 Windows PowerShell，服务器不会注册任何内容。如果在 Windows 设置中关闭了来自 Windows PowerShell 的通知，请传入其他 `app_id`。

若要将 toast 通知归属到其他应用，请在 `app_id` 中传入其 AppUserModelID。要在目标计算机上查找这些 ID，请在 PowerShell 中（或通过 `PowerShell` 工具）运行以下命令：

```powershell
Get-StartApps | Select-Object Name, AppID
```

请使用 `AppID` 值，而不是应用的显示名称。例如，如果列表中包含
`Microsoft.Windows.Explorer`，则 MCP 工具调用如下：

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


## 🤝 联系我们
关注最新动态并加入我们的社区：

- 📢 在 [X](https://x.com/CursorTouch) 上关注我们，获取最新消息和更新

- 💬 加入我们的 [Discord 社区](https://discord.com/invite/Aue9Yj2VzS)

## Star 历史

[![Star History Chart](https://star-history.dera.page/svg?repos=CursorTouch/Windows-MCP&type=Date)](https://star-history.dera.page/#CursorTouch/Windows-MCP&Date)

## 🛠️ 维护者

- [@Jeomon](https://github.com/Jeomon) — 创建者
- [@tanishqbaweja](https://github.com/tanishqbaweja) — 维护者
- [@CJstate](https://github.com/CJstate) — 维护者
- [@thirawat27](https://github.com/thirawat27) — 维护者

## 👥 贡献者

感谢所有为 Windows-MCP 做出贡献的优秀人士！🎉

<a href="https://github.com/CursorTouch/Windows-MCP/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=CursorTouch/Windows-MCP" />
</a>

我们珍视每一份贡献，无论是代码、文档、错误报告还是功能建议。想要参与贡献？请查看我们的[贡献指南](CONTRIBUTING.md)！

## 🔒 安全

**重要提示**：Windows-MCP 以完全的系统访问权限运行，并且可以执行不可逆的操作。部署前请仔细阅读我们全面的安全指南。

详细的安全信息包括：
- 各工具的风险评估
- 部署建议
- 漏洞报告流程
- 合规与审计指南

请阅读我们的[安全策略](SECURITY.md)。

## 📊 遥测

Windows-MCP 会收集使用情况数据，以帮助改进 MCP 服务器。不会跟踪任何个人信息、工具参数或输出。

若要禁用遥测，请在 MCP 客户端配置中将 `ANONYMIZED_TELEMETRY` 设置为 `false`：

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

有关所有可配置选项的完整列表，请参阅[环境变量](#-environment-variables)部分。

有关收集哪些数据以及如何处理这些数据的详细信息，请参阅我们安全策略中的[遥测与数据隐私](SECURITY.md#telemetry-and-data-privacy)部分。

## 📝 限制

- 无法选中段落中特定部分的文本，因为此 MCP 依赖于辅助功能（a11y）树。（⌛ 正在改进中。）
- `Type-Tool` 用于键入文本，不适合在 IDE 中编写程序，因为它会将整个程序一次性键入到文件中。（⌛ 正在改进中。）
- 此 MCP 服务器不能用于玩电子游戏 🎮。

## 🪪 许可证

本项目采用 MIT 许可证授权——有关详细信息，请参阅 [LICENSE](LICENSE.md) 文件。

## 🙏 致谢

衷心感谢这些库的维护者和贡献者，感谢他们的出色工作和开源精神。

## 🤝参与贡献

欢迎贡献！有关环境配置说明和开发指南，请参阅 [CONTRIBUTING](CONTRIBUTING.md)。

由 [CursorTouch](https://github.com/CursorTouch) 用 ❤️ 打造

## 引用

```bibtex
@software{
  author       = {Jeomon George},
  title        = {Windows-MCP: Lightweight open-source project for integrating LLM agents with Windows},
  year         = {2024},
  publisher    = {GitHub},
  url={https://github.com/CursorTouch/Windows-MCP}
}
```
