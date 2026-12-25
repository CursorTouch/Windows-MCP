<div align="center">
  <h1>🪟 Windows-MCP</h1>

  <p>
    <a href="README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-TW.md">繁體中文</a> | 日本語 | <a href="README.ko.md">한국어</a> | <a href="README.es.md">Español</a> | <a href="README.pt-BR.md">Português (Brasil)</a> | <a href="README.de.md">Deutsch</a> | <a href="README.fr.md">Français</a> | <a href="README.ru.md">Русский</a> | <a href="README.ar.md">العربية</a> | <a href="README.th.md">ไทย</a>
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

> このページは [README.md](README.md) の翻訳です。内容が異なる場合は、英語版の README が最新です。

**Windows-MCP** は、AI エージェントと Windows オペレーティング システムをシームレスに統合する、軽量なオープンソース プロジェクトです。MCP サーバーとして LLM と Windows オペレーティング システムの橋渡しをし、エージェントが **ファイルの移動、アプリケーションの制御、UI の操作、QA テスト** などのタスクを実行できるようにします。

mcp-name: io.github.CursorTouch/Windows-MCP

## 更新情報
- Windows-MCP は [Claude Desktop Extensions](https://claude.ai/directory) で `2M+ Users` に到達しました。 
- Windows-MCP を使って構築されたエージェント [🪟Windows-Use](https://pypi.org/project/windows-use/) をお試しください。
- Windows-MCP は [PyPI](https://pypi.org/project/windows-mcp/) で入手できるようになりました (そのため `uvx windows-mcp` に対応しています)。
- Windows-MCP は [MCP Registry](https://github.com/modelcontextprotocol/registry) に追加されました。

### サポートされているオペレーティング システム

- Windows 10
- Windows 11

現在のパッケージには Python 3.14 以降が必要です。Python 3.14 は [Windows 10 以降をサポートしています](https://docs.python.org/3.14/using/windows.html#supported-versions)。それより前のバージョンの Windows は、現在のインストールではサポートされていません。

## 🎥 デモ

<https://github.com/user-attachments/assets/d0e7ed1d-6189-4de6-838a-5ef8e1cad54e>

<https://github.com/user-attachments/assets/d2b372dc-8d00-4d71-9677-4c64f5987485>

## ✨ 主な機能

- **シームレスな Windows 統合**  
  Windows の UI 要素とネイティブにやり取りし、アプリを開き、ウィンドウを制御し、ユーザー入力をシミュレートするなどの操作を行います。

- **任意の LLM を使用可能 (ビジョンは省略可能)**
   多くの自動化ツールとは異なり、Windows-MCP は従来のコンピューター ビジョン技術や特定のファインチューニング済みモデルに依存しません。任意の LLM で動作するため、複雑さとセットアップの時間を減らせます。

- **UI オートメーション向けの豊富なツール セット**  
  基本的なキーボード操作、マウス操作、ウィンドウ/UI の状態をキャプチャするためのツールが含まれています。

- **軽量かつオープンソース**  
  依存関係が最小限で、セットアップが簡単です。ソース コード全体が MIT ライセンスで公開されています。

- **カスタマイズと拡張が可能**  
  独自の自動化や AI 統合のニーズに合わせて、ツールを簡単に調整または拡張できます。

- **リアルタイムのやり取り**  
  操作と操作の間の一般的な待ち時間 (例: あるマウス クリックから次のクリックまで) は **0.2 ～ 0.5 秒** です。アクティブなアプリケーションの数、システムの負荷、LLM の推論速度によって多少変わる場合があります。

- **ブラウザー自動化のための DOM モード**  
  State-Tool の特別な `use_dom=True` モードは Web ページのコンテンツだけに焦点を当て、ブラウザーの UI 要素を除外することで、より簡潔で効率的な Web 自動化を実現します。Chrome、Edge、Firefox をサポートしています (Firefox は UIA で `RootWebArea` を公開しないため、IAccessible2 によるフォールバックを使用します)。

## 🛠️インストール

**注:** この MCP サーバーを初めてインストールするときは、`pyproject.toml` の依存関係をインストールするため、1 ～ 2 分かかる場合があります。初回の実行ではサーバーがタイムアウトすることがありますが、その場合は無視してサーバーを再起動してください。

### 前提条件

- Python 3.14 以降
- Astral の UV (パッケージ マネージャー)。`pip install uv` または `curl -LsSf https://astral.sh/uv/install.sh | sh` でインストールします。
- `App` ツールは、ローカライズされたスタート メニューの表示名と内部のアプリ名の両方を解決します。Windows の表示言語が英語である必要はありません。

### サインイン時に実行する

必要なときにサーバーを直接実行します:

```shell
uvx windows-mcp serve
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

今すぐ開始し、以降はサインインするたびに開始されるバックグラウンド タスクとしてインストールします:

```shell
windows-mcp install

# Or choose the HTTP transport and bind address explicitly
windows-mcp install --transport sse --host 127.0.0.1 --port 8000
```

これにより、`windows-mcp-server` という名前のユーザーごとのスケジュールされたタスクと、`~/.windows-mcp/start-server.cmd` にあるラッパー スクリプトが作成されます。削除するには `windows-mcp uninstall` を使用します。ログは`~/.windows-mcp/server.log` と `~/.windows-mcp/server.error.log` に書き込まれます。

<details>
  <summary>Claude Desktop にインストールする</summary>

  1. [Claude Desktop](https://claude.ai/download) をインストールします。

```shell
npm install -g @anthropic-ai/mcpb
```

  2. MCP サーバーを構成します。

  **オプション A: PyPI からインストールする (推奨)**
  
  `uvx` を使って、PyPI から最新バージョンを直接実行します。

  `claude_desktop_config.json` に次の内容を追加します:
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

  **オプション B: ソースからインストールする**

  1. リポジトリをクローンします:
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. `claude_desktop_config.json` に次の内容を追加します:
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
  3. Claude Desktop を完全に再起動し、MCP ツールの一覧にサーバーが表示されることを確認します。

  **Claude Desktop MSIX (Windows ストア)**

  MSIX パッケージ版の Claude Desktop (Microsoft Store 版) は `%APPDATA%` を仮想化します。これにより、主に次の 2 つの問題が発生します:
  1. 構成ファイルは `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json` にあります (`%APPDATA%\Claude\` ではありません)。
  2. `${__dirname}` 変数が誤った (仮想化されていない) パスに解決されるため、"Claude Directory" からの自動インストールは失敗します。

  **Windows ストア版の Claude で Windows-MCP を構成するには:**
  
  構成ファイルを手動で編集する必要があります。MSIX サンドボックス内の Electron アプリはシステムの `PATH` を継承しないため、`uvx.exe` (または `uv.exe`) の **完全な絶対パス** を使用する必要があります。

  **オプション A: 事前にインストールした実行可能ファイルを使用する**

  1. ターミナルで `uv tool install windows-mcp` を実行します。
  2. 生成された実行可能ファイルを構成で使用します:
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

  **オプション B: uvx を使用する**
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

  **オプション C: ソースからインストールする**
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

  `<user>` は Windows のユーザー名に置き換えてください。正しいパスを確認するには、`where uvx`、`where windows-mcp`、または `where uv` を実行します。構成を保存したら、Claude Desktop を完全に終了し (トレイ → [終了])、もう一度開きます。

  Claude Desktop の統合に関するその他のトラブルシューティングについては、[MCP のドキュメント](https://modelcontextprotocol.io/quickstart/server#claude-for-desktop-integration-issues) を参照してください。
</details>

<details>
  <summary>Perplexity Desktop にインストールする</summary>

  1. [Perplexity Desktop](https://apps.microsoft.com/detail/xp8jnqfbqh6pvf) をインストールします。
  2. Perplexity Desktop を開き、`Settings -> Connectors -> Add Connector -> Advanced` に移動します。
  3. 名前に `Windows-MCP` と入力し、次のいずれかの構成を貼り付けます。


  **オプション A: PyPI からインストールする (推奨)**

  ```json
  {
    "command": "uvx",
    "args": [
      "windows-mcp",
      "serve"
    ]
  }
  ```

  **オプション B: ソースからインストールする**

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

  4. `Save` をクリックし、必要に応じて Perplexity Desktop を再起動します。

Perplexity Desktop の統合に関するその他のトラブルシューティングについては、[Perplexity MCP Support](https://www.perplexity.ai/help-center/en/articles/11502712-local-and-remote-mcps-for-perplexity) を参照してください。このドキュメントには、ログの確認や一般的な問題の解決に役立つヒントが記載されています。
</details>

<details>
  <summary> Gemini CLI にインストールする</summary>

  1. Gemini CLI をインストールします。

```shell
npm install -g @google/gemini-cli
```

  2. `%USERPROFILE%/.gemini/settings.json` を開きます。
  3. `windows-mcp` の構成を追加して保存します。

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
*注: ソースから実行するには、command を `uv` に、args を `["--directory", "<path>", "run", "windows-mcp", "serve"]` に置き換えてください。*

  4. Gemini CLI を再起動します。
</details>

<details>
  <summary>Qwen Code にインストールする</summary>
  1. Qwen Code をインストールします。

```shell
npm install -g @qwen-code/qwen-code@latest
```
  2. `%USERPROFILE%/.qwen/settings.json` を開きます。
  3. `windows-mcp` の構成を追加して保存します。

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
*注: ソースから実行するには、command を `uv` に、args を `["--directory", "<path>", "run", "windows-mcp", "serve"]` に置き換えてください。*

  4. Qwen Code を再起動します。
</details>

<details>
  <summary>Codex (CLI とデスクトップ アプリ) にインストールする</summary>
  1. Codex CLI をインストールします。Codex デスクトップ アプリを使う場合は、この手順は不要です。

```shell
npm install -g @openai/codex
```
  2. `%USERPROFILE%/.codex/config.toml` を開きます。
  3. `windows-mcp` の構成を追加して保存します。

```toml
[mcp_servers.windows-mcp]
command="uvx"
args=[
  "windows-mcp",
  "serve"
]
startup_timeout_sec=60
```
*注: ソースから実行するには、command を `uv` に、args を `["--directory", "<path>", "run", "windows-mcp", "serve"]` に置き換えてください。*

*注: Codex CLI、デスクトップ アプリ、IDE 拡張機能はこの設定を共有するため、一度設定すればすべてで使えます。Codex は既定でサーバーの起動を 10 秒しか待たず、初回の `uvx` 起動では依存関係をダウンロードするため、`startup_timeout_sec` は残してください。*

  4. Codex CLI またはデスクトップ アプリを再起動します。
</details>

<details>
  <summary>Autohand Code にインストールする</summary>

  Windows のターミナルから、公開されている stdio サーバーを追加します:

  ```shell
  autohand mcp add windows-mcp uvx windows-mcp serve
  ```

  サーバーの構成を現在のプロジェクト内に保持するには、`add` の後に `--scope project` を追加します。最新のインストール方法と CLI の詳細については、[Autohand Code](https://github.com/autohandai/code-cli/) を参照してください。
</details>

<details>
  <summary>Claude Code にインストールする</summary>

  1. [Claude Code](https://code.claude.com/docs/en/setup) をインストールします:

```shell
npm install -g @anthropic-ai/claude-code
```

  2. サーバーを構成します:

  **オプション A: PyPI からインストールする (推奨)**

  `uvx` を使って、PyPI から最新バージョンを直接実行します。

  ```shell
  claude mcp add --transport stdio windows-mcp -- uvx windows-mcp serve
  ```

  **オプション B: ソースからインストールする**

  1. リポジトリをクローンします:
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. ターミナルで次のコマンドを実行します:
  ```shell
  claude mcp add --transport stdio windows-mcp -- uv --directory "<path>" run windows-mcp serve
  ```

  *注: すべてのプロジェクトでサーバーを使用できるようにするには、コマンドに `--scope user` を追加します。*

  3. ターミナルで Claude Code を再実行します。お楽しみください 🥳

  **注:** Windows で "Connection closed" エラーが発生する場合は、`uvx.exe` の完全なパスを使用してください:

  ```shell
  claude mcp add --transport stdio windows-mcp -- C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve
  ```

  サーバーが登録されていることを確認するには、`claude mcp list` を実行します。Claude Code 内では、`/mcp` を使ってサーバーの状態を確認できます。

  **起動タイムアウト。** Claude Code は MCP サーバーの起動を 30 秒間待ちます (`MCP_TIMEOUT`)。初回の `uvx` 起動では依存関係のダウンロードとインストールが行われます。また、負荷の高いマシンやウイルス対策ソフトがスキャンするマシンでは、ウォーム スタートでも 15 ～ 30 秒かかることがあるため、`/mcp` でサーバーが失敗と表示される場合があります。`uv tool install windows-mcp` で事前にインストールして `windows-mcp.exe serve` を登録するか、Claude Code を起動する前にタイムアウトを引き上げてください:

  ```powershell
  $env:MCP_TIMEOUT = "120000"; claude
  ```

  **環境変数。** `--env` で設定を渡します。たとえば、テレメトリを無効にするには次のようにします:

  ```shell
  claude mcp add --transport stdio --env ANONYMIZED_TELEMETRY=false windows-mcp -- uvx windows-mcp serve
  ```

  **大きな結果。** Claude Code は、ツールの結果が 10,000 トークンを超えると警告し、25,000 トークンで打ち切ります (`MAX_MCP_OUTPUT_TOKENS`)。50,000 文字を超えるテキストは代わりにファイルに保存されますが、`Snapshot` は例外で、最大 100,000 文字までインラインで返せます。画面を見るだけでよい場合は `Snapshot` よりも `Screenshot` を優先し、`region` または `display` を渡してキャプチャ範囲を絞り、UI ツリーが大きすぎる場合は `WINDOWS_MCP_MAX_TREE_ELEMENTS` を小さくしてください。

  **WSL (Windows Subsystem for Linux)**

  WSL から Claude Code を実行する場合でも、MCP サーバーは Windows 側で実行する必要があります (UI オートメーションに Windows API が必要なため)。WSL と Windows を橋渡しするコマンドとして `powershell.exe` を使用します:

  1. **Windows** に `uv` をインストールします (PowerShell ターミナルから):
  ```powershell
  irm https://astral.sh/uv/install.ps1 | iex
  ```

  2. **WSL ターミナル** から、サーバーを登録します:
  ```shell
  claude mcp add windows-mcp --transport stdio -s user -- powershell.exe -Command "C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve"
  ```

  `<user>` は Windows のユーザー名に置き換えてください。`-s user` フラグを指定すると、すべてのプロジェクトでサーバーを使用できるようになります。

  3. Claude Code を再起動し、`/mcp` で確認します。
</details>

## Agent Skills / Plugin Marketplace

このリポジトリは、エージェント非依存の skills プラグイン `windows-mcp` を `plugins/windows-mcp` に同梱し、汎用マーケットプレイス `.agents/plugins/marketplace.json` から公開します。Claude Code と Codex は利用例です。同じマーケットプレイス構成を理解するエージェントなら、同じプラグインをインストールできます。

### Claude Code

Claude Code 内で、このリポジトリをプラグイン マーケットプレイスとして追加し、`/plugin` から `windows-mcp` プラグインをインストールします。

```shell
/plugin marketplace add CursorTouch/Windows-MCP
```

### Codex

```shell
codex plugin marketplace add CursorTouch/Windows-MCP
codex plugin add windows-mcp@windows-mcp
```

このリポジトリが作業ディレクトリのとき、Codex は `.agents/plugins/marketplace.json` も自動検出します。

---

## 🖥️ Windows-MCP の実行

Windows-MCP は Windows マシン上で直接実行され、接続された MCP クライアントにツールを公開します。

```shell
# Runs with stdio transport (default)
uvx windows-mcp serve

# Or with SSE/Streamable HTTP for network access
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

省略可能な環境変数を設定して動作をカスタマイズできます。詳しくは、後述の [環境変数](#-environment-variables) を参照してください。

### リモート アクセスのセキュリティ

ネットワーク経由でアクセスする場合は、認証と TLS を有効にします:

```shell
windows-mcp serve --transport sse --host 0.0.0.0 \
  --auth-key "your_secret_token" \
  --ip-allowlist "203.0.113.0/24" \
  --ssl-certfile cert.pem --ssl-keyfile key.pem
```

すべてのオプションについては、[🔐 セキュリティとアクセス制御](#-security--access-control) を参照してください。

### トランスポートのオプション

| トランスポート | コマンド | 用途 |
|---|---|---|
| `stdio` (既定) | `serve --transport stdio` | Claude Desktop、Cursor などの MCP クライアントからの直接接続 |
| `sse` | `serve --transport sse --host HOST --port PORT` | Server-Sent Events によるネットワーク経由のアクセス |
| `streamable-http` | `serve --transport streamable-http --host HOST --port PORT` | HTTP ストリーミングによるネットワーク経由のアクセス (運用環境に推奨) |

---

<a name="-security--access-control"></a>

## 🔐 セキュリティとアクセス制御

### 認証
```shell
windows-mcp serve --transport sse --host 0.0.0.0 --auth-key "your_token"
```
すべての要求に `Authorization: Bearer your_token` ヘッダーが必要になります。

### IP 許可リスト
```shell
windows-mcp serve --auth-key "token" --ip-allowlist "203.0.113.0/24,198.51.100.5"
```
接続を指定した CIDR 範囲に制限します。既定では、プライベート IP とループバック IP をブロックします。

### CORS オリジン

既定では、**CORS ヘッダーは出力されません**。ブラウザーは独自の同一オリジン ポリシーによってクロスオリジン要求をブロックするため、サーバーが `localhost` 上にあっても、任意の Web サイトが MCP のコントロール プレーンにアクセスすることはできません。また、バインド アドレスに基づいて、Host ヘッダーの検証 (DNS リバインディング対策) も自動的に適用されます。

ブラウザー ベースの MCP クライアントからサーバーにアクセスする必要がある場合は、明示的なオリジンの許可リストを指定してオプトインします:

```shell
windows-mcp serve --cors-origins "https://my-client.example.com,https://other.example.com"
```

一覧に記載されたオリジンだけが `Access-Control-Allow-Origin` ヘッダーを受け取り、その他のクロスオリジン要求はすべてブラウザーによって拒否されます。同等の環境変数は `WINDOWS_MCP_CORS_ORIGINS` です。

### ツールの選択
既定では、すべてのツールが有効です。特定のツールだけを許可するには `--tools` を、特定のツールをブロックするには `--exclude-tools` を使用します。

```shell
windows-mcp serve --tools "Screenshot,Click,Snapshot"   # Enable only these tools
windows-mcp serve --exclude-tools "PowerShell,Registry" # Disable specific tools
```

ツール名の大文字と小文字は区別されません。どのツールにも一致しない名前を指定すると、ツール名の一覧を示すエラーでサーバーが停止します。

### TLS/HTTPS
```shell
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes

windows-mcp serve --ssl-certfile cert.pem --ssl-keyfile key.pem
```

### OAuth 2.0 + PKCE

静的な API キーではなく OAuth を使用する MCP クライアント (例: Claude Desktop) の場合:

```shell
windows-mcp serve --transport streamable-http --host 0.0.0.0 \
  --ssl-certfile ~/.windows-mcp/cert.pem \
  --ssl-keyfile  ~/.windows-mcp/key.pem \
  --oauth-client-id my-client \
  --oauth-client-secret my-secret
```

**Claude Desktop の構成:**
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

OAuth サーバーは次のエンドポイントを公開します:
- `GET /.well-known/oauth-authorization-server` — サーバーのメタデータ (RFC 8414)
- `GET /oauth/authorize` — 認可コード + PKCE (`S256` が必須)
- `POST /oauth/token` — トークンの交換 (クライアント シークレットが必須)
- `POST /oauth/register` — 無効。クライアントは事前に登録しておく必要があります

動的クライアント登録は無効です。リダイレクト URI はループバックの `http(s)` のみ使用できます。
認証キーと OAuth は併用できます。どちらも有効な Bearer トークンとして受け付けられます。

### 構成ファイル (`~/.windows-mcp/config.toml`)

毎回フラグを渡す代わりに、構成を `~/.windows-mcp/config.toml` に保存できます。CLI フラグは常に構成ファイルの値より優先されます。

**検索順序:**
1. `--config /path/to/config.toml`
2. `~/.windows-mcp/config.toml`

**stdio** — ローカルのみ。セキュリティ設定は不要です:
```toml
[server]
transport = "stdio"
```

**SSE** — 認証と IP 制限を使用したネットワーク アクセス:
```toml
[server]
transport = "sse"
host      = "0.0.0.0"
port      = 8000
auth_key  = "your-secret-key"

[security]
ip_allowlist = ["192.168.1.0/24"]
```

**Streamable HTTP** — 認証、TLS、ツールの除外を使用:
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

証明書ファイルとキー ファイルを同じディレクトリに配置します:

```
~/.windows-mcp/
├── config.toml
├── cert.pem
└── key.pem
```

自己署名証明書をそのディレクトリに直接生成します:

```shell
mkdir -p ~/.windows-mcp
openssl req -x509 -newkey rsa:4096 \
  -keyout ~/.windows-mcp/key.pem \
  -out ~/.windows-mcp/cert.pem \
  -days 365 -nodes
```

### ツールの説明の言語

サーバーの指示、ツールの説明、および 2 つの画面上のプロンプト (「AI がこのコンピューターを操作しています」という通知と、制御開始の確認ダイアログ) は、既定では英語です。`language` を `auto` に設定すると、Windows-MCP に翻訳が含まれている場合は Windows の表示言語に従い、`zh-CN` などのタグを指定することもできます。翻訳がない部分は英語のままになります。ウィンドウのタイトル、ボタン、その他の画面上のテキストは、常に Windows から Windows 自身の言語で提供されます。

```toml
[server]
language = "auto"   # default is "en"; "auto" follows the Windows display language, or use a tag such as "zh-CN"
```

この設定は、`WINDOWS_MCP_LANGUAGE` 環境変数、`--language` フラグ、Claude Desktop 拡張機能の "Tool Description Language" 設定でも指定できます。フラグは環境変数より優先され、環境変数は `config.toml` より優先されます。空の環境変数は未設定として扱われます。翻訳がネイティブ スピーカーによってレビューされるまで、既定は英語のままです (現時点でレビュー済みなのは中国語のみです)。

翻訳は `src/windows_mcp/language/` にあり、言語ごとに 1 つの JSON ファイルで、ファイル名はタグの言語部分です (`en.json`、`zh.json`)。各ファイルには `variants` が列挙されています。バリアントは、対象とする Windows のタグを指定し、`instructions` と `tools` (ツールの `description` と、パラメーターの説明を表す `params`) を保持します。`"*"` は、どのバリアントにも列挙されていないその言語のすべてのタグを対象とするため、`en.json` は en-US、en-GB などをカバーします:

```json
{
  "language": "zh",
  "variants": [
    {"tags": ["zh-CN", "zh-SG"], "instructions": "…", "tools": {"Click": {"description": "…"}}},
    {"tags": ["zh-TW", "zh-HK", "zh-MO"], "instructions": "…", "tools": {"Click": {"description": "…"}}}
  ]
}
```

バリアントはテキストの一部だけを翻訳してもかまいません。残りは、ファイルの `"*"` バリアントから、次に `en.json` から取得されます。`"*"` を持たないファイル (バリアントごとに文字体系が異なる中国語) では、列挙されていないタグは直接英語になります。`en.json` はコードが登録する英語と同じ内容で、両者が異なるとテストが失敗するため、ツールの説明やサーバーの指示を変更したときは、あわせて更新してください。翻訳は後の英語の変更に対してチェックされないため、同じ変更内で更新するか、まだ古いテキストを説明している翻訳をプル リクエストに記載してください。

翻訳は、中国語 (簡体字: zh-CN、zh-SG、繁体字: zh-TW、zh-HK、zh-MO)、日本語、韓国語、スペイン語、ポルトガル語 (ブラジル。pt-PT にも使用)、ドイツ語、フランス語、ロシア語で提供されています。これらはネイティブ スピーカーによるレビューを受けずに作成されたため、修正を歓迎します。特に、スタート メニューの「先頭に移動 (Move to front)」コマンドのような画面上の Windows の名前は、どの翻訳でも確認できていません。

<a name="desktop-control"></a>

### デスクトップの制御

デスクトップの制御は、既定で **relaxed** ポリシーで有効になっています。デスクトップを直接操作する操作はゲートの対象となり、バックグラウンドのツールはユーザーがコンピューターを使用している間も実行できます。
`~/.windows-mcp/config.toml` で構成します (`enabled = false` で完全に無効にすることもできます):

```toml
[control]
enabled = true
policy = "relaxed"
idle_timeout_seconds = 10.0
consent_countdown_seconds = 10
```

または、MCP サーバーの 1 回の起動に限って上書きします:

```shell
windows-mcp serve --no-control
windows-mcp serve --control --control-idle-timeout 3
windows-mcp serve --control-policy strict
```

MCP クライアントの起動引数では、これらのオプションを `serve` の後に指定します。
優先順位は CLI > 環境変数 > TOML > 既定値です。`--control` で `enabled = false` を明示的に上書きできます。タイムアウトには有限の正の秒数 (小数を含む) を指定できます。0 を指定しても制御は無効になりません。既定値は引き続き 10 秒です。

これらの設定を変更したら、Windows-MCP のサーバー プロセスを再起動してください。ホット リロードや、AI が設定を変更するためのツールはありません。`ControlStatus` は、実際に有効な `enabled`、`policy`、`idle_timeout_seconds` の値を報告し、制御がオフの場合は状態 `disabled` を報告します。

制御を無効にすると、所有権によるゲート、物理入力の保護、引き継ぎの監視、制御インジケーターがオフになります。ツールは引き続き使用でき、シリアル化されたまま実行され、挿入されたキー/ボタンのクリーンアップも維持されます。その場合、AI によるデスクトップの操作がユーザー自身の入力と干渉する可能性があります。PowerShell スクリプトも UI を操作できます。スクリーンショットのフラッシュに関する個別の設定は変わりません。制御が有効な場合、アイドル タイマーは物理入力があるたびにリセットされるため、タイマーを短くしても、ユーザーがコンピューターを使い続けている間にゲート対象の呼び出しが許可されることはありません。

AI が新しい制御期間を開始する前に、画面の端がアンバー色になり、ダイアログが `consent_countdown_seconds` からカウントダウンします。**Allow now** (今すぐ許可) を選ぶとすぐに制御が開始され、その直後 1 秒間の入力 (マウスから手を離す動作) ではデスクトップは取り戻されません。ただし、引き継ぎ用のホットキーは引き続き有効です。**Deny** (拒否) を選ぶか、ダイアログを閉じると、呼び出しは `CONTROL_DENIED` で拒否されます。応答がないままカウントダウンが終わると制御が開始されるため、無人での実行も継続できます。応答せずにカウントダウン中にマウスやキーボードを使用した場合は、ユーザーが制御を保持し、呼び出しは `USER_CONTROL` を返します。同意は、ユーザーがデスクトップを取り戻すまで有効です。エージェントが制御を解放した後でも、以降の AI の呼び出しで再度確認されることはありません。ユーザーがコンピューターを使用している間も、何も通知せずに `USER_CONTROL` を返す代わりに、このプロンプトが表示されます。ユーザーが拒否した場合、作業中にプロンプトを無視した場合、または AI からデスクトップを取り戻した場合、呼び出しは、ユーザーが `idle_timeout_seconds` の間操作しない状態になるまで、確認せずに `USER_CONTROL` を返します。
確認せずに制御を開始するには、`consent_countdown_seconds = 0` (0 ～ 60) を設定します。

AI による制御中は、マウスの小さな動きは、現在のツールを一時停止させることなくブロックされたままになります。マウスによる引き継ぎでは、往復の動きも含めて、相対的な Raw Input の移動量を 1 回ごとに合計し、既定では 500 デバイス単位に達した時点で引き継ぎます。0.5 秒間動きがないと新しい区間が始まります。デバイスを切り替えた場合や、新しい制御期間が始まった場合も合計はリセットされます。しきい値 (40 ～ 2000) を変更するには、TOML で `control.mouse_takeover_units` を設定し、サーバーを再起動してください。これはデバイス単位であり、画面のピクセルではありません。一部のタッチパッドやリモート入力デバイスなど、識別可能な相対 Raw Input を提供しないデバイスでは、`Ctrl+Alt+Shift+Backspace` を使って引き継ぐ必要があります。従来の `mouse_takeover_pixels` 設定は互換性のために引き続き受け付けられますが、引き継ぎには影響しなくなりました。

### デスクトップ ゲートのポリシー

| ポリシー | デスクトップの所有権が必要な操作 |
|---|---|
| `relaxed` (A、既定) | 直接入力: Click、Type、Scroll、Move、Shortcut、MultiSelect、MultiEdit、App の `switch` と `resize`。 |
| `balanced` (B) | A のすべてに加えて、PowerShell、Notification、App の `launch`/`launch_executable`、Process の `kill`、Clipboard の `set`。 |
| `strict` (C) | ControlStatus を除くすべてのツール。以前のゲートの動作と同じです。 |

FileSystem、Registry、Snapshot、Screenshot、Scrape、Wait、WaitFor、DisplayInventory、Process の `list`、Clipboard の `get` は、A と B では所有権のチェックを受けません。この分類はデスクトップへの干渉に関するものであり、アクセス許可やデータの安全性に関するものではありません。PowerShell は引き続き UI を操作でき、ファイル/レジストリの操作には別の副作用が生じる可能性があります。

ゲートの対象外の呼び出しは、デスクトップのリースを取得せず、そのインジケーターを有効にせず、そのツール ロックも待機しません。既存のリソースの制約は引き続き適用されます。UI Automation の操作は専用のワーカーを共有するため、長い WaitFor が他の UIA の処理を遅らせる場合があります。スクリーンショットのフラッシュは個別の設定のまま変わりません。`--no-control` は、既存の全ツールのシリアル化を維持し、ポリシーによる所有権のチェックを無効にします。

relaxed モードでは、エージェントはバックグラウンドでの作業を優先し、わかっているデスクトップへの干渉についてはユーザーと調整する必要があります。ユーザーのプロセスを妨げることやフォーカスを奪うことがわかっている場合は、既存の承認を再利用しつつ、事前に許可を得てください。これらはツールの使用に関するガイドラインであり、サーバーが強制する承認やプロセスの所有権の追跡ではありません。Clipboard は引き続き実際の Windows のクリップボードを使用します。仮想クリップボードは導入されていません。

コントリビューター向け: ツールのカテゴリと、モード固有の少数の例外は `src/windows_mcp/tools/control_policy.py` にあります。ツールやモードを追加するときは、この表を更新してください。登録のカバレッジ テストで漏れが検出されます。不明な拡張機能は、安全側に倒してゲートを使用します。ポリシーの判断を個々のツールの実装に含めないでください。

### カーソルの位置設定の失敗

Windows が `SetCursorPos` を拒否した場合、入力ツールは成功を報告したり、誤った位置でクリックやテキスト入力を続けたりせずに、エラーを返します。サーバーがアクティブな入力デスクトップにアクセスできるかどうか、および対象のアプリケーションがより高い特権で実行されていないかを確認してください。エラーには、取得できる場合は Windows のエラー コードが含まれます。拡張エラー コードを提供しない失敗もあります。これらの確認事項は診断のための提案であり、原因を特定するものではありません。Windows-MCP が自身の特権を昇格させることはありません。

### `auth` ヘルパー

認証キーを生成し、動作する構成を `~/.windows-mcp/config.toml` に保存します:

```shell
windows-mcp auth
```

認証に加えて、自己署名の TLS 証明書を生成します:

```shell
windows-mcp auth --transport streamable-http --host 0.0.0.0 --port 8000 --with-tls
```

このコマンドは、認証キーを構成ファイルに書き込み、`cert.pem` と `key.pem` を生成でき、選択したトランスポート用の MCP クライアントの構成例を出力します。

### SSRF 対策
`Scrape` ツールは、プライベート IP、ループバック、リンクローカル、URL に含まれる資格情報、HTTP 以外のスキームをブロックします。

---

<a name="-environment-variables"></a>

## ⚙️ 環境変数

特に記載がない限り、すべての変数は省略可能です。`claude_desktop_config.json` の `env` キー (または MCP クライアントの同等の構成) で設定します。

### Screenshot と Snapshot

| 変数 | 既定値 | 説明 |
|---|---|---|
| `WINDOWS_MCP_SCREENSHOT_SCALE` | `1.0` | エンコード前のスクリーンショットに適用する拡大縮小率です。`0.1`–`1.0` の範囲の浮動小数点数を指定できます。画像は既定で 1920x1080 にも制限され (`WINDOWS_MCP_MAX_IMAGE_SIZE` を参照)、2 つの係数のうち小さい方が適用されます。3840x2160 のディスプレイを全画面でキャプチャすると、`0.5` から `1.0` までのどの値でも 1920x1080 で返されます (2560x1440 の場合は `0.75` から `1.0` までのどの値でも同じです)。そのため、画像が小さくなるのはそれより小さい値を指定した場合だけです。たとえば `0.25` では、4K で 960x540 になります。1160x140 の `region` を `0.75` でキャプチャすると、870x105 で返されます。スクリーンショットが Claude Desktop のツール結果の上限 1 MB をまだ超える場合は、値を小さくしてください。設定した値が上限によって引き下げられた場合は、警告が 1 回ログに記録されます。 |
| `WINDOWS_MCP_MAX_IMAGE_SIZE` | `1920x1080` | Screenshot と Snapshot が返す画像の最大サイズで、`WIDTHxHEIGHT` の形式で指定します (例: `3840x2160`)。これより大きいキャプチャは収まるように縮小され、この係数と `WINDOWS_MCP_SCREENSHOT_SCALE` のうち小さい方が適用されます。`none` (または `off`、`0`) を設定すると上限がなくなり、`WINDOWS_MCP_SCREENSHOT_SCALE=1.0` で 4K ディスプレイを等倍でキャプチャできます。フル サイズの 4K の PNG は、Claude Desktop のツール結果の上限 1 MB を超える場合があります。無効な値はログに記録され、既定値が使用されます。 |
| `WINDOWS_MCP_SCREENSHOT_BACKEND` | `auto` | スクリーンショットのキャプチャ バックエンドです。指定できる値: `auto` (dxcam → mss → pillow の順に試行)、`dxcam`、`mss`、`pillow`。`dxcam` が使用できない場合や、GPU で問題が発生する場合は、`mss` または `pillow` を使用してください。 |
| `WINDOWS_MCP_DXCAM_IDLE_SECONDS` | `30` | `dxcam` バックエンドが、ディスプレイで最後にスクリーンショットを撮った後、そのディスプレイのキャプチャ カメラと最後のフレーム (ディスプレイあたり 6 ～ 25 MB) を保持する秒数です。この時間内に続けて撮ったスクリーンショットはカメラを再利用します。この時間を過ぎると両方が解放され、次のキャプチャでは 1 回限り約 0.1 秒のセットアップが必要になります。未設定または空の場合は、何も通知せずに既定値を使用します。数値以外、`nan`/`inf`、または `<= 0` の値は警告をログに記録し、既定値を使用します。プラットフォームのタイマーの最大値 (約 49.7 日) を超える値は、警告とともにその最大値に切り詰められます。起動時に 1 回だけ読み取られます。 |
| `WINDOWS_MCP_PROFILE_SNAPSHOT` | _(disabled)_ | `1`、`true`、`yes`、または `on` に設定すると、Screenshot/Snapshot の呼び出しについて、段階ごとのタイミング ログを出力します。キャプチャが遅い原因の診断に役立ちます。 |
| `WINDOWS_MCP_DISABLE_FLASH` | _(disabled)_ | `1`、`true`、`yes`、または `on` に設定すると、スクリーンショットのたびにキャプチャした領域を短時間強調表示する、オレンジがかった赤色に光る枠を表示しません。このフラッシュはキャプチャの *後* に透明な最前面ウィンドウに描画されるため、キャプチャした画像に写り込むことはありません。 |
| `WINDOWS_MCP_MERGE_WORD_NODES` | Chromium/Electron はオン | 同じテキスト行にある隣接した `Word` のリーフを 1 つのノードに結合します。Chromium と Electron のウィンドウでは既定でオンです。最上位ウィンドウのクラス名が `Chrome_WidgetWin` で始まるか、`Chrome_RenderWidgetHostHWND` と一致する場合に該当します（Chrome、Edge、VS Code、Cursor、Slack、Discord など）。これらのアプリはグリフごとに 1 つの単語を報告することがあり（CJK の各文字がそれぞれ個別のノードになります）、`Snapshot` の出力の大半を占めることがあります。結合すると、テキストのまとまりごとにクリック可能なノードが 1 つになります。Firefox やメモ帳などの他のアプリでは既定でオフのままなので、個々の単語をクリックできます。`1`、`true`、`yes`、`on` を指定するとすべてのウィンドウで結合し、`0`、`false`、`no`、`off` を指定するとどのウィンドウでも結合しません。未設定、空、または認識できない値ではこの既定のままです。 |

### UI Automation の走査からプロセスを除外する

| 変数 | 既定値 | 説明 |
|---|---|---|
| `WINDOWS_MCP_EXCLUDE_PROCESSES` | _(none)_ | UI Automation のウィンドウ メタデータとツリーの走査から、そのウィンドウを除外するプロセスのベース名をコンマ区切りで指定します (例: `Code.exe,Cursor.exe`)。照合では大文字と小文字は区別されず、完全一致で行われます。ワイルドカードや正規表現は使用できません。未設定または空の場合は、現在の動作が維持されます。 |

一部のアプリケーションは、UI Automation の走査中に低速になったり応答しなくなったりすることがあるアクセシビリティ ツリーを公開しています。`Snapshot` と `WaitFor` は、アクティブなウィンドウや、ツリーのキャプチャ対象として選択された他のトップレベルのハンドルを走査することがあるため、問題のあるアクセシビリティ プロバイダーが 1 つあるだけで、キャプチャが停止する可能性があります。

次のように設定します:

```text
WINDOWS_MCP_EXCLUDE_PROCESSES=Code.exe,Cursor.exe
```

プロセス名は、実行可能ファイルのベース名をコンマで区切って指定します。前後の空白を取り除いた後、大文字と小文字を区別せずに照合されます。空のエントリは無視され、重複があっても問題ありません。

ウィンドウは、そのウィンドウに対して UI Automation の呼び出しが行われる *前* に除外されるため、Snapshot の収集中にそのアクセシビリティ プロバイダーに入ることはありません。除外されたウィンドウは、アクセシビリティ ツリーだけでなく、ウィンドウの一覧やアクティブなウィンドウのメタデータからも省略され、キャプチャの失敗としても報告されません。前面のウィンドウが除外されたプロセスに属している場合、アクティブなウィンドウは報告されません。ウィンドウを所有するプロセスを特定できない場合、そのウィンドウは通常どおり照会され、走査されます。

これは除外の仕組みであり、問題を緩和するものです。[#383](https://github.com/CursorTouch/Windows-MCP/issues/383) のあらゆる形態を完全に解決するものではありません。指定したプロセスだけをスキップするため、一覧に含めていない問題のあるウィンドウによって、キャプチャが停止する可能性は残ります。

### UI Automation のタイムアウト

| 変数 | 既定値 | 説明 |
|---|---|---|
| `WINDOWS_MCP_UIA_CONNECTION_TIMEOUT_MS` | `2000` | UI Automation がウィンドウのアクセシビリティ プロバイダーへの接続を待機し、そのウィンドウを失敗として扱うまでのミリ秒数です。正の整数を指定します。それ以外の値の場合は既定値が使用されます。 |
| `WINDOWS_MCP_UIA_TRANSACTION_TIMEOUT_MS` | `5000` | プロバイダーに対する UI Automation の 1 回の呼び出しが失敗するまでにかけられるミリ秒数です。正の整数を指定します。それ以外の値の場合は既定値が使用されます。 |

ウィンドウが UI Automation に応答しなくなった場合 (UI スレッドがビジー状態、デッドロック状態、またはまだ起動中の場合)、`Snapshot`、`WaitFor`、およびその他の UI ツリー ツールは、1 回タイムアウトした後にそのウィンドウをスキップするようになりました。そのウィンドウはキャプチャの失敗として報告され、デスクトップの残りの部分は引き続き返されます。以前は、ウィンドウが回復するまで呼び出しが待機し、以降のツール呼び出しはすべてその後ろで待たされていました。これらの値を引き上げるのは、アプリケーションが 1 回のアクセシビリティ呼び出しに正当により長い時間を必要とする場合だけにしてください。アプリケーションの走査を完全に止めるには、`WINDOWS_MCP_EXCLUDE_PROCESSES` を使用します。

### デスクトップの制御の設定

物理的なキー/ボタンを離すイベントを取りこぼした場合、入力モニターは、構成されたアイドル待機時間の後に、押されたまま残っている状態を確認します。少なくとも 100 ミリ秒の間隔をあけたサンプルで、5 回連続してすべてが離されている状態であれば、古い記録が消去されます。新しい物理入力があった場合や、押されたままのキー/ボタンが報告された場合は、確認がリセットされます。これはベストエフォートです。`GetAsyncKeyState` の結果が 0 の場合は、Windows が状態を取得できないときでも、離された状態として扱われます。サンプリングを繰り返すことで一時的な読み取り値は除外されますが、照会の失敗が続いている状態とは区別できません。

| 変数 | 既定値 | 説明 |
|---|---|---|
| `WINDOWS_MCP_CONTROL` | `true` | デスクトップの制御の調整を有効にします。無効にするには `false` に設定します。`--control/--no-control` と同等です。再起動が必要です。 |
| `WINDOWS_MCP_CONTROL_POLICY` | `relaxed` | ゲートのポリシー: `relaxed`、`balanced`、または `strict`。`--control-policy` と同等です。再起動が必要です。 |
| `WINDOWS_MCP_CONTROL_IDLE_TIMEOUT` | `10.0` | 有限の正のアイドル待機時間 (秒)。`--control-idle-timeout` と同等です。再起動が必要です。 |

### セキュリティ

| 変数 | 既定値 | 説明 |
|---|---|---|
| `WINDOWS_MCP_AUTH_KEY` | _(none)_ | すべての HTTP 要求で必要な Bearer トークンです。`--auth-key` CLI フラグの代わりに使用できます。 |
| `WINDOWS_MCP_IP_ALLOWLIST` | _(none)_ | 許可するクライアント IP または CIDR 範囲のコンマ区切りの一覧です (例: `203.0.113.0/24,198.51.100.5`)。`--ip-allowlist` CLI フラグの代わりに使用できます。 |
| `WINDOWS_MCP_CORS_ORIGINS` | _(none)_ | ブラウザーからのクロスオリジン要求を許可するオリジンのコンマ区切りの一覧です (例: `https://my-client.example.com`)。未設定の場合、CORS ヘッダーは出力されません。`--cors-origins` CLI フラグの代わりに使用できます。 |
| `WINDOWS_MCP_TOOLS` | _(all enabled)_ | 有効にするツールを明示的に指定するコンマ区切りの一覧です (例: `Screenshot,Click,Snapshot`)。`--tools` CLI フラグの代わりに使用できます。 |
| `WINDOWS_MCP_EXCLUDE_TOOLS` | _(none)_ | 無効にするツールのコンマ区切りの一覧です (例: `PowerShell,Registry`)。`--exclude-tools` CLI フラグの代わりに使用できます。 |
| `WINDOWS_MCP_SSL_CERTFILE` | _(none)_ | HTTPS 用の TLS 証明書ファイル (.pem) のパスです。`WINDOWS_MCP_SSL_KEYFILE` と一緒に指定する必要があります。 |
| `WINDOWS_MCP_SSL_KEYFILE` | _(none)_ | HTTPS 用の TLS 秘密キー ファイル (.pem) のパスです。`WINDOWS_MCP_SSL_CERTFILE` と一緒に指定する必要があります。 |
| `WINDOWS_MCP_OAUTH_CLIENT_ID` | _(none)_ | HTTP トランスポート用の OAuth クライアント ID です。`WINDOWS_MCP_OAUTH_CLIENT_SECRET` と一緒に指定する必要があります。 |
| `WINDOWS_MCP_OAUTH_CLIENT_SECRET` | _(none)_ | HTTP トランスポート用の OAuth クライアント シークレットです。`WINDOWS_MCP_OAUTH_CLIENT_ID` と一緒に指定する必要があります。 |
| `WINDOWS_MCP_STATELESS_HTTP` | `false` | `1`、`true`、`yes`、または `on` に設定すると、`Mcp-Session-Id` の接続状態を使わずに `streamable-http` を実行します。再起動後の再接続や、水平スケーリングされた展開に役立ちます。 |

### テレメトリ

| 変数 | 既定値 | 説明 |
|---|---|---|
| `ANONYMIZED_TELEMETRY` | `true` | 匿名の使用状況テレメトリを無効にするには `false` に設定します。この設定にかかわらず、個人データ、ツールの引数、出力が収集されることはありません。 |
| `POSTHOG_API_KEY` | Project default | 匿名テレメトリに使用する PostHog プロジェクトの書き込みキーを上書きします。PostHog クライアントの初期化をスキップするには、空の文字列を設定します。 |
| `POSTHOG_HOST` | `https://us.i.posthog.com` | 匿名テレメトリに使用する PostHog のホストを上書きします。セルフホストの PostHog を展開している場合などに使用します。 |

### デバッグ

| 変数 | 既定値 | 説明 |
|---|---|---|
| `WINDOWS_MCP_DEBUG` | `false` | `1`、`true`、`yes`、または `on` に設定するとデバッグ モードが有効になり、ログ レベルが DEBUG に設定されて詳細な出力が得られます。`--debug` CLI フラグでも指定できます。 |

### 言語

| 変数 | 既定値 | 説明 |
|---|---|---|
| `WINDOWS_MCP_LANGUAGE` | `en` | ツールの説明、サーバーの指示、画面上のプロンプトの言語です。`en` は英語のままにし、`auto` は Windows の表示言語に従います。または、`zh-CN` などのタグを指定します。翻訳がない場合は英語にフォールバックします。`config.toml` の `[server] language` より優先され、`--language` はこの変数より優先されます。空の値は未設定として扱われます。再起動が必要です。 |

### WatchDog

| 変数 | 既定値 | 説明 |
|---|---|---|
| `WINDOWS_MCP_WATCHDOG` | `false` | `on`、`1`、`true`、`yes`、または `enabled` (大文字と小文字は区別されません) に設定すると、UIA のフォーカス ウォッチドッグを実行します。現在残っている効果はフォーカスの変更をデバッグ ログに記録することだけで、その一方でバックグラウンド スレッドを消費するため、既定ではオフになっています。有効にすると、専用の STA スレッドで 0.25 秒ごとに `IUIAutomation.GetFocusedElement()` をポーリングし、フォーカスされている要素の RuntimeId が変わったときだけ Tree サービスに通知します。COMError が 5 回連続すると、指数バックオフを使って UIA クライアントを再構築します。`PumpEvents` は、構造またはプロパティのハンドラーが登録されている間だけ実行されます。運用環境のフォーカスの経路では登録されません。いずれの場合も、アクセシビリティ ツリーはツールの呼び出しごとに必要に応じて構築されるため、ツールの動作には影響しません。 |

**`claude_desktop_config.json` の例:**

ローカル (セキュリティ設定なし):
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

リモート (認証 + IP 許可リスト + TLS):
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

## 🔨MCP ツール

MCP クライアントは、Windows を操作するために次のツールにアクセスできます:

- `Click`: 指定した座標で画面をクリックします。
- `Type`: 要素にテキストを入力します (必要に応じて既存のテキストを消去します)。
- `Scroll`: ウィンドウまたは特定の領域で、垂直方向または水平方向にスクロールします。
- `Move`: マウス ポインターを座標に移動するか、ドラッグ (drag=True を設定) します。確実にドラッグするには、`drag=True` と一緒に `from_loc=[x, y]` を設定すると、1 回のツール呼び出しで、明示した開始位置で押して `loc` で離します。任意の `duration` を指定すると、上限付きの中間移動が追加されます。スタート メニューのタイルやタスク バーにピン留めされたボタンなどの XAML シェル サーフェスでは、ドラッグはサポートされていません。これらは合成されたマウス入力を無視するため、呼び出しは成功してもドラッグでは何も起こりません。代わりに、それらのコンテキスト メニューのコマンド (スタート メニューのタイルの `Move to front`、`Move left`、`Move right`) を使用してください。
- `Shortcut`: キーボード ショートカット (`Ctrl+c`、`Alt+Tab` など) を押します。
- `Wait`: 指定した時間だけ一時停止します。
- `WaitFor`: 1 回のツール呼び出しの中で UI の状態をポーリングし、テキスト、アクティブなウィンドウ、要素、またはフォーカスされた要素が現れるまで待機します。
- `ControlStatus`: デスクトップの制御の所有者と、ユーザーのアイドル待機の残り時間を読み取ります。`release=true` で AI による制御を終了します。ユーザーの引き継ぎによって新しいツール呼び出しがブロックされている間も使用できます。AI による制御に時間制限はありません。ゲートの対象となる呼び出しがいったんデスクトップを取得すると、エージェントが解放するか、ユーザーが引き継ぐか、サーバーが停止するまで、呼び出しと呼び出しの間も AI が保持し続けます。`idle_timeout_seconds` は別の設定です。ユーザーがデスクトップを取り戻した後、AI が再び取得できるのは、ユーザーがその時間だけ操作していない状態になってからで、`wait_seconds` はその残り時間です。制御の設定はサーバーの起動時に読み込まれ、実行中には変更できません。[デスクトップの制御](#desktop-control) の説明に従って設定し、サーバーを再起動してください。AI による制御中は、画面の端の表示と `AI` のタグが付いたカーソルの光によって所有者が示され、AI がクリックするたびに、クリックした位置に短く広がるリングが表示されます。物理マウスを大きく動かすか `Ctrl+Alt+Shift+Backspace` を押すと、`idle_timeout_seconds` (既定は 10) の間操作がなくなるまで、制御がユーザーに戻ります。スクリーンショットのキャプチャ中は、インジケーターが一時的に非表示になり、物理入力が解放されます。この間に物理入力があると AI による制御は中断されますが、そのイベントが処理されるまでの短い間、`ControlStatus` が引き続き `ai` を報告することがあります。段階的なデスクトップ入力は次のチェックポイントで停止しますが、すでに実行中の外部コマンド (例: `PowerShell` や `App` による起動) は引き継ぎ後も続行することがあります。この制御のゲートは、プロセスを取り消したり、完了した副作用を元に戻したりはしません。フックの障害が検出されると、挿入されたキーとマウス ボタンは非同期に解放されるため、物理入力が、まだ押されたままの AI のキーやボタンと短時間重なることがあります。また、Windows はこのプロセスに通知せずに低レベル フックを削除することがあります。定期的にフックを置き換えることで、この検出されない時間は短くなりますが、なくなるわけではありません。したがって、ユーザーによる引き継ぎはベストエフォートであり、セキュリティ境界でも排他的な制御の保証でもありません。
  セッションのない MCP 2026-07-28 クライアントは、要求していない制御状態のログを受け取ることができません。現在の所有者が必要な場合は、`ControlStatus` を照会してください。
- `DisplayInventory`: ディスプレイのレイアウト、作業領域、実効 DPI、拡大率のメタデータを読み取ります。
- `Screenshot`: カーソル位置、アクティブなウィンドウ/開いているウィンドウ、画像を含む、スクリーンショット優先の高速なデスクトップ キャプチャです。速度のために UI ツリーの抽出を省略します。主に視覚的な状況が必要な場合は、最初に呼び出す既定のツールにしてください。0 から始まるアクティブな Windows ディスプレイのインデックスを使った `display=[0]` や `display=[0,1]` と、画面全体ではなくその四角形だけをキャプチャする `region=[left, top, right, bottom]` (仮想デスクトップのピクセル座標) をサポートしています。どの領域が重要かがすでにわかっている場合は、トークンを節約できます。両方を指定した場合は `region` が `display` より優先され、無効な region や範囲外の region はエラーになります。キャプチャの後、視覚的な確認として、キャプチャした領域の内側にオレンジがかった赤色に光る枠が短時間描画されます (無効にするには `WINDOWS_MCP_DISABLE_FLASH=1` を設定します)。
- `Snapshot`: 操作可能な要素の ID、スクロール可能な領域、または `use_dom=True` によるブラウザーの抽出が必要なワークフロー向けに、デスクトップの完全な状態をキャプチャします。スクリーンショットを含める `use_vision=True`、0 から始まるアクティブな Windows ディスプレイのインデックスを使った `display=[0]` や `display=[0,1]`、画面全体ではなくその四角形だけを調べる `region=[left, top, right, bottom]` (仮想デスクトップのピクセル座標) をサポートしています。両方を指定した場合は `region` が `display` より優先され、無効な region や範囲外の region はエラーになります。
- `App`: スタート メニューの名前で、または分割された argv と任意の cwd を指定して実行可能ファイルのパスで厳密に、アプリケーションを起動します。ウィンドウのサイズ変更、移動、切り替えも行います。
- `PowerShell`: PowerShell コマンドを実行します。
- `FileSystem`: ファイルとディレクトリの読み取り、書き込み、コピー、移動、削除、一覧表示、検索、情報の確認を行います。
- `Scrape`: 情報を得るために Web ページ全体をスクレイピングします。
  読み取りは最大 `max_output` 文字 (既定は 40,000、0 で上限を無効) を返し、続きの行オフセットを示します。大きなファイルは `offset`/`limit` でページごとに読み取ってください。
- `MultiSelect`: 必要に応じて Ctrl キーを使い、複数の項目 (ファイル、フォルダー、チェック ボックス) を選択します。label を指定した場合は、label から座標への一括解決を使用します。
- `MultiEdit`: 指定した座標にある複数の入力フィールドにテキストを入力します。label を指定した場合は、label から座標への一括解決を使用します。
- `Clipboard`: Windows のクリップボードの内容を読み取るか、設定します。
- `Process`: 実行中のプロセスを一覧表示するか、PID または名前を指定して終了します。
- `Notification`: `title` と `message`、および別のアプリからの通知として表示するための任意の `app_id` (Windows の AppUserModelID) を指定して、Windows のトースト通知を送信します。以下を参照してください。
- `Registry`: Windows レジストリの値とキーを読み取り、書き込み、削除、または一覧表示します。

### トースト通知

`Notification` に必要なのは `title` と `message` だけです:

```json
{
  "name": "Notification",
  "arguments": {
    "title": "Windows-MCP",
    "message": "Task complete"
  }
}
```

Windows がデスクトップ プログラムからのトーストを表示するのは、スタート メニューにあるアプリの AppID のような、登録済みの AppUserModelID を使用する場合だけです。`app_id` を指定しない場合 (または空の場合)、トーストは Windows PowerShell として送信されます。Windows PowerShell のスタート メニューのショートカットは Windows 10 と 11 に付属しています:
`{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe`。
トーストを送信するプログラムも Windows PowerShell であり、サーバーは何も登録しません。Windows の設定で Windows PowerShell からの通知がオフになっている場合は、別の `app_id` を渡してください。

トーストを別のアプリからの通知として表示するには、そのアプリの AppUserModelID を `app_id` に渡します。対象のマシンで ID を確認するには、PowerShell で (または `PowerShell` ツールを使って) 次のコマンドを実行します:

```powershell
Get-StartApps | Select-Object Name, AppID
```

アプリの表示名ではなく、`AppID` の値を使用してください。たとえば、一覧に `Microsoft.Windows.Explorer` が含まれている場合、MCP ツールの呼び出しは次のようになります:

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


## 🤝 コミュニティに参加する
最新情報を入手し、コミュニティに参加しましょう:

- 📢 最新のニュースと更新情報は [X](https://x.com/CursorTouch) でフォローしてください

- 💬 [Discord コミュニティ](https://discord.com/invite/Aue9Yj2VzS) に参加してください

## スターの推移

[![Star History Chart](https://star-history.dera.page/svg?repos=CursorTouch/Windows-MCP&type=Date)](https://star-history.dera.page/#CursorTouch/Windows-MCP&Date)

## 🛠️ メンテナー

- [@Jeomon](https://github.com/Jeomon) — 作成者
- [@tanishqbaweja](https://github.com/tanishqbaweja) — メンテナー
- [@CJstate](https://github.com/CJstate) — メンテナー
- [@thirawat27](https://github.com/thirawat27) — メンテナー

## 👥 コントリビューター

Windows-MCP に貢献してくださったすばらしい皆さんに感謝します! 🎉

<a href="https://github.com/CursorTouch/Windows-MCP/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=CursorTouch/Windows-MCP" />
</a>

コード、ドキュメント、バグ報告、機能の提案など、あらゆる貢献に感謝しています。貢献してみませんか? [コントリビューション ガイドライン](CONTRIBUTING.md) をご覧ください!

## 🔒 セキュリティ

**重要**: Windows-MCP はシステムへのフル アクセス権で動作し、元に戻せない操作を実行できます。展開する前に、包括的なセキュリティ ガイドラインを確認してください。

次のような詳しいセキュリティ情報については:
- ツールごとのリスク評価
- 展開に関する推奨事項
- 脆弱性の報告手順
- コンプライアンスと監査のガイドライン

[セキュリティ ポリシー](SECURITY.md) をお読みください。

## 📊 テレメトリ

Windows-MCP は、MCP サーバーの改善に役立てるために使用状況データを収集します。個人情報、ツールの引数、出力は追跡されません。

テレメトリを無効にするには、MCP クライアントの構成で `ANONYMIZED_TELEMETRY` を `false` に設定します:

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

構成可能なオプションの全一覧については、[環境変数](#-environment-variables) セクションを参照してください。

収集されるデータとその取り扱いの詳細については、セキュリティ ポリシーの [テレメトリとデータのプライバシー](SECURITY.md#telemetry-and-data-privacy) セクションを参照してください。

## 📝 制限事項

- この MCP はアクセシビリティ (a11y) ツリーに依存しているため、段落内のテキストの特定の部分を選択することはできません。(⌛ 対応中です。)
- `Type-Tool` はテキストを入力するためのもので、プログラムをファイルにまとめて一度に入力するため、IDE でのプログラミングには向いていません。(⌛ 対応中です。)
- この MCP サーバーはビデオ ゲームのプレイには使用できません 🎮。

## 🪪 ライセンス

このプロジェクトは MIT ライセンスの下で提供されています。詳しくは [LICENSE](LICENSE.md) ファイルを参照してください。

## 🙏 謝辞

これらのライブラリのメンテナーとコントリビューターの皆さんの優れた仕事とオープンソースの精神に、心から感謝します。

## 🤝コントリビューション

コントリビューションを歓迎します! セットアップ手順と開発ガイドラインについては、[CONTRIBUTING](CONTRIBUTING.md) を参照してください。

[CursorTouch](https://github.com/CursorTouch) が ❤️ を込めて作成しました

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
