<div align="center">
  <h1>🪟 Windows-MCP</h1>

  <p>
    <a href="README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | 繁體中文 | <a href="README.ja.md">日本語</a> | <a href="README.ko.md">한국어</a> | <a href="README.es.md">Español</a> | <a href="README.pt-BR.md">Português (Brasil)</a> | <a href="README.de.md">Deutsch</a> | <a href="README.fr.md">Français</a> | <a href="README.ru.md">Русский</a> | <a href="README.ar.md">العربية</a> | <a href="README.th.md">ไทย</a>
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

> 本文件是 [README.md](README.md) 的翻譯；若兩者內容不一致，請以英文版 README 為準，它才是最新版本。

**Windows-MCP** 是一個輕量級的開放原始碼專案，讓 AI 代理程式與 Windows 作業系統無縫整合。它作為 MCP 伺服器，在 LLM 與 Windows 作業系統之間架起橋樑，讓代理程式能執行**檔案瀏覽、應用程式控制、UI 互動、QA 測試**等工作。

mcp-name: io.github.CursorTouch/Windows-MCP

## 更新
- Windows-MCP 在 [Claude Desktop 擴充功能目錄](https://claude.ai/directory)中已達到 `2M+ Users`。 
- 試試 [🪟Windows-Use](https://pypi.org/project/windows-use/)，這是以 Windows-MCP 打造的代理程式。
- Windows-MCP 現已在 [PyPI](https://pypi.org/project/windows-mcp/) 上提供（因此支援 `uvx windows-mcp`）
- Windows-MCP 已加入 [MCP Registry](https://github.com/modelcontextprotocol/registry)

### 支援的作業系統

- Windows 10
- Windows 11

目前的套件需要 Python 3.14+，而它[支援 Windows 10 及更新版本](https://docs.python.org/3.14/using/windows.html#supported-versions)。目前的安裝方式不支援較舊的 Windows 版本。

## 🎥 示範

<https://github.com/user-attachments/assets/d0e7ed1d-6189-4de6-838a-5ef8e1cad54e>

<https://github.com/user-attachments/assets/d2b372dc-8d00-4d71-9677-4c64f5987485>

## ✨ 主要功能

- **與 Windows 無縫整合**  
  以原生方式與 Windows UI 元素互動，可開啟應用程式、控制視窗、模擬使用者輸入等。

- **可搭配任何 LLM（視覺能力為選用）**
   與許多自動化工具不同，Windows-MCP 不依賴任何傳統的電腦視覺技術或特定的微調模型；它可搭配任何 LLM 使用，降低複雜度並縮短設定時間。

- **豐富的 UI 自動化工具集**  
  包含基本鍵盤、滑鼠操作以及擷取視窗/UI 狀態的工具。

- **輕量且開放原始碼**  
  相依套件極少、設定簡單，完整原始碼以 MIT 授權提供。

- **可自訂、可擴充**  
  可輕鬆調整或擴充工具，以符合您獨特的自動化或 AI 整合需求。

- **即時互動**  
  動作之間的一般延遲（例如從一次滑鼠點按到下一次）約為 **0.2 到 0.5 秒**，並可能因執行中的應用程式數量、系統負載以及 LLM 的推論速度而略有不同。

- **用於瀏覽器自動化的 DOM 模式**  
  State-Tool 提供特殊的 `use_dom=True` 模式，只專注於網頁內容，濾除瀏覽器 UI 元素，讓網頁自動化更簡潔、更有效率。支援 Chrome、Edge 和 Firefox（Firefox 因未透過 UIA 公開 `RootWebArea`，會改用 IAccessible2 作為備援）。

## 🛠️安裝

**注意**：第一次安裝此 MCP 伺服器時，由於需要安裝 `pyproject.toml` 中的相依套件，可能需要一兩分鐘。第一次執行時伺服器可能會逾時，請忽略並重新啟動它。

### 必要條件

- Python 3.14+
- Astral 的 UV（套件管理員），可使用 `pip install uv` 或 `curl -LsSf https://astral.sh/uv/install.sh | sh` 安裝
- `App` 工具可解析在地化的開始功能表顯示名稱以及應用程式的內部名稱；Windows 顯示語言不必是英文。

### 登入時執行

需要時直接執行伺服器：

```shell
uvx windows-mcp serve
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

將它安裝為背景工作，立即啟動並在每次登入時啟動：

```shell
windows-mcp install

# Or choose the HTTP transport and bind address explicitly
windows-mcp install --transport sse --host 127.0.0.1 --port 8000
```

這會建立一個名為 `windows-mcp-server` 的個別使用者排程工作，以及位於
`~/.windows-mcp/start-server.cmd` 的包裝指令碼。使用 `windows-mcp uninstall` 可將其移除。記錄檔會寫入
`~/.windows-mcp/server.log` 和 `~/.windows-mcp/server.error.log`。

<details>
  <summary>在 Claude Desktop 中安裝</summary>

  1. 安裝 [Claude Desktop](https://claude.ai/download)。

```shell
npm install -g @anthropic-ai/mcpb
```

  2. 設定 MCP 伺服器。

  **選項 A：從 PyPI 安裝（建議）**
  
  使用 `uvx` 直接從 PyPI 執行最新版本。

  將以下內容加入 `claude_desktop_config.json`：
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

  **選項 B：從原始碼安裝**

  1. 複製存放庫：
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. 將以下內容加入 `claude_desktop_config.json`：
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
  3. 完全重新啟動 Claude Desktop，並確認伺服器出現在 MCP 工具清單中。

  **Claude Desktop MSIX（Windows 市集）**

  以 MSIX 封裝的 Claude Desktop（Microsoft Store 版本）會將 `%APPDATA%` 虛擬化。這會造成兩個主要問題：
  1. 設定檔位於：`%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json`（而非 `%APPDATA%\Claude\`）。
  2. 從「Claude Directory」自動安裝會失敗，因為 `${__dirname}` 變數會解析為錯誤的（未虛擬化的）路徑。

  **在 Windows 市集版本的 Claude 上設定 Windows-MCP：**
  
  您必須手動編輯設定檔。請注意，MSIX 沙箱中的 Electron 應用程式不會繼承系統的 `PATH`，因此必須使用 `uvx.exe`（或 `uv.exe`）的**完整絕對路徑**。

  **選項 A：使用預先安裝的可執行檔**

  1. 在終端機中執行 `uv tool install windows-mcp`。
  2. 在設定中使用產生的可執行檔：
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

  **選項 B：使用 uvx**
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

  **選項 C：從原始碼安裝**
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

  將 `<user>` 取代為您的 Windows 使用者名稱。若要找出正確的路徑，請執行 `where uvx`、`where windows-mcp` 或 `where uv`。儲存設定後，請完全結束 Claude Desktop（系統匣 → 結束）再重新開啟。

  如需更多 Claude Desktop 整合的疑難排解資訊，請參閱 [MCP 文件](https://modelcontextprotocol.io/quickstart/server#claude-for-desktop-integration-issues)。
</details>

<details>
  <summary>在 Perplexity Desktop 中安裝</summary>

  1. 安裝 [Perplexity Desktop](https://apps.microsoft.com/detail/xp8jnqfbqh6pvf)。
  2. 開啟 Perplexity Desktop，前往 `Settings -> Connectors -> Add Connector -> Advanced`。
  3. 將名稱輸入為 `Windows-MCP`，然後貼上下列其中一種設定。


  **選項 A：從 PyPI 安裝（建議）**

  ```json
  {
    "command": "uvx",
    "args": [
      "windows-mcp",
      "serve"
    ]
  }
  ```

  **選項 B：從原始碼安裝**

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

  4. 按一下 `Save`，然後視需要重新啟動 Perplexity Desktop。

如需更多 Perplexity Desktop 整合的疑難排解資訊，請參閱 [Perplexity MCP 支援](https://www.perplexity.ai/help-center/en/articles/11502712-local-and-remote-mcps-for-perplexity)。該文件提供檢查記錄檔和解決常見問題的實用提示。
</details>

<details>
  <summary> 在 Gemini CLI 中安裝</summary>

  1. 安裝 Gemini CLI。

```shell
npm install -g @google/gemini-cli
```

  2. 開啟 `%USERPROFILE%/.gemini/settings.json`。
  3. 加入 `windows-mcp` 設定並儲存。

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
*注意：若要從原始碼執行，請將 command 取代為 `uv`，並將 args 取代為 `["--directory", "<path>", "run", "windows-mcp", "serve"]`。*

  4. 重新啟動 Gemini CLI。
</details>

<details>
  <summary>在 Qwen Code 中安裝</summary>
  1. 安裝 Qwen Code。

```shell
npm install -g @qwen-code/qwen-code@latest
```
  2. 開啟 `%USERPROFILE%/.qwen/settings.json`。
  3. 加入 `windows-mcp` 設定並儲存。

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
*注意：若要從原始碼執行，請將 command 取代為 `uv`，並將 args 取代為 `["--directory", "<path>", "run", "windows-mcp", "serve"]`。*

  4. 重新啟動 Qwen Code。
</details>

<details>
  <summary>在 Codex（CLI 與桌面版）中安裝</summary>
  1. 安裝 Codex CLI；如果使用 Codex 桌面版，可略過此步驟。

```shell
npm install -g @openai/codex
```
  2. 開啟 `%USERPROFILE%/.codex/config.toml`。
  3. 加入 `windows-mcp` 設定並儲存。

```toml
[mcp_servers.windows-mcp]
command="uvx"
args=[
  "windows-mcp",
  "serve"
]
startup_timeout_sec=60
```
*注意：若要從原始碼執行，請將 command 取代為 `uv`，並將 args 取代為 `["--directory", "<path>", "run", "windows-mcp", "serve"]`。*

*注意：Codex CLI、桌面版和 IDE 擴充功能共用這份設定，設定一次即可全部生效。Codex 預設只等待伺服器啟動 10 秒，而首次透過 `uvx` 啟動需要下載相依項目，因此請保留 `startup_timeout_sec`。*

  4. 重新啟動 Codex CLI 或桌面版。
</details>

<details>
  <summary>在 Autohand Code 中安裝</summary>

  從 Windows 終端機加入已發布的 stdio 伺服器：

  ```shell
  autohand mcp add windows-mcp uvx windows-mcp serve
  ```

  在 `add` 之後加上 `--scope project`，即可將伺服器設定保留在目前的專案中。如需目前的安裝方式和 CLI 詳細資訊，請參閱 [Autohand Code](https://github.com/autohandai/code-cli/)。
</details>

<details>
  <summary>在 Claude Code 中安裝</summary>

  1. 安裝 [Claude Code](https://code.claude.com/docs/en/setup)：

```shell
npm install -g @anthropic-ai/claude-code
```

  2. 設定伺服器：

  **選項 A：從 PyPI 安裝（建議）**

  使用 `uvx` 直接從 PyPI 執行最新版本。

  ```shell
  claude mcp add --transport stdio windows-mcp -- uvx windows-mcp serve
  ```

  **選項 B：從原始碼安裝**

  1. 複製存放庫：
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. 在終端機中執行下列命令：
  ```shell
  claude mcp add --transport stdio windows-mcp -- uv --directory "<path>" run windows-mcp serve
  ```

  *注意：若要讓伺服器在所有專案中都可使用，請在命令中加上 `--scope user`。*

  3. 在終端機中重新執行 Claude Code。盡情使用吧 🥳

  **注意**：在 Windows 上，若遇到「Connection closed」錯誤，請使用 `uvx.exe` 的完整路徑：

  ```shell
  claude mcp add --transport stdio windows-mcp -- C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve
  ```

  若要確認伺服器已註冊，請執行 `claude mcp list`。在 Claude Code 中，使用 `/mcp` 檢查伺服器狀態。

  **啟動逾時**。Claude Code 會等待 MCP 伺服器啟動 30 秒（`MCP_TIMEOUT`）。第一次以 `uvx` 啟動時會下載並安裝相依套件，而在忙碌或正受防毒軟體掃描的電腦上，即使是熱啟動也可能需要 15-30 秒，因此伺服器在 `/mcp` 中可能會顯示為失敗。您可以先以 `uv tool install windows-mcp` 預先安裝並註冊 `windows-mcp.exe serve`，或在啟動 Claude Code 之前提高逾時值：

  ```powershell
  $env:MCP_TIMEOUT = "120000"; claude
  ```

  **環境變數**。使用 `--env` 傳入設定，例如關閉遙測：

  ```shell
  claude mcp add --transport stdio --env ANONYMIZED_TELEMETRY=false windows-mcp -- uvx windows-mcp serve
  ```

  **大型結果**。當工具結果超過 10,000 個 token 時，Claude Code 會發出警告，並將上限設為 25,000（`MAX_MCP_OUTPUT_TOKENS`）；超過 50,000 個字元的文字會改為儲存到檔案中，但 `Snapshot` 例外，它最多允許內嵌 100,000 個字元。若只需要查看螢幕，請優先使用 `Screenshot` 而非 `Snapshot`；傳入 `region` 或 `display` 以縮小擷取範圍；若 UI 樹狀結構過大，請調降 `WINDOWS_MCP_MAX_TREE_ELEMENTS`。

  **WSL（Windows 子系統 Linux 版）**

  若從 WSL 執行 Claude Code，MCP 伺服器仍必須在 Windows 端執行（它需要 Windows API 來進行 UI 自動化）。請使用 `powershell.exe` 作為命令，以橋接 WSL 和 Windows：

  1. 在 **Windows** 上安裝 `uv`（從 PowerShell 終端機）：
  ```powershell
  irm https://astral.sh/uv/install.ps1 | iex
  ```

  2. 從您的 **WSL 終端機**註冊伺服器：
  ```shell
  claude mcp add windows-mcp --transport stdio -s user -- powershell.exe -Command "C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve"
  ```

  將 `<user>` 取代為您的 Windows 使用者名稱。`-s user` 旗標可讓伺服器在所有專案中都可使用。

  3. 重新啟動 Claude Code，並以 `/mcp` 確認。
</details>

## Agent Skills / Plugin Marketplace

本儲存庫提供名為 `windows-mcp` 的代理無關 skills 外掛，位於 `plugins/windows-mcp`，並由通用市集清單 `.agents/plugins/marketplace.json` 列出。Claude Code 與 Codex 可作為範例用戶端；任何理解該市集配置的代理都可以安裝同一個外掛。

### Claude Code

在 Claude Code 中，將本儲存庫新增為外掛市集，然後從 `/plugin` 安裝 `windows-mcp` 外掛：

```shell
/plugin marketplace add CursorTouch/Windows-MCP
```

### Codex

```shell
codex plugin marketplace add CursorTouch/Windows-MCP
codex plugin add windows-mcp@windows-mcp
```

當本儲存庫是工作目錄時，Codex 也會自動發現 `.agents/plugins/marketplace.json`。

---

## 🖥️ 執行 Windows-MCP

Windows-MCP 直接在您的 Windows 電腦上執行，並將其工具公開給已連線的 MCP 用戶端。

```shell
# Runs with stdio transport (default)
uvx windows-mcp serve

# Or with SSE/Streamable HTTP for network access
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

可設定選用的環境變數來自訂行為，請參閱下方的[環境變數](#-environment-variables)。

### 遠端存取的安全性

若要透過網路存取，請啟用驗證和 TLS：

```shell
windows-mcp serve --transport sse --host 0.0.0.0 \
  --auth-key "your_secret_token" \
  --ip-allowlist "203.0.113.0/24" \
  --ssl-certfile cert.pem --ssl-keyfile key.pem
```

所有選項請參閱 [🔐 安全性與存取控制](#-security--access-control)。

### 傳輸選項

| 傳輸方式 | 命令 | 使用情境 |
|---|---|---|
| `stdio`（預設） | `serve --transport stdio` | 從 Claude Desktop、Cursor 等 MCP 用戶端直接連線 |
| `sse` | `serve --transport sse --host HOST --port PORT` | 透過 Server-Sent Events 進行網路存取 |
| `streamable-http` | `serve --transport streamable-http --host HOST --port PORT` | 透過 HTTP 串流進行網路存取（建議用於正式環境） |

---

<a name="-security--access-control"></a>

## 🔐 安全性與存取控制

### 驗證
```shell
windows-mcp serve --transport sse --host 0.0.0.0 --auth-key "your_token"
```
所有要求都必須帶有 `Authorization: Bearer your_token` 標頭。

### IP 允許清單
```shell
windows-mcp serve --auth-key "token" --ip-allowlist "203.0.113.0/24,198.51.100.5"
```
將連線限制在指定的 CIDR 範圍內。預設會封鎖私人/回送 IP。

### CORS 來源

預設情況下，**不會送出任何 CORS 標頭**。瀏覽器會透過本身的同源原則封鎖跨來源要求，這表示即使伺服器位於 `localhost`，任意網站也無法觸及 MCP 控制平面。此外，系統也會根據繫結位址自動套用 Host 標頭驗證（DNS 重新繫結防護）。

若需要讓以瀏覽器為基礎的 MCP 用戶端連線到伺服器，請以明確的來源允許清單選擇加入：

```shell
windows-mcp serve --cors-origins "https://my-client.example.com,https://other.example.com"
```

只有列出的來源會收到 `Access-Control-Allow-Origin` 標頭；其他所有跨來源要求都會被瀏覽器拒絕。對應的環境變數為 `WINDOWS_MCP_CORS_ORIGINS`。

### 工具選擇
預設會啟用所有工具。使用 `--tools` 將特定工具列入允許清單，或使用 `--exclude-tools` 封鎖特定工具。

```shell
windows-mcp serve --tools "Screenshot,Click,Snapshot"   # Enable only these tools
windows-mcp serve --exclude-tools "PowerShell,Registry" # Disable specific tools
```

工具名稱不區分大小寫。若名稱不符合任何工具，伺服器會停止，並顯示列出所有工具名稱的錯誤。

### TLS/HTTPS
```shell
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes

windows-mcp serve --ssl-certfile cert.pem --ssl-keyfile key.pem
```

### OAuth 2.0 + PKCE

適用於使用 OAuth（例如 Claude Desktop）而非靜態 API 金鑰的 MCP 用戶端：

```shell
windows-mcp serve --transport streamable-http --host 0.0.0.0 \
  --ssl-certfile ~/.windows-mcp/cert.pem \
  --ssl-keyfile  ~/.windows-mcp/key.pem \
  --oauth-client-id my-client \
  --oauth-client-secret my-secret
```

**Claude Desktop 設定：**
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

OAuth 伺服器公開下列端點：
- `GET /.well-known/oauth-authorization-server` — 伺服器中繼資料（RFC 8414）
- `GET /oauth/authorize` — 授權碼 + PKCE（必須使用 `S256`）
- `POST /oauth/token` — 權杖交換（必須提供用戶端密碼）
- `POST /oauth/register` — 已停用；用戶端必須預先佈建

動態用戶端註冊已停用。重新導向 URI 只能是回送的 `http(s)`。
驗證金鑰和 OAuth 可以並存，兩者都會被視為有效的 Bearer 權杖。

### 設定檔（`~/.windows-mcp/config.toml`）

不必每次都傳入旗標，可將設定儲存在 `~/.windows-mcp/config.toml` 中。CLI 旗標一律會覆寫設定檔中的值。

**搜尋順序：**
1. `--config /path/to/config.toml`
2. `~/.windows-mcp/config.toml`

**stdio** — 僅限本機，不需要安全性設定：
```toml
[server]
transport = "stdio"
```

**SSE** — 網路存取，搭配驗證和 IP 限制：
```toml
[server]
transport = "sse"
host      = "0.0.0.0"
port      = 8000
auth_key  = "your-secret-key"

[security]
ip_allowlist = ["192.168.1.0/24"]
```

**Streamable HTTP** — 搭配驗證、TLS 和工具排除：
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

將憑證和金鑰檔案放在同一個目錄中：

```
~/.windows-mcp/
├── config.toml
├── cert.pem
└── key.pem
```

直接在該目錄中產生自我簽署憑證：

```shell
mkdir -p ~/.windows-mcp
openssl req -x509 -newkey rsa:4096 \
  -keyout ~/.windows-mcp/key.pem \
  -out ~/.windows-mcp/cert.pem \
  -days 365 -nodes
```

### 工具描述語言

伺服器指示、工具描述和兩個螢幕提示（「AI 正在控制這台電腦」通知和接管對話方塊）預設為英文。將 `language` 設為 `auto`，即可在 Windows-MCP 隨附對應翻譯時依循 Windows 顯示語言，也可設為 `zh-CN` 之類的語言標記；未翻譯的內容維持英文。視窗標題、按鈕和其他螢幕文字一律來自 Windows，並使用 Windows 本身的語言。

```toml
[server]
language = "auto"   # default is "en"; "auto" follows the Windows display language, or use a tag such as "zh-CN"
```

也可以透過 `WINDOWS_MCP_LANGUAGE` 環境變數、`--language` 旗標，以及 Claude Desktop 擴充功能的「Tool Description Language」設定來指定。旗標優先於環境變數，環境變數優先於 `config.toml`；空白的環境變數視同未設定。在翻譯經過母語人士審閱之前，預設仍為英文（目前只有中文經過審閱）。

翻譯檔位於 `src/windows_mcp/language/`，每種語言一個 JSON 檔案，以語言標記中的語言部分命名（`en.json`、`zh.json`）。每個檔案會列出 `variants`；每個變體會指名它所服務的 Windows 語言標記，並包含 `instructions` 和 `tools`（工具的 `description`，以及用於參數描述的 `params`）。`"*"` 會服務該語言中所有未被任何變體列出的標記，因此 `en.json` 涵蓋 en-US、en-GB 及其他標記：

```json
{
  "language": "zh",
  "variants": [
    {"tags": ["zh-CN", "zh-SG"], "instructions": "…", "tools": {"Click": {"description": "…"}}},
    {"tags": ["zh-TW", "zh-HK", "zh-MO"], "instructions": "…", "tools": {"Click": {"description": "…"}}}
  ]
}
```

變體可以只翻譯部分文字：其餘部分會先取自該檔案的 `"*"` 變體，再取自 `en.json`。沒有 `"*"` 的檔案（例如中文，其變體使用不同的文字系統）會將未列出的標記直接交給英文。`en.json` 就是程式碼所註冊的英文內容，兩者不一致時測試會失敗，因此變更工具描述或伺服器指示時，請一併更新它。翻譯不會根據之後的英文變更進行檢查，因此請在同一次變更中一併更新，或在提取要求（pull request）中註明哪些翻譯仍描述舊的文字。

目前隨附的翻譯包括中文（簡體：zh-CN、zh-SG；繁體：zh-TW、zh-HK、zh-MO）、日文、韓文、西班牙文、葡萄牙文（巴西，也用於 pt-PT）、德文、法文和俄文。這些翻譯在撰寫時未經母語人士審閱，因此歡迎指正，尤其是螢幕上的 Windows 名稱，例如開始功能表的「Move to front」命令，目前沒有任何一種翻譯能確認其譯名。

<a name="desktop-control"></a>

### 桌面控制

桌面控制預設為啟用，並使用 **relaxed** 原則：直接的桌面動作會受到管制，而背景工具可以在您使用電腦時執行。請在 `~/.windows-mcp/config.toml` 中設定（或以 `enabled = false` 完全停用）：

```toml
[control]
enabled = true
policy = "relaxed"
idle_timeout_seconds = 10.0
consent_countdown_seconds = 10
```

或針對單次 MCP 伺服器啟動覆寫設定：

```shell
windows-mcp serve --no-control
windows-mcp serve --control --control-idle-timeout 3
windows-mcp serve --control-policy strict
```

在 MCP 用戶端的啟動引數中，請將這些選項放在 `serve` 之後。優先順序為 CLI > 環境變數 > TOML > 預設值。`--control` 可以明確覆寫 `enabled = false`。逾時值接受有限的正數秒數（可含小數）；設為零並不會停用控制。預設值仍為 10 秒。

變更這些設定後，請重新啟動 Windows-MCP 伺服器處理程序。不支援熱重新載入，也沒有供 AI 使用的設定工具。`ControlStatus` 會回報實際生效的 `enabled`、`policy` 和 `idle_timeout_seconds` 值；控制關閉時狀態為 `disabled`。

停用控制會關閉擁有權管制、實體輸入保護、接手監控以及控制指示器。工具仍可使用且依序執行，並保留對注入按鍵/按鈕的清理。此時 AI 的桌面動作可能會干擾您自己的輸入；PowerShell 指令碼也能操作 UI。獨立的螢幕擷取閃爍設定不受影響。啟用控制時，閒置計時器會在有實體輸入時重新開始計時，因此縮短它並不會讓受管制的呼叫在您持續使用電腦時執行。

在 AI 開始新的控制期間之前，螢幕邊緣會變成琥珀色，並出現一個從 `consent_countdown_seconds` 開始倒數的對話方塊。**Allow now** 會立即開始控制，而且在那之後第一秒內的輸入（您的手離開滑鼠）不會收回桌面；接手快速鍵則仍然有效。**Deny**（或關閉對話方塊）會以 `CONTROL_DENIED` 拒絕該呼叫；倒數結束仍未回應則會開始控制，讓無人看管的執行能繼續運作。若您在倒數期間使用滑鼠或鍵盤而未回應，控制權會留在您手上，該呼叫會傳回 `USER_CONTROL`。同意會持續到您收回桌面為止；之後的 AI 呼叫不會再次詢問，即使代理程式已釋放控制權也一樣。您正在使用電腦時也會出現此提示，而不是默默傳回 `USER_CONTROL`。在您拒絕、工作時忽略它，或從 AI 手中收回桌面之後，呼叫會直接傳回 `USER_CONTROL` 而不詢問，直到您閒置達 `idle_timeout_seconds` 為止。設定 `consent_countdown_seconds = 0`（0–60）可不經詢問直接開始控制。

在 AI 控制期間，細微的滑鼠移動仍會被封鎖，且不會暫停目前的工具。滑鼠接手會累加每一次相對原始輸入移動的長度（包括來回移動），預設在達到 500 個裝置單位時觸發。停止移動 0.5 秒後會開始新的一段；切換裝置或開始新的控制期間也會清除累計值。在 TOML 中設定 `control.mouse_takeover_units` 可變更門檻（40–2000），然後重新啟動伺服器。這些是裝置單位，而非螢幕像素。無法提供可識別之相對原始輸入的裝置（包括部分觸控板和遠端輸入裝置）必須使用 `Ctrl+Alt+Shift+Backspace` 來接手。舊版的 `mouse_takeover_pixels` 設定基於相容性仍會被接受，但已不再影響接手。

### 桌面管制原則

| 原則 | 需要桌面擁有權的作業 |
|---|---|
| `relaxed`（A，預設） | 直接輸入：Click、Type、Scroll、Move、Shortcut、MultiSelect、MultiEdit；App 的 `switch` 和 `resize`。 |
| `balanced`（B） | A 的所有項目，再加上 PowerShell、Notification、App 的 `launch`/`launch_executable`、Process 的 `kill` 以及 Clipboard 的 `set`。 |
| `strict`（C） | 除 ControlStatus 以外的所有工具，與先前的管制行為相同。 |

在 A 和 B 中，FileSystem、Registry、Snapshot、Screenshot、Scrape、Wait、WaitFor、DisplayInventory、Process 的 `list` 以及 Clipboard 的 `get` 都不需要擁有權。此分類關注的是對桌面的干擾，而非權限或資料安全。PowerShell 仍可操作 UI，檔案/登錄作業也可能有其他副作用。

不受管制的呼叫不會取得桌面租用、啟用其指示器，也不會等待其工具鎖定。既有的資源限制仍然適用：UI Automation 作業共用一個專用的背景工作執行緒，因此長時間的 WaitFor 可能會延遲其他 UIA 工作。獨立的螢幕擷取閃爍不受影響。`--no-control` 會保留既有的所有工具依序執行機制，並覆寫原則的擁有權檢查。

在 relaxed 模式下，代理程式應優先在背景工作，並就已知的桌面干擾與使用者協調。在明知會干擾使用者的處理程序或搶走焦點之前，請先取得許可，可沿用既有的授權。這些是工具使用準則，並非由伺服器強制執行的核准或處理程序擁有權追蹤。Clipboard 會繼續使用真實的 Windows 剪貼簿；不會引入虛擬剪貼簿。

給貢獻者：工具類別以及少數依模式而定的例外，定義在 `src/windows_mcp/tools/control_policy.py` 中。新增工具或模式時請更新該表格；註冊涵蓋範圍測試會偵測遺漏。未知的擴充功能會保守地套用管制。請勿將原則判斷寫入個別工具的實作中。

### 游標定位失敗

若 Windows 拒絕 `SetCursorPos`，輸入工具會傳回錯誤，而不會回報成功，也不會在錯誤的位置繼續點按或輸入文字。請檢查伺服器能否存取目前的輸入桌面，以及目標應用程式是否以較高權限執行。錯誤訊息會在可取得時包含 Windows 錯誤碼；部分失敗不會提供延伸錯誤碼。這些檢查僅為診斷建議，並非對原因的判定。Windows-MCP 不會自行提升權限。

### `auth` 協助程式

產生驗證金鑰，並將可用的設定儲存到 `~/.windows-mcp/config.toml`：

```shell
windows-mcp auth
```

產生驗證金鑰並一併產生自我簽署的 TLS 憑證：

```shell
windows-mcp auth --transport streamable-http --host 0.0.0.0 --port 8000 --with-tls
```

此命令會將驗證金鑰寫入設定檔，可以產生 `cert.pem` 和 `key.pem`，並針對所選的傳輸方式列印 MCP 用戶端設定範例。

### SSRF 防護
`Scrape` 工具會封鎖：私人 IP、回送位址、連結本機位址、URL 中的認證資訊，以及非 HTTP 的配置。

---

<a name="-environment-variables"></a>

## ⚙️ 環境變數

除非另有說明，所有變數均為選用。請透過 `claude_desktop_config.json` 中的 `env` 鍵（或 MCP 用戶端中對應的設定）設定它們。

### Screenshot 與 Snapshot

| 變數 | 預設值 | 說明 |
|---|---|---|
| `WINDOWS_MCP_SCREENSHOT_SCALE` | `1.0` | 在編碼前套用於螢幕擷取畫面的縮放比例。接受 `0.1`–`1.0` 範圍內的浮點數。影像預設也會限制在 1920x1080 以內（請參閱 `WINDOWS_MCP_MAX_IMAGE_SIZE`），並套用兩個比例中較小的一個：3840x2160 顯示器的全螢幕擷取，在 `0.5` 到 `1.0` 之間的任何值下都會以 1920x1080 傳回（2560x1440：`0.75` 到 `1.0` 之間的任何值），因此只有更低的值才會讓影像變小，例如在 4K 上 `0.25` 會得到 960x540。1160x140 的 `region` 在 `0.75` 下會以 870x105 傳回。若螢幕擷取畫面仍超過 Claude Desktop 1 MB 的工具結果上限，請調降此值。當上限降低了您設定的值時，會記錄一次警告。 |
| `WINDOWS_MCP_MAX_IMAGE_SIZE` | `1920x1080` | Screenshot 和 Snapshot 傳回的最大影像尺寸，格式為 `WIDTHxHEIGHT`（例如 `3840x2160`）。較大的擷取畫面會縮小以符合此尺寸，並套用此比例與 `WINDOWS_MCP_SCREENSHOT_SCALE` 中較小的一個。設為 `none`（或 `off`、`0`）可移除上限，如此搭配 `WINDOWS_MCP_SCREENSHOT_SCALE=1.0` 即可以 1:1 擷取 4K 顯示器。完整尺寸的 4K PNG 可能會超過 Claude Desktop 1 MB 的工具結果上限。無效的值會被記錄，並改用預設值。 |
| `WINDOWS_MCP_SCREENSHOT_BACKEND` | `auto` | 螢幕擷取後端。可接受的值：`auto`（依序嘗試 dxcam → mss → pillow）、`dxcam`、`mss`、`pillow`。若 `dxcam` 無法使用或在您的 GPU 上造成問題，請使用 `mss` 或 `pillow`。 |
| `WINDOWS_MCP_DXCAM_IDLE_SECONDS` | `30` | 在某個顯示器上最近一次擷取後，`dxcam` 後端保留該顯示器的擷取相機及其最後一個畫面（每個顯示器 6–25 MB）的秒數。在此期間內連續擷取會重複使用相機；超過後兩者都會被釋放，下一次擷取需要一次性約 0.1 秒的設定時間。未設定或空白時會直接使用預設值。非數字、`nan`/`inf` 或 `<= 0` 的值會記錄警告並使用預設值。超過平台計時器上限（約 49.7 天）的值會被限制為該上限，並記錄警告。僅在啟動時讀取一次。 |
| `WINDOWS_MCP_PROFILE_SNAPSHOT` | _(disabled)_ | 設為 `1`、`true`、`yes` 或 `on`，可為 Screenshot/Snapshot 呼叫輸出各階段的計時記錄。有助於診斷緩慢的擷取。 |
| `WINDOWS_MCP_DISABLE_FLASH` | _(disabled)_ | 設為 `1`、`true`、`yes` 或 `on`，可隱藏每次擷取後短暫標示擷取區域的橘紅色發光邊框。此閃爍效果會在擷取*之後*繪製在透明且永遠在最上層的視窗上，因此絕不會出現在擷取的影像中。 |
| `WINDOWS_MCP_MERGE_WORD_NODES` | Chromium/Electron 預設開啟 | 將同一文字行上相鄰的 `Word` 葉節點合併為一個節點。Chromium 與 Electron 視窗預設開啟，判斷依據是最上層視窗類別名稱以 `Chrome_WidgetWin` 開頭，或等於 `Chrome_RenderWidgetHostHWND`（包括 Chrome、Edge、VS Code、Cursor、Slack、Discord 等）。這些應用程式可能會為每個字形回報一個字詞（每個 CJK 字元都會成為獨立的節點），使其在 `Snapshot` 輸出中佔大部分；合併後每段連續文字只保留一個可點按的節點。其他應用程式（包括 Firefox 與記事本）預設關閉，以便仍能點按個別字詞。設為 `1`、`true`、`yes` 或 `on` 時對所有視窗合併；設為 `0`、`false`、`no` 或 `off` 時一律不合併。未設定、空字串或無法辨識的值會沿用上述預設行為。 |

### 從 UI Automation 走訪中排除處理程序

| 變數 | 預設值 | 說明 |
|---|---|---|
| `WINDOWS_MCP_EXCLUDE_PROCESSES` | _(none)_ | 以逗號分隔的處理程序基本名稱，其視窗會從 UI Automation 視窗中繼資料和樹狀結構走訪中排除，例如 `Code.exe,Cursor.exe`。比對不區分大小寫且須完全相符，不支援萬用字元或規則運算式。未設定或空白時維持目前的行為。 |

有些應用程式公開的協助工具樹狀結構，在 UI Automation 走訪期間可能會變慢或沒有回應。`Snapshot` 和 `WaitFor` 可能會走訪使用中的視窗以及其他被選取來擷取樹狀結構的最上層控制代碼，因此單一有問題的協助工具提供者就可能讓擷取停滯。

設定：

```text
WINDOWS_MCP_EXCLUDE_PROCESSES=Code.exe,Cursor.exe
```

處理程序名稱是以逗號分隔的可執行檔基本名稱。去除前後空白後，會以不區分大小寫的方式比對；空白項目會被忽略，重複項目也無妨。

視窗會在對它發出任何 UI Automation 呼叫*之前*被排除，因此在收集 Snapshot 期間絕不會進入它的協助工具提供者。被排除的視窗會從視窗清單、使用中視窗中繼資料以及協助工具樹狀結構中省略，也不會被回報為擷取失敗。若前景視窗屬於被排除的處理程序，則不會回報任何使用中視窗。若無法解析視窗所屬的處理程序，該視窗會照常被查詢和走訪。

這是一種排除機制，屬於緩解措施，並非 [#383](https://github.com/CursorTouch/Windows-MCP/issues/383) 所有情況的完整修正。它只會略過您指名的處理程序；未列出的有問題視窗仍可能讓擷取停滯。

### UI Automation 逾時

| 變數 | 預設值 | 說明 |
|---|---|---|
| `WINDOWS_MCP_UIA_CONNECTION_TIMEOUT_MS` | `2000` | UI Automation 連線到視窗協助工具提供者時等待的毫秒數，逾時則該視窗失敗。須為正整數；其他值會使用預設值。 |
| `WINDOWS_MCP_UIA_TRANSACTION_TIMEOUT_MS` | `5000` | 對提供者發出的單一 UI Automation 呼叫在失敗前可花費的毫秒數。須為正整數；其他值會使用預設值。 |

當視窗停止回應 UI Automation（其 UI 執行緒忙碌、發生死結或仍在啟動中）時，`Snapshot`、`WaitFor` 和其他 UI 樹狀結構工具現在會在一次逾時後略過該視窗。該視窗會被回報為擷取失敗，桌面的其餘部分仍會傳回。先前，呼叫會一直等到視窗恢復，之後的每個工具呼叫都會排在它後面。只有在應用程式確實需要更長時間來完成單一協助工具呼叫時，才調高這些值。若要完全停止走訪某個應用程式，請使用 `WINDOWS_MCP_EXCLUDE_PROCESSES`。

### 桌面控制設定

若遺漏了實體按鍵/按鈕的放開事件，輸入監控器會在設定的閒置等待時間後檢查殘留的按住狀態。連續五次間隔至少 100 毫秒、且全部為放開狀態的取樣，會清除過時的記錄。新的實體輸入或回報有按鍵/按鈕被按住，都會重設確認流程。這是盡力而為的機制：即使 Windows 無法提供狀態，`GetAsyncKeyState` 結果為零也會被視為已放開；重複取樣可濾除暫時性的讀數，但無法區分持續性的查詢失敗。

| 變數 | 預設值 | 說明 |
|---|---|---|
| `WINDOWS_MCP_CONTROL` | `true` | 啟用桌面控制協調。設為 `false` 可停用。等同於 `--control/--no-control`；須重新啟動。 |
| `WINDOWS_MCP_CONTROL_POLICY` | `relaxed` | 管制原則：`relaxed`、`balanced` 或 `strict`。等同於 `--control-policy`；須重新啟動。 |
| `WINDOWS_MCP_CONTROL_IDLE_TIMEOUT` | `10.0` | 有限的正數閒置等待秒數。等同於 `--control-idle-timeout`；須重新啟動。 |

### 安全性

| 變數 | 預設值 | 說明 |
|---|---|---|
| `WINDOWS_MCP_AUTH_KEY` | _(none)_ | 所有 HTTP 要求都必須提供的 Bearer 權杖。可替代 `--auth-key` CLI 旗標。 |
| `WINDOWS_MCP_IP_ALLOWLIST` | _(none)_ | 以逗號分隔的允許用戶端 IP 或 CIDR 範圍清單（例如 `203.0.113.0/24,198.51.100.5`）。可替代 `--ip-allowlist` CLI 旗標。 |
| `WINDOWS_MCP_CORS_ORIGINS` | _(none)_ | 以逗號分隔、允許從瀏覽器發出跨來源要求的來源清單（例如 `https://my-client.example.com` 等）。未設定時不會送出任何 CORS 標頭。可替代 `--cors-origins` CLI 旗標。 |
| `WINDOWS_MCP_TOOLS` | _(all enabled)_ | 以逗號分隔、明確列出要啟用之工具的清單（例如 `Screenshot,Click,Snapshot`）。可替代 `--tools` CLI 旗標。 |
| `WINDOWS_MCP_EXCLUDE_TOOLS` | _(none)_ | 以逗號分隔、要停用之工具的清單（例如 `PowerShell,Registry`）。可替代 `--exclude-tools` CLI 旗標。 |
| `WINDOWS_MCP_SSL_CERTFILE` | _(none)_ | HTTPS 使用的 TLS 憑證檔案（.pem）路徑。必須與 `WINDOWS_MCP_SSL_KEYFILE` 一起提供。 |
| `WINDOWS_MCP_SSL_KEYFILE` | _(none)_ | HTTPS 使用的 TLS 私密金鑰檔案（.pem）路徑。必須與 `WINDOWS_MCP_SSL_CERTFILE` 一起提供。 |
| `WINDOWS_MCP_OAUTH_CLIENT_ID` | _(none)_ | HTTP 傳輸方式使用的 OAuth 用戶端識別碼。必須與 `WINDOWS_MCP_OAUTH_CLIENT_SECRET` 一起提供。 |
| `WINDOWS_MCP_OAUTH_CLIENT_SECRET` | _(none)_ | HTTP 傳輸方式使用的 OAuth 用戶端密碼。必須與 `WINDOWS_MCP_OAUTH_CLIENT_ID` 一起提供。 |
| `WINDOWS_MCP_STATELESS_HTTP` | `false` | 設為 `1`、`true`、`yes` 或 `on`，可在不保留 `Mcp-Session-Id` 連線狀態的情況下執行 `streamable-http`。適用於重新啟動後重新連線，以及水平擴充的部署。 |

### 遙測

| 變數 | 預設值 | 說明 |
|---|---|---|
| `ANONYMIZED_TELEMETRY` | `true` | 設為 `false` 可停用匿名使用情況遙測。無論此設定為何，都絕不會收集個人資料、工具引數或輸出。 |
| `POSTHOG_API_KEY` | Project default | 覆寫匿名遙測所使用的 PostHog 專案寫入金鑰。設為空字串可略過 PostHog 用戶端初始化。 |
| `POSTHOG_HOST` | `https://us.i.posthog.com` | 覆寫匿名遙測所使用的 PostHog 主機，例如自行架設的 PostHog 部署。 |

### 偵錯

| 變數 | 預設值 | 說明 |
|---|---|---|
| `WINDOWS_MCP_DEBUG` | `false` | 設為 `1`、`true`、`yes` 或 `on` 可啟用偵錯模式，將記錄層級設為 DEBUG 以輸出詳細資訊。也可透過 `--debug` CLI 旗標使用。 |

### 語言

| 變數 | 預設值 | 說明 |
|---|---|---|
| `WINDOWS_MCP_LANGUAGE` | `en` | 工具描述、伺服器指示和螢幕提示的語言：`en` 維持英文，`auto` 會依循 Windows 顯示語言，也可指定 `zh-CN` 之類的語言標記。缺少的翻譯會改用英文。會覆寫 `config.toml` 中的 `[server] language`；`--language` 則會覆寫此變數，空白值視同未設定。須重新啟動。 |

### WatchDog

| 變數 | 預設值 | 說明 |
|---|---|---|
| `WINDOWS_MCP_WATCHDOG` | `false` | 設為 `on`、`1`、`true`、`yes` 或 `enabled`（不區分大小寫）可執行 UIA 焦點監視程式。預設為關閉，因為它目前唯一的作用是以偵錯記錄記下焦點變更，卻要耗用一個背景執行緒。啟用後，它會在自己的 STA 執行緒上每 0.25 秒輪詢一次 `IUIAutomation.GetFocusedElement()`，並且只在焦點元素的 RuntimeId 變更時通知 Tree 服務。連續發生 5 次 COMError 後，它會以指數退避重建 UIA 用戶端。`PumpEvents` 只會在註冊了結構或屬性處理常式時執行；正式環境的焦點路徑不會註冊。無論如何，協助工具樹狀結構都會在每次工具呼叫時視需要建立，因此工具行為不受影響。 |

**`claude_desktop_config.json` 範例：**

本機（無安全性設定）：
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

遠端（搭配驗證 + IP 允許清單 + TLS）：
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

MCP 用戶端可存取下列工具來與 Windows 互動：

- `Click`：在螢幕上的指定座標處點按。
- `Type`：在元素上輸入文字（可選擇先清除現有文字）。
- `Scroll`：在視窗或特定區域上垂直或水平捲動。
- `Move`：將滑鼠游標移動或拖曳（設定 drag=True）到指定座標。若要進行確定性的拖曳，請搭配 `drag=True` 設定 `from_loc=[x, y]`，即可在單一工具呼叫中於明確的起點按下，並在 `loc` 放開。選用的 `duration` 會加入有限度的中間移動過程。XAML shell 介面（例如開始功能表中的磚和工作列上的釘選按鈕）不支援拖曳：它們會忽略合成的滑鼠輸入，因此即使呼叫成功，拖曳也會默默地沒有任何作用。請改用它們的操作功能表命令（開始功能表磚上的 `Move to front`、`Move left`、`Move right`）。
- `Shortcut`：按下鍵盤快速鍵（`Ctrl+c`、`Alt+Tab` 等）。
- `Wait`：暫停一段指定的時間。
- `WaitFor`：在單一工具呼叫中輪詢 UI 狀態，等待直到文字、使用中視窗、元素或焦點元素出現。
- `ControlStatus`：讀取桌面控制權的擁有者以及剩餘的使用者閒置等待時間；`release=true` 會結束 AI 控制。當使用者接手而封鎖新的工具呼叫時，此工具仍可使用。AI 控制沒有時間限制：一旦受管制的呼叫取得桌面，在各次呼叫之間桌面都會保留給 AI，直到代理程式釋放、使用者接手或伺服器停止為止。`idle_timeout_seconds` 是另一項設定：使用者收回桌面後，必須等使用者閒置達該時間，AI 才能再次取得桌面；`wait_seconds` 則是剩餘時間。控制設定會在伺服器啟動時讀取，無法在執行階段變更；請依照[桌面控制](#desktop-control)中的說明設定，然後重新啟動伺服器。在 AI 控制期間，可見的邊框以及標有 `AI` 的游標光暈會標示擁有權，而 AI 每次點按都會在點按位置顯示短暫擴散的圓環；大幅移動實體滑鼠或按下 `Ctrl+Alt+Shift+Backspace`，會將控制權交還給使用者，直到閒置達 `idle_timeout_seconds`（預設為 10）為止。擷取螢幕畫面期間，指示器會暫時隱藏，實體輸入也會被放行；這段期間的任何實體輸入都會搶先取得控制權，不過在該事件處理完成前，`ControlStatus` 可能仍會短暫回報 `ai`。逐步執行的桌面輸入會在下一個檢查點停止，但已在執行中的外部命令（例如 `PowerShell` 或 `App` 啟動）可能會在接手後繼續執行；此控制管制不會取消處理程序，也不會復原已完成的副作用。偵測到攔截程序（hook）故障時，注入的按鍵和滑鼠按鈕會以非同步方式放開，因此實體輸入可能會與仍被 AI 按住的按鍵或按鈕短暫重疊。Windows 也可能在未通知此處理程序的情況下默默移除低階攔截程序；定期替換攔截程序可縮短但無法消除這段未被偵測的期間。因此，使用者接手是盡力而為的機制，並非安全性邊界，也不保證獨占控制。
  不具工作階段的 MCP 2026-07-28 用戶端無法接收主動送出的控制狀態記錄；需要知道目前的擁有者時，應查詢 `ControlStatus`。
- `DisplayInventory`：讀取顯示器配置、工作區域、有效 DPI 和縮放比例中繼資料。
- `Screenshot`：以螢幕擷取畫面為主的快速桌面擷取，包含游標位置、使用中/已開啟的視窗以及一張影像。為了速度會略過 UI 樹狀結構擷取，當您主要需要視覺上下文時，應作為預設的第一個呼叫。支援以 0 起算的使用中 Windows 顯示器索引設定 `display=[0]` 或 `display=[0,1]`，以及以 `region=[left, top, right, bottom]`（虛擬桌面像素座標）只擷取該矩形區域而非整個螢幕；若已知道哪個區域重要，可節省 token。同時提供兩者時，`region` 優先於 `display`；無效或超出範圍的 region 會引發錯誤。擷取後，會在擷取區域內繪製短暫的橘紅色發光邊框作為視覺確認（設定 `WINDOWS_MCP_DISABLE_FLASH=1` 可停用）。
- `Snapshot`：完整的桌面狀態擷取，適用於需要可互動元素 id、可捲動區域或 `use_dom=True` 瀏覽器擷取的工作流程。支援以 `use_vision=True` 包含螢幕擷取畫面、以 0 起算的使用中 Windows 顯示器索引設定 `display=[0]` 或 `display=[0,1]`，以及以 `region=[left, top, right, bottom]`（虛擬桌面像素座標）只檢查該矩形區域而非整個螢幕；同時提供兩者時，`region` 優先於 `display`，無效或超出範圍的 region 會引發錯誤。
- `App`：依開始功能表名稱啟動應用程式，或嚴格依可執行檔路徑啟動（引數以分開的 argv 傳入，可選 cwd）；也可調整視窗大小、移動視窗以及在視窗之間切換。
- `PowerShell`：執行 PowerShell 命令。
- `FileSystem`：讀取、寫入、複製、移動、刪除、列出、搜尋和檢查檔案與目錄。
- `Scrape`：抓取整個網頁以取得資訊。
  一次讀取最多傳回 `max_output` 個字元（預設 40,000，設為 0 則關閉上限），並說明繼續讀取的行位移量；使用 `offset`/`limit` 分頁讀取較大的檔案。
- `MultiSelect`：選取多個項目（檔案、資料夾、核取方塊），可選擇搭配 Ctrl 鍵。提供 label 時會批次將 label 解析為座標。
- `MultiEdit`：在指定座標的多個輸入欄位中輸入文字。提供 label 時會批次將 label 解析為座標。
- `Clipboard`：讀取或設定 Windows 剪貼簿內容。
- `Process`：列出執行中的處理程序，或依 PID 或名稱終止處理程序。
- `Notification`：傳送含 `title` 和 `message` 的 Windows 快顯通知，並可選擇以 `app_id`（Windows AppUserModelID）將通知歸屬於其他應用程式。請參閱下方說明。
- `Registry`：讀取、寫入、刪除或列出 Windows 登錄的值和機碼。

### 快顯通知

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

Windows 只會以已註冊的 AppUserModelID（例如開始功能表中某個應用程式的 AppID）顯示來自桌面程式的快顯通知。未提供 `app_id`（或提供空值）時，快顯通知會以 Windows PowerShell 的身分傳送，其開始功能表捷徑隨 Windows 10 和 11 提供：
`{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe`。
傳送快顯通知的程式也是 Windows PowerShell，伺服器不會註冊任何項目。若已在 Windows 設定中關閉來自 Windows PowerShell 的通知，請傳入其他 `app_id`。

若要將快顯通知歸屬於其他應用程式，請在 `app_id` 中傳入其 AppUserModelID。若要在目標電腦上找出這些 ID，請在 PowerShell 中（或透過 `PowerShell` 工具）執行：

```powershell
Get-StartApps | Select-Object Name, AppID
```

請使用 `AppID` 值，而非應用程式的顯示名稱。例如，若清單中包含 `Microsoft.Windows.Explorer`，MCP 工具呼叫如下：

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


## 🤝 與我們聯繫
掌握最新消息並加入我們的社群：

- 📢 在 [X](https://x.com/CursorTouch) 上追蹤我們，取得最新消息和更新

- 💬 加入我們的 [Discord 社群](https://discord.com/invite/Aue9Yj2VzS)

## Star 歷史

[![Star History Chart](https://star-history.dera.page/svg?repos=CursorTouch/Windows-MCP&type=Date)](https://star-history.dera.page/#CursorTouch/Windows-MCP&Date)

## 🛠️ 維護者

- [@Jeomon](https://github.com/Jeomon) — 建立者
- [@tanishqbaweja](https://github.com/tanishqbaweja) — 維護者
- [@CJstate](https://github.com/CJstate) — 維護者
- [@thirawat27](https://github.com/thirawat27) — 維護者

## 👥 貢獻者

感謝所有為 Windows-MCP 做出貢獻的優秀夥伴！🎉

<a href="https://github.com/CursorTouch/Windows-MCP/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=CursorTouch/Windows-MCP" />
</a>

我們感謝每一份貢獻，無論是程式碼、文件、錯誤回報或功能建議。想要參與貢獻嗎？請參閱我們的[貢獻指南](CONTRIBUTING.md)！

## 🔒 安全性

**重要**：Windows-MCP 以完整的系統存取權運作，可能執行無法復原的作業。部署前請詳閱我們完整的安全性指南。

詳細的安全性資訊包括：
- 各工具的風險評估
- 部署建議
- 弱點回報程序
- 法規遵循與稽核指南

請閱讀我們的[安全性原則](SECURITY.md)。

## 📊 遙測

Windows-MCP 會收集使用情況資料，以協助改善 MCP 伺服器。不會追蹤任何個人資訊、工具引數或輸出。

若要停用遙測，請在 MCP 用戶端設定中將 `ANONYMIZED_TELEMETRY` 設為 `false`：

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

完整的可設定選項清單，請參閱[環境變數](#-environment-variables)一節。

若要詳細了解收集哪些資料以及如何處理，請參閱我們安全性原則中的[遙測與資料隱私權](SECURITY.md#telemetry-and-data-privacy)一節。

## 📝 限制

- 無法選取段落中特定部分的文字，因為此 MCP 依賴協助工具（a11y）樹狀結構。（⌛ 開發中。）
- `Type-Tool` 用於輸入文字，而不適合在 IDE 中撰寫程式，因為它會將程式整個輸入到檔案中。（⌛ 開發中。）
- 此 MCP 伺服器無法用來玩電子遊戲 🎮。

## 🪪 授權

本專案採用 MIT 授權條款，詳細資訊請參閱 [LICENSE](LICENSE.md) 檔案。

## 🙏 致謝

衷心感謝這些程式庫的維護者和貢獻者，感謝他們出色的工作和開放原始碼精神。

## 🤝參與貢獻

歡迎參與貢獻！設定說明和開發指南請參閱 [CONTRIBUTING](CONTRIBUTING.md)。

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
