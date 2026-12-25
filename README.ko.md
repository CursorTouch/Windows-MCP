<div align="center">
  <h1>🪟 Windows-MCP</h1>

  <p>
    <a href="README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.ja.md">日本語</a> | 한국어 | <a href="README.es.md">Español</a> | <a href="README.pt-BR.md">Português (Brasil)</a> | <a href="README.de.md">Deutsch</a> | <a href="README.fr.md">Français</a> | <a href="README.ru.md">Русский</a> | <a href="README.ar.md">العربية</a> | <a href="README.th.md">ไทย</a>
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

> 이 문서는 [README.md](README.md)의 번역본입니다. 내용이 서로 다르면 영어 README가 최신 버전입니다.

**Windows-MCP**는 AI 에이전트와 Windows 운영 체제를 매끄럽게 통합하는 가벼운 오픈 소스 프로젝트입니다. MCP 서버로 동작하면서 LLM과 Windows 운영 체제 사이의 간극을 메워, 에이전트가 **파일 탐색, 애플리케이션 제어, UI 상호 작용, QA 테스트** 등의 작업을 수행할 수 있게 합니다.

mcp-name: io.github.CursorTouch/Windows-MCP

## 업데이트
- Windows-MCP가 [Claude Desktop Extensions](https://claude.ai/directory)에서 `2M+ Users`를 달성했습니다. 
- Windows-MCP로 만든 에이전트인 [🪟Windows-Use](https://pypi.org/project/windows-use/)를 사용해 보세요.
- Windows-MCP를 이제 [PyPI](https://pypi.org/project/windows-mcp/)에서 사용할 수 있습니다(따라서 `uvx windows-mcp`를 지원합니다).
- Windows-MCP가 [MCP Registry](https://github.com/modelcontextprotocol/registry)에 등록되었습니다.

### 지원되는 운영 체제

- Windows 10
- Windows 11

현재 패키지에는 Python 3.14+가 필요하며, Python 3.14는 [Windows 10 이상을 지원합니다](https://docs.python.org/3.14/using/windows.html#supported-versions). 그보다 이전 버전의 Windows는 현재 설치 방식에서 지원되지 않습니다.

## 🎥 데모

<https://github.com/user-attachments/assets/d0e7ed1d-6189-4de6-838a-5ef8e1cad54e>

<https://github.com/user-attachments/assets/d2b372dc-8d00-4d71-9677-4c64f5987485>

## ✨ 주요 기능

- **매끄러운 Windows 통합**  
  Windows UI 요소와 네이티브로 상호 작용하고, 앱을 열고, 창을 제어하고, 사용자 입력을 시뮬레이션하는 등의 작업을 수행합니다.

- **모든 LLM 사용 가능(비전은 선택 사항)**
   많은 자동화 도구와 달리 Windows-MCP는 기존 컴퓨터 비전 기법이나 특정 미세 조정 모델에 의존하지 않습니다. 어떤 LLM과도 동작하므로 복잡성과 설정 시간이 줄어듭니다.

- **UI 자동화를 위한 풍부한 도구 모음**  
  기본 키보드 및 마우스 조작과 창/UI 상태 캡처를 위한 도구를 포함합니다.

- **가벼운 오픈 소스**  
  의존성이 최소화되어 설정이 쉬우며, 전체 소스 코드가 MIT 라이선스로 제공됩니다.

- **사용자 지정 및 확장 가능**  
  고유한 자동화 또는 AI 통합 요구에 맞게 도구를 쉽게 조정하거나 확장할 수 있습니다.

- **실시간 상호 작용**  
  동작 간 일반적인 지연 시간(예: 한 번의 마우스 클릭에서 다음 클릭까지)은 **0.2~0.5초**이며, 활성 애플리케이션 수와 시스템 부하, LLM의 추론 속도에 따라 조금씩 달라질 수 있습니다.

- **브라우저 자동화를 위한 DOM 모드**  
  State-Tool의 특별한 `use_dom=True` 모드는 웹 페이지 콘텐츠에만 집중하고 브라우저 UI 요소를 걸러 내어, 더 깔끔하고 효율적인 웹 자동화를 제공합니다. Chrome, Edge, Firefox를 지원합니다(Firefox는 UIA를 통해 `RootWebArea`를 노출하지 않으므로 IAccessible2 대체 경로를 사용합니다).

## 🛠️설치

**참고:** 이 MCP 서버를 처음 설치할 때는 `pyproject.toml`의 의존성을 설치하느라 1~2분 정도 걸릴 수 있습니다. 첫 실행에서 서버가 시간 초과될 수 있는데, 무시하고 다시 시작하면 됩니다.

### 필수 구성 요소

- Python 3.14+
- Astral의 UV(패키지 관리자). `pip install uv` 또는 `curl -LsSf https://astral.sh/uv/install.sh | sh`로 설치합니다.
- `App` 도구는 내부 앱 이름뿐 아니라 지역화된 시작 메뉴 표시 이름도 확인하므로, Windows 표시 언어가 영어일 필요는 없습니다.

### 로그인 시 실행

필요할 때 서버를 직접 실행합니다.

```shell
uvx windows-mcp serve
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

지금 바로 시작되고 로그인할 때마다 시작되는 백그라운드 작업으로 설치합니다.

```shell
windows-mcp install

# Or choose the HTTP transport and bind address explicitly
windows-mcp install --transport sse --host 127.0.0.1 --port 8000
```

이 명령은 사용자별 예약된 작업 `windows-mcp-server`와 래퍼 스크립트
`~/.windows-mcp/start-server.cmd`를 만듭니다. 제거하려면 `windows-mcp uninstall`을 사용합니다. 로그는
`~/.windows-mcp/server.log`와 `~/.windows-mcp/server.error.log`에 기록됩니다.

<details>
  <summary>Claude Desktop에 설치</summary>

  1. [Claude Desktop](https://claude.ai/download)을 설치합니다.

```shell
npm install -g @anthropic-ai/mcpb
```

  2. MCP 서버를 구성합니다.

  **옵션 A: PyPI에서 설치(권장)**
  
  `uvx`를 사용해 PyPI에서 최신 버전을 바로 실행합니다.

  `claude_desktop_config.json`에 다음을 추가합니다.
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

  **옵션 B: 소스에서 설치**

  1. 리포지토리를 복제합니다.
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. `claude_desktop_config.json`에 다음을 추가합니다.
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
  3. Claude Desktop을 완전히 다시 시작하고 MCP 도구 목록에 서버가 표시되는지 확인합니다.

  **Claude Desktop MSIX(Windows 스토어)**

  MSIX로 패키징된 Claude Desktop(Microsoft Store 버전)은 `%APPDATA%`를 가상화합니다. 이로 인해 두 가지 주요 문제가 생깁니다.
  1. 구성 파일은 `%APPDATA%\Claude\`가 아니라 `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json`에 있습니다.
  2. `${__dirname}` 변수가 잘못된(가상화되지 않은) 경로로 확인되므로 "Claude Directory"에서의 자동 설치가 실패합니다.

  **Windows 스토어 버전 Claude에서 Windows-MCP를 구성하려면:**
  
  구성 파일을 직접 편집해야 합니다. MSIX 샌드박스의 Electron 앱은 시스템 `PATH`를 상속하지 않으므로 `uvx.exe`(또는 `uv.exe`)의 **전체 절대 경로**를 사용해야 합니다.

  **옵션 A: 미리 설치한 실행 파일 사용**

  1. 터미널에서 `uv tool install windows-mcp`를 실행합니다.
  2. 생성된 실행 파일을 구성에 사용합니다.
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

  **옵션 B: uvx 사용**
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

  **옵션 C: 소스에서 설치**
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

  `<user>`를 Windows 사용자 이름으로 바꿉니다. 올바른 경로를 찾으려면 `where uvx`, `where windows-mcp` 또는 `where uv`를 실행합니다. 구성을 저장한 후 Claude Desktop을 완전히 종료(트레이 → 종료)했다가 다시 엽니다.

  Claude Desktop 통합 문제 해결에 대한 자세한 내용은 [MCP 문서](https://modelcontextprotocol.io/quickstart/server#claude-for-desktop-integration-issues)를 참조하세요.
</details>

<details>
  <summary>Perplexity Desktop에 설치</summary>

  1. [Perplexity Desktop](https://apps.microsoft.com/detail/xp8jnqfbqh6pvf)을 설치합니다.
  2. Perplexity Desktop을 열고 `Settings -> Connectors -> Add Connector -> Advanced`로 이동합니다.
  3. 이름을 `Windows-MCP`로 입력한 다음 아래 구성 중 하나를 붙여 넣습니다.


  **옵션 A: PyPI에서 설치(권장)**

  ```json
  {
    "command": "uvx",
    "args": [
      "windows-mcp",
      "serve"
    ]
  }
  ```

  **옵션 B: 소스에서 설치**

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

  4. `Save`를 클릭하고, 필요하면 Perplexity Desktop을 다시 시작합니다.

Perplexity Desktop 통합 문제 해결에 대한 자세한 내용은 [Perplexity MCP Support](https://www.perplexity.ai/help-center/en/articles/11502712-local-and-remote-mcps-for-perplexity)를 참조하세요. 이 문서에는 로그 확인과 일반적인 문제 해결에 유용한 팁이 들어 있습니다.
</details>

<details>
  <summary> Gemini CLI에 설치</summary>

  1. Gemini CLI를 설치합니다.

```shell
npm install -g @google/gemini-cli
```

  2. `%USERPROFILE%/.gemini/settings.json`을 엽니다.
  3. `windows-mcp` 구성을 추가하고 저장합니다.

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
*참고: 소스에서 실행하려면 command를 `uv`로, args를 `["--directory", "<path>", "run", "windows-mcp", "serve"]`로 바꿉니다.*

  4. Gemini CLI를 다시 시작합니다.
</details>

<details>
  <summary>Qwen Code에 설치</summary>
  1. Qwen Code를 설치합니다.

```shell
npm install -g @qwen-code/qwen-code@latest
```
  2. `%USERPROFILE%/.qwen/settings.json`을 엽니다.
  3. `windows-mcp` 구성을 추가하고 저장합니다.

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
*참고: 소스에서 실행하려면 command를 `uv`로, args를 `["--directory", "<path>", "run", "windows-mcp", "serve"]`로 바꿉니다.*

  4. Qwen Code를 다시 시작합니다.
</details>

<details>
  <summary>Codex(CLI 및 데스크톱 앱)에 설치</summary>
  1. Codex CLI를 설치합니다. Codex 데스크톱 앱을 사용한다면 이 단계는 건너뜁니다.

```shell
npm install -g @openai/codex
```
  2. `%USERPROFILE%/.codex/config.toml`을 엽니다.
  3. `windows-mcp` 구성을 추가하고 저장합니다.

```toml
[mcp_servers.windows-mcp]
command="uvx"
args=[
  "windows-mcp",
  "serve"
]
startup_timeout_sec=60
```
*참고: 소스에서 실행하려면 command를 `uv`로, args를 `["--directory", "<path>", "run", "windows-mcp", "serve"]`로 바꿉니다.*

*참고: Codex CLI, 데스크톱 앱, IDE 확장은 이 설정을 공유하므로 한 번만 설정하면 모두에 적용됩니다. Codex는 기본적으로 서버 시작을 10초만 기다리고, 처음 `uvx`로 시작할 때는 종속성을 다운로드하므로 `startup_timeout_sec`를 그대로 두세요.*

  4. Codex CLI 또는 데스크톱 앱을 다시 시작합니다.
</details>

<details>
  <summary>Autohand Code에 설치</summary>

  Windows 터미널에서 게시된 stdio 서버를 추가합니다.

  ```shell
  autohand mcp add windows-mcp uvx windows-mcp serve
  ```

  서버 구성을 현재 프로젝트에 유지하려면 `add` 뒤에 `--scope project`를 추가합니다. 최신 설치 방법과 CLI 세부 정보는 [Autohand Code](https://github.com/autohandai/code-cli/)를 참조하세요.
</details>

<details>
  <summary>Claude Code에 설치</summary>

  1. [Claude Code](https://code.claude.com/docs/en/setup)를 설치합니다.

```shell
npm install -g @anthropic-ai/claude-code
```

  2. 서버를 구성합니다.

  **옵션 A: PyPI에서 설치(권장)**

  `uvx`를 사용해 PyPI에서 최신 버전을 바로 실행합니다.

  ```shell
  claude mcp add --transport stdio windows-mcp -- uvx windows-mcp serve
  ```

  **옵션 B: 소스에서 설치**

  1. 리포지토리를 복제합니다.
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. 터미널에서 다음 명령을 실행합니다.
  ```shell
  claude mcp add --transport stdio windows-mcp -- uv --directory "<path>" run windows-mcp serve
  ```

  *참고: 모든 프로젝트에서 서버를 사용할 수 있게 하려면 명령에 `--scope user`를 추가합니다.*

  3. 터미널에서 Claude Code를 다시 실행합니다. 즐겁게 사용하세요 🥳

  **참고:** Windows에서 "Connection closed" 오류가 발생하면 `uvx.exe`의 전체 경로를 사용합니다.

  ```shell
  claude mcp add --transport stdio windows-mcp -- C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve
  ```

  서버가 등록되었는지 확인하려면 `claude mcp list`를 실행합니다. Claude Code 안에서는 `/mcp`로 서버 상태를 확인합니다.

  **시작 시간 초과.** Claude Code는 MCP 서버가 시작될 때까지 30초(`MCP_TIMEOUT`) 동안 기다립니다. 첫 번째 `uvx` 실행은 의존성을 다운로드하고 설치하며, 사용량이 많거나 바이러스 백신이 검사하는 컴퓨터에서는 웜 스타트도 15~30초가 걸릴 수 있으므로 `/mcp`에서 서버가 실패로 표시될 수 있습니다. `uv tool install windows-mcp`로 미리 설치하고 `windows-mcp.exe serve`를 등록하거나, Claude Code를 시작하기 전에 시간 제한을 늘립니다.

  ```powershell
  $env:MCP_TIMEOUT = "120000"; claude
  ```

  **환경 변수.** `--env`로 설정을 전달합니다. 예를 들어 원격 분석을 끄려면 다음과 같이 합니다.

  ```shell
  claude mcp add --transport stdio --env ANONYMIZED_TELEMETRY=false windows-mcp -- uvx windows-mcp serve
  ```

  **큰 결과.** Claude Code는 도구 결과가 10,000 토큰을 넘으면 경고하고 25,000 토큰(`MAX_MCP_OUTPUT_TOKENS`)으로 제한합니다. 50,000자를 넘는 텍스트는 대신 파일에 저장되지만, `Snapshot`은 인라인으로 최대 100,000자까지 허용합니다. 화면만 보면 되는 경우에는 `Snapshot`보다 `Screenshot`을 사용하고, `region` 또는 `display`를 전달해 캡처 범위를 줄이고, UI 트리가 너무 크면 `WINDOWS_MCP_MAX_TREE_ELEMENTS`를 낮춥니다.

  **WSL(Linux용 Windows 하위 시스템)**

  WSL에서 Claude Code를 실행하더라도 MCP 서버는 Windows 쪽에서 실행되어야 합니다(UI 자동화에 Windows API가 필요하기 때문). WSL과 Windows를 연결하려면 `powershell.exe`를 명령으로 사용합니다.

  1. **Windows**에 `uv`를 설치합니다(PowerShell 터미널에서).
  ```powershell
  irm https://astral.sh/uv/install.ps1 | iex
  ```

  2. **WSL 터미널**에서 서버를 등록합니다.
  ```shell
  claude mcp add windows-mcp --transport stdio -s user -- powershell.exe -Command "C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve"
  ```

  `<user>`를 Windows 사용자 이름으로 바꿉니다. `-s user` 플래그를 사용하면 모든 프로젝트에서 서버를 사용할 수 있습니다.

  3. Claude Code를 다시 시작하고 `/mcp`로 확인합니다.
</details>

## Agent Skills / Plugin Marketplace

이 저장소는 에이전트에 종속되지 않는 skills 플러그인 `windows-mcp` 를 `plugins/windows-mcp` 에 포함하고, 일반 마켓플레이스 목록 `.agents/plugins/marketplace.json` 에서 제공합니다. Claude Code 와 Codex 는 예시이며, 같은 마켓플레이스 구성을 이해하는 에이전트라면 동일한 플러그인을 설치할 수 있습니다.

### Claude Code

Claude Code 안에서 이 저장소를 플러그인 마켓플레이스로 추가한 다음 `/plugin` 에서 `windows-mcp` 플러그인을 설치하세요.

```shell
/plugin marketplace add CursorTouch/Windows-MCP
```

### Codex

```shell
codex plugin marketplace add CursorTouch/Windows-MCP
codex plugin add windows-mcp@windows-mcp
```

이 저장소가 작업 디렉터리일 때 Codex 는 `.agents/plugins/marketplace.json` 도 자동으로 찾습니다.

---

## 🖥️ Windows-MCP 실행

Windows-MCP는 Windows 컴퓨터에서 직접 실행되며 연결된 MCP 클라이언트에 도구를 제공합니다.

```shell
# Runs with stdio transport (default)
uvx windows-mcp serve

# Or with SSE/Streamable HTTP for network access
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

선택적 환경 변수를 설정해 동작을 사용자 지정할 수 있습니다. 아래의 [환경 변수](#-environment-variables)를 참조하세요.

### 원격 액세스 보안

네트워크 액세스를 사용하려면 인증과 TLS를 활성화합니다.

```shell
windows-mcp serve --transport sse --host 0.0.0.0 \
  --auth-key "your_secret_token" \
  --ip-allowlist "203.0.113.0/24" \
  --ssl-certfile cert.pem --ssl-keyfile key.pem
```

전체 옵션은 [🔐 보안 및 액세스 제어](#-security--access-control)를 참조하세요.

### 전송 옵션

| 전송 | 명령 | 사용 사례 |
|---|---|---|
| `stdio` (기본값) | `serve --transport stdio` | Claude Desktop, Cursor 등 MCP 클라이언트에서 직접 연결 |
| `sse` | `serve --transport sse --host HOST --port PORT` | Server-Sent Events를 통한 네트워크 액세스 |
| `streamable-http` | `serve --transport streamable-http --host HOST --port PORT` | HTTP 스트리밍을 통한 네트워크 액세스(프로덕션 환경에 권장) |

---

<a name="-security--access-control"></a>

## 🔐 보안 및 액세스 제어

### 인증
```shell
windows-mcp serve --transport sse --host 0.0.0.0 --auth-key "your_token"
```
모든 요청에 `Authorization: Bearer your_token` 헤더가 필요합니다.

### IP 허용 목록
```shell
windows-mcp serve --auth-key "token" --ip-allowlist "203.0.113.0/24,198.51.100.5"
```
지정한 CIDR 범위로만 연결을 제한합니다. 기본적으로 사설/루프백 IP를 차단합니다.

### CORS 원본

기본적으로 **CORS 헤더를 보내지 않습니다**. 브라우저는 자체 동일 출처 정책(Same-Origin Policy)으로 교차 출처 요청을 차단하므로, 서버가 `localhost`에 있더라도 임의의 웹 사이트가 MCP 제어 영역에 접근할 수 없습니다. 바인드 주소에 따라 Host 헤더 유효성 검사(DNS 리바인딩 방지)도 자동으로 적용됩니다.

브라우저 기반 MCP 클라이언트가 서버에 접근해야 한다면 명시적인 원본 허용 목록으로 옵트인합니다.

```shell
windows-mcp serve --cors-origins "https://my-client.example.com,https://other.example.com"
```

나열된 원본만 `Access-Control-Allow-Origin` 헤더를 받으며, 그 밖의 교차 출처 요청은 모두 브라우저가 거부합니다. 같은 역할을 하는 환경 변수는 `WINDOWS_MCP_CORS_ORIGINS`입니다.

### 도구 선택
기본적으로 모든 도구가 활성화되어 있습니다. 특정 도구만 허용하려면 `--tools`를, 특정 도구를 차단하려면 `--exclude-tools`를 사용합니다.

```shell
windows-mcp serve --tools "Screenshot,Click,Snapshot"   # Enable only these tools
windows-mcp serve --exclude-tools "PowerShell,Registry" # Disable specific tools
```

도구 이름은 대소문자를 구분하지 않습니다. 어떤 도구와도 일치하지 않는 이름이 있으면 서버는 도구 이름 목록을 보여 주는 오류와 함께 중지됩니다.

### TLS/HTTPS
```shell
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes

windows-mcp serve --ssl-certfile cert.pem --ssl-keyfile key.pem
```

### OAuth 2.0 + PKCE

정적 API 키 대신 OAuth를 사용하는 MCP 클라이언트(예: Claude Desktop)의 경우:

```shell
windows-mcp serve --transport streamable-http --host 0.0.0.0 \
  --ssl-certfile ~/.windows-mcp/cert.pem \
  --ssl-keyfile  ~/.windows-mcp/key.pem \
  --oauth-client-id my-client \
  --oauth-client-secret my-secret
```

**Claude Desktop 구성:**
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

OAuth 서버는 다음을 제공합니다.
- `GET /.well-known/oauth-authorization-server` — 서버 메타데이터(RFC 8414)
- `GET /oauth/authorize` — 인증 코드 + PKCE(`S256` 필수)
- `POST /oauth/token` — 토큰 교환(클라이언트 암호 필수)
- `POST /oauth/register` — 비활성화됨. 클라이언트는 미리 프로비저닝해야 합니다.

동적 클라이언트 등록은 비활성화되어 있습니다. 리디렉션 URI는 루프백 `http(s)`만 허용됩니다.
인증 키와 OAuth를 함께 사용할 수 있으며, 둘 다 유효한 Bearer 토큰으로 허용됩니다.

### 구성 파일(`~/.windows-mcp/config.toml`)

매번 플래그를 전달하는 대신 구성을 `~/.windows-mcp/config.toml`에 저장합니다. CLI 플래그는 항상 구성 파일 값보다 우선합니다.

**검색 순서:**
1. `--config /path/to/config.toml`
2. `~/.windows-mcp/config.toml`

**stdio** — 로컬 전용, 보안 설정 불필요:
```toml
[server]
transport = "stdio"
```

**SSE** — 인증 및 IP 제한을 적용한 네트워크 액세스:
```toml
[server]
transport = "sse"
host      = "0.0.0.0"
port      = 8000
auth_key  = "your-secret-key"

[security]
ip_allowlist = ["192.168.1.0/24"]
```

**Streamable HTTP** — 인증, TLS, 도구 제외 적용:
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

인증서 파일과 키 파일을 같은 디렉터리에 둡니다.

```
~/.windows-mcp/
├── config.toml
├── cert.pem
└── key.pem
```

자체 서명 인증서를 해당 디렉터리에 바로 생성합니다.

```shell
mkdir -p ~/.windows-mcp
openssl req -x509 -newkey rsa:4096 \
  -keyout ~/.windows-mcp/key.pem \
  -out ~/.windows-mcp/cert.pem \
  -days 365 -nodes
```

### 도구 설명 언어

서버 지침, 도구 설명, 그리고 두 가지 화면 프롬프트("AI가 이 컴퓨터를 제어하고 있습니다" 알림과
제어 시작 확인 대화 상자)는 기본적으로 영어입니다. `language`를 `auto`로 설정하면 Windows-MCP에
번역이 포함된 경우 Windows 표시 언어를 따르며, `zh-CN` 같은 태그를 지정할 수도 있습니다.
번역되지 않은 부분은 영어로 유지됩니다. 창 제목, 단추 및 기타 화면 텍스트는 항상 Windows에서
해당 언어로 제공됩니다.

```toml
[server]
language = "auto"   # default is "en"; "auto" follows the Windows display language, or use a tag such as "zh-CN"
```

`WINDOWS_MCP_LANGUAGE` 환경 변수, `--language` 플래그, Claude Desktop 확장의
"Tool Description Language" 설정으로도 지정할 수 있습니다. 플래그가 환경 변수보다, 환경 변수가
`config.toml`보다 우선하며, 빈 환경 변수는 설정되지 않은 것으로 간주합니다.
번역을 원어민이 검토하기 전까지는 영어가 기본값입니다(현재 검토된 언어는 중국어뿐입니다).

번역은 `src/windows_mcp/language/`에 있으며, 언어마다 태그의 언어 부분으로 이름을 붙인 JSON 파일이
하나씩 있습니다(`en.json`, `zh.json`). 각 파일에는 `variants`가 나열됩니다. 각 variant는 자신이 담당하는
Windows 태그를 지정하고 `instructions`와 `tools`(도구의 `description`, 매개 변수 설명인 `params`)를
담습니다. `"*"`는 어떤 variant에도 나열되지 않은 해당 언어의 모든 태그를 담당하므로, `en.json`은
en-US, en-GB 및 나머지를 모두 다룹니다.

```json
{
  "language": "zh",
  "variants": [
    {"tags": ["zh-CN", "zh-SG"], "instructions": "…", "tools": {"Click": {"description": "…"}}},
    {"tags": ["zh-TW", "zh-HK", "zh-MO"], "instructions": "…", "tools": {"Click": {"description": "…"}}}
  ]
}
```

variant는 텍스트의 일부만 번역할 수도 있습니다. 나머지는 파일의 `"*"` variant에서, 그다음 `en.json`에서
가져옵니다. `"*"`가 없는 파일(variant가 서로 다른 문자 체계인 중국어)은 나열하지 않은 태그를 곧바로 영어로
보냅니다. `en.json`은 코드에 등록된 영어이며 둘이 다르면 테스트가 실패하므로, 도구 설명이나 서버 지침을
변경할 때마다 함께 업데이트합니다. 번역은 이후의 영어 변경 사항과 대조 검사되지 않으므로, 같은 변경에서
번역도 업데이트하거나 어떤 번역이 아직 이전 텍스트를 설명하는지 끌어오기 요청에 적어 둡니다.

번역은 중국어(간체: zh-CN, zh-SG, 번체: zh-TW, zh-HK, zh-MO), 일본어, 한국어, 스페인어, 포르투갈어
(브라질, pt-PT에도 사용), 독일어, 프랑스어, 러시아어로 제공됩니다. 원어민의 검토 없이 작성되었으므로
수정 제안을 환영합니다. 특히 시작 메뉴의 "Move to front" 명령처럼 어떤 번역에서도 확인할 수 없었던
Windows 화면 이름에 대한 수정을 환영합니다.

<a name="desktop-control"></a>

### 바탕 화면 제어

바탕 화면 제어는 기본적으로 **relaxed** 정책으로 활성화되어 있습니다. 직접적인 바탕 화면 동작은
게이트를 거치고, 백그라운드 도구는 사용자가 컴퓨터를 사용하는 동안에도 실행될 수 있습니다.
`~/.windows-mcp/config.toml`에서 구성합니다(`enabled = false`로 완전히 비활성화할 수도 있음).

```toml
[control]
enabled = true
policy = "relaxed"
idle_timeout_seconds = 10.0
consent_countdown_seconds = 10
```

또는 MCP 서버를 한 번 실행할 때만 재정의합니다.

```shell
windows-mcp serve --no-control
windows-mcp serve --control --control-idle-timeout 3
windows-mcp serve --control-policy strict
```

MCP 클라이언트의 실행 인수에서는 이 옵션을 `serve` 뒤에 둡니다.
우선순위는 CLI > 환경 변수 > TOML > 기본값입니다. `--control`은 `enabled = false`를
명시적으로 재정의할 수 있습니다. 시간 제한에는 유한한 양의 초(소수 포함)를 지정할 수 있으며,
0을 지정해도 제어가 비활성화되지 않습니다. 기본값은 계속 10초입니다.

이 설정을 변경한 후에는 Windows-MCP 서버 프로세스를 다시 시작합니다. 핫 리로드나 AI 구성 도구는
없습니다. `ControlStatus`는 실제로 적용된 `enabled`
`policy`, `idle_timeout_seconds` 값을 보고하며, 제어가 꺼져 있으면 상태를 `disabled`로 보고합니다.

제어를 비활성화하면 소유권 게이트, 물리적 입력 보호, 제어권 되찾기 모니터링, 제어 표시기가
꺼집니다. 도구는 계속 사용할 수 있고 직렬화되며, 주입된 키/단추 정리도 유지됩니다. 이 경우 AI의 바탕 화면
동작이 사용자 자신의 입력을 방해할 수 있으며, PowerShell 스크립트로도 UI를 조작할 수 있습니다. 별도의
스크린샷 깜박임 설정은 바뀌지 않습니다. 제어가 활성화되어 있으면 물리적 입력이 있을 때 유휴 타이머가 다시
시작되므로, 타이머를 줄여도 사용자가 컴퓨터를 계속 사용하는 동안에는 게이트를 거치는 호출이 허용되지 않습니다.

AI가 새 제어 기간을 시작하기 전에 화면 가장자리가 호박색으로 바뀌고 대화 상자가
`consent_countdown_seconds`부터 카운트다운합니다. **Allow now**를 누르면 즉시 제어가 시작되며,
그 직후 1초 동안의 입력(마우스에서 손을 떼는 동작)으로는 바탕 화면을 되찾지 않습니다. 단, 제어권 되찾기
바로 가기 키는 계속 작동합니다. **Deny**(또는 대화 상자 닫기)를 선택하면 `CONTROL_DENIED`로 호출이 거부되며,
응답하지 않은 채 카운트다운이 끝나면 제어가 시작되므로 무인 실행도 계속 동작합니다. 응답하지 않고 카운트다운
중에 마우스나 키보드를 사용하면 사용자가 제어권을 유지하고 호출은 `USER_CONTROL`을 반환합니다. 동의는
사용자가 바탕 화면을 되찾을 때까지 유지되며, 에이전트가 제어를 해제한 후에도 이후의 AI 호출은 다시 묻지
않습니다. 사용자가 컴퓨터를 사용하는 중에도 조용히 `USER_CONTROL`을 반환하는 대신 확인 창이 표시됩니다.
거부하거나, 작업 중에 무시하거나, AI에게서 바탕 화면을 되찾은 후에는 `idle_timeout_seconds` 동안 유휴
상태가 될 때까지 묻지 않고 `USER_CONTROL`을 반환합니다. 묻지 않고 제어를 시작하려면
`consent_countdown_seconds = 0`(0–60)으로 설정합니다.

AI 제어 중에는 작은 마우스 움직임이 현재 도구를 일시 중지하지 않고 계속 차단됩니다. 마우스로 제어권을
되찾을 때는 앞뒤로 움직인 것을 포함해 각 상대 원시 입력(raw input) 이동 거리를 합산하며, 기본적으로
500 장치 단위에 도달하면 제어권을 되찾습니다. 움직임 없이 0.5초가 지나면 새 구간이 시작되고, 장치를
바꾸거나 새 제어 기간이 시작될 때도 합계가 초기화됩니다. 임계값(40–2000)을 바꾸려면 TOML에서
`control.mouse_takeover_units`를 설정한 다음 서버를 다시 시작합니다. 이 값은 화면 픽셀이 아니라 장치
단위입니다. 일부 터치패드와 원격 입력 장치처럼 식별 가능한 상대 원시 입력을 제공하지 않는 장치는
`Ctrl+Alt+Shift+Backspace`로 제어권을 되찾아야 합니다. 이전의 `mouse_takeover_pixels` 설정은
호환성을 위해 계속 허용되지만 더 이상 제어권 되찾기에 영향을 주지 않습니다.

### 바탕 화면 게이트 정책

| 정책 | 바탕 화면 소유권이 필요한 작업 |
|---|---|
| `relaxed` (A, 기본값) | 직접 입력: Click, Type, Scroll, Move, Shortcut, MultiSelect, MultiEdit, App `switch` 및 `resize`. |
| `balanced` (B) | A의 모든 항목과 PowerShell, Notification, App `launch`/`launch_executable`, Process `kill`, Clipboard `set`. |
| `strict` (C) | ControlStatus를 제외한 모든 도구. 이전 게이트 동작과 같습니다. |

A와 B에서는 FileSystem, Registry, Snapshot, Screenshot, Scrape, Wait, WaitFor, DisplayInventory,
Process `list`, Clipboard `get`이 소유권 검사를 거치지 않습니다. 이 분류는 바탕 화면 방해에
관한 것이며 권한이나 데이터 안전에 관한 것이 아닙니다. PowerShell은 여전히 UI를 조작할 수 있고,
파일/레지스트리 작업에는 다른 부작용이 있을 수 있습니다.

게이트를 거치지 않는 호출은 바탕 화면 임대(lease)를 획득하지 않고, 표시기를 활성화하지 않으며,
도구 잠금을 기다리지 않습니다. 기존 리소스 제약은 그대로 적용됩니다. UI 자동화 작업은 전용 작업자를
공유하므로 오래 걸리는 WaitFor가 다른 UIA 작업을 지연시킬 수 있습니다. 별도의 스크린샷 깜박임은
바뀌지 않습니다. `--no-control`은 기존의 전체 도구 직렬화를 유지하고 정책의 소유권 검사를 재정의합니다.

relaxed 모드에서 에이전트는 백그라운드 작업을 우선하고, 알려진 바탕 화면 방해는 사용자와 조율해야 합니다.
사용자의 프로세스를 방해하거나 포커스를 가져갈 것을 알고 있다면 먼저 허가를 받되, 기존 승인이 있으면
재사용합니다. 이는 도구 사용 지침이며, 서버가 강제하는 승인이나 프로세스 소유권 추적이 아닙니다.
Clipboard는 계속 실제 Windows 클립보드를 사용하며, 가상 클립보드는 도입되지 않습니다.

기여자 참고: 도구 범주와 몇 가지 모드별 예외는 `src/windows_mcp/tools/control_policy.py`에 있습니다.
도구나 모드를 추가할 때 이 표를 업데이트합니다. 등록 범위 테스트가 누락을 감지합니다. 알 수 없는 확장은
보수적으로 게이트를 사용합니다. 정책 결정은 개별 도구 구현에 넣지 않습니다.

### 커서 위치 지정 실패

Windows가 `SetCursorPos`를 거부하면 입력 도구는 성공을 보고하거나 잘못된 위치에서 클릭이나 텍스트 입력을
계속하는 대신 오류를 반환합니다. 서버가 활성 입력 데스크톱에 액세스할 수 있는지, 대상 애플리케이션이 더 높은
권한으로 실행 중인지 확인합니다. 오류에는 가능한 경우 Windows 오류 코드가 포함되며, 일부 실패는 확장 오류
코드를 제공하지 않습니다. 이 확인 사항은 진단을 위한 제안이며 원인을 판정하는 것이 아닙니다. Windows-MCP는
스스로 권한을 상승시키지 않습니다.

### `auth` 도우미

인증 키를 생성하고 동작하는 구성을 `~/.windows-mcp/config.toml`에 저장합니다.

```shell
windows-mcp auth
```

인증 키와 함께 자체 서명 TLS 인증서를 생성합니다.

```shell
windows-mcp auth --transport streamable-http --host 0.0.0.0 --port 8000 --with-tls
```

이 명령은 인증 키를 구성 파일에 기록하고, `cert.pem`과 `key.pem`을 생성할 수 있으며, 선택한 전송에 대한 MCP 클라이언트 구성 예제를 출력합니다.

### SSRF 방지
`Scrape` 도구는 사설 IP, 루프백, 링크 로컬, URL에 포함된 자격 증명, HTTP가 아닌 스키마를 차단합니다.

---

<a name="-environment-variables"></a>

## ⚙️ 환경 변수

따로 언급하지 않는 한 모든 변수는 선택 사항입니다. `claude_desktop_config.json`의 `env` 키(또는 MCP 클라이언트의 해당 구성)로 설정합니다.

### Screenshot 및 Snapshot

| 변수 | 기본값 | 설명 |
|---|---|---|
| `WINDOWS_MCP_SCREENSHOT_SCALE` | `1.0` | 인코딩 전에 스크린샷에 적용하는 배율입니다. `0.1`–`1.0` 범위의 부동 소수점 값을 허용합니다. 이미지는 기본적으로 1920x1080으로도 제한되며(`WINDOWS_MCP_MAX_IMAGE_SIZE` 참조), 두 배율 중 더 작은 값이 적용됩니다. 3840x2160 디스플레이의 전체 화면 캡처는 `0.5`부터 `1.0`까지의 어떤 값에서도 1920x1080으로 반환되므로(2560x1440은 `0.75`부터 `1.0`까지), 그보다 낮은 값만 이미지를 더 작게 만듭니다. 예를 들어 4K에서 `0.25`는 960x540이 됩니다. `0.75`에서 1160x140 `region`은 870x105로 반환됩니다. 스크린샷이 여전히 Claude Desktop의 1MB 도구 결과 제한을 넘으면 값을 낮춥니다. 상한 때문에 설정한 값이 낮아지면 경고가 한 번 기록됩니다. |
| `WINDOWS_MCP_MAX_IMAGE_SIZE` | `1920x1080` | Screenshot과 Snapshot이 반환하는 최대 이미지 크기로, `WIDTHxHEIGHT` 형식입니다(예: `3840x2160`). 이보다 큰 캡처는 맞게 축소되며, 이 배율과 `WINDOWS_MCP_SCREENSHOT_SCALE` 중 더 작은 값이 적용됩니다. `none`(또는 `off`, `0`)으로 설정하면 상한이 제거되어 `WINDOWS_MCP_SCREENSHOT_SCALE=1.0`으로 4K 디스플레이를 1:1로 캡처할 수 있습니다. 전체 크기 4K PNG는 Claude Desktop의 1MB 도구 결과 제한을 넘을 수 있습니다. 잘못된 값은 기록되고 기본값이 사용됩니다. |
| `WINDOWS_MCP_SCREENSHOT_BACKEND` | `auto` | 스크린샷 캡처 백엔드입니다. 허용되는 값: `auto`(dxcam → mss → pillow 순서로 시도), `dxcam`, `mss`, `pillow`. `dxcam`을 사용할 수 없거나 GPU에서 문제가 생기면 `mss` 또는 `pillow`를 사용합니다. |
| `WINDOWS_MCP_DXCAM_IDLE_SECONDS` | `30` | `dxcam` 백엔드가 디스플레이의 마지막 스크린샷 이후 해당 디스플레이의 캡처 카메라와 마지막 프레임(디스플레이당 6–25MB)을 유지하는 시간(초)입니다. 이 시간 안에 연달아 찍은 스크린샷은 카메라를 재사용하고, 시간이 지나면 둘 다 해제되어 다음 캡처에서 한 번 약 0.1초의 설정 시간이 듭니다. 설정하지 않거나 비워 두면 조용히 기본값을 사용합니다. 숫자가 아닌 값, `nan`/`inf` 또는 `<= 0`인 값은 경고를 기록하고 기본값을 사용합니다. 플랫폼 타이머 최대값(약 49.7일)을 넘는 값은 경고와 함께 최대값으로 제한됩니다. 시작 시 한 번 읽습니다. |
| `WINDOWS_MCP_PROFILE_SNAPSHOT` | _(disabled)_ | `1`, `true`, `yes` 또는 `on`으로 설정하면 Screenshot/Snapshot 호출의 단계별 시간 로그를 출력합니다. 느린 캡처를 진단할 때 유용합니다. |
| `WINDOWS_MCP_DISABLE_FLASH` | _(disabled)_ | `1`, `true`, `yes` 또는 `on`으로 설정하면 스크린샷을 찍을 때마다 캡처한 영역을 잠시 강조하는 주황빛 빨간색 테두리를 표시하지 않습니다. 깜박임은 캡처 *후에* 항상 위에 표시되는 투명 창에 그려지므로 캡처한 이미지에는 나타나지 않습니다. |
| `WINDOWS_MCP_MERGE_WORD_NODES` | Chromium/Electron은 켜짐 | 같은 텍스트 줄에 인접한 `Word` 리프를 하나의 노드로 병합합니다. Chromium과 Electron 창에서는 기본적으로 켜집니다. 최상위 창 클래스 이름이 `Chrome_WidgetWin`으로 시작하거나 `Chrome_RenderWidgetHostHWND`와 같으면 해당합니다(Chrome, Edge, VS Code, Cursor, Slack, Discord 등). 이런 앱은 글리프마다 단어 하나를 보고할 수 있어(CJK 문자 하나하나가 각각 노드가 됨) `Snapshot` 출력의 대부분을 차지할 수 있습니다. 병합하면 텍스트 런마다 클릭 가능한 노드가 하나씩 유지됩니다. Firefox와 메모장을 포함한 다른 앱은 기본적으로 꺼져 있어 개별 단어를 클릭할 수 있습니다. `1`, `true`, `yes`, `on`이면 모든 창에서 병합하고, `0`, `false`, `no`, `off`이면 어떤 창에서도 병합하지 않습니다. 설정하지 않았거나 비어 있거나 인식할 수 없는 값은 이 기본값을 유지합니다. |

### UI 자동화 탐색에서 프로세스 제외

| 변수 | 기본값 | 설명 |
|---|---|---|
| `WINDOWS_MCP_EXCLUDE_PROCESSES` | _(none)_ | 창을 UI 자동화 창 메타데이터와 트리 탐색에서 제외할 프로세스 기본 이름을 쉼표로 구분한 목록입니다(예: `Code.exe,Cursor.exe`). 대소문자를 구분하지 않고 정확히 일치해야 하며, 와일드카드나 정규식은 지원하지 않습니다. 설정하지 않거나 비워 두면 현재 동작이 유지됩니다. |

일부 애플리케이션은 UI 자동화 탐색 중에 느려지거나 응답하지 않을 수 있는 접근성 트리를 노출합니다. `Snapshot`과 `WaitFor`는 활성 창과 트리 캡처용으로 선택된 다른 최상위 핸들을 탐색할 수 있으므로, 문제가 있는 접근성 공급자 하나 때문에 캡처가 멈출 수 있습니다.

다음과 같이 설정합니다.

```text
WINDOWS_MCP_EXCLUDE_PROCESSES=Code.exe,Cursor.exe
```

프로세스 이름은 쉼표로 구분한 실행 파일 기본 이름입니다. 앞뒤 공백을 제거한 후 대소문자를 구분하지 않고 비교하며, 빈 항목은 무시되고 중복 항목은 문제가 되지 않습니다.

창은 해당 창에 대한 UI 자동화 호출이 이루어지기 *전에* 제외되므로, Snapshot 수집 중에 그 창의 접근성 공급자에는 전혀 진입하지 않습니다. 제외된 창은 접근성 트리뿐 아니라 창 목록과 활성 창 메타데이터에서도 빠지며, 실패한 캡처로 보고되지 않습니다. 전경 창이 제외된 프로세스에 속하면 활성 창이 보고되지 않습니다. 창을 소유한 프로세스를 확인할 수 없으면 해당 창은 평소대로 쿼리되고 탐색됩니다.

이는 제외 메커니즘으로, 완화책일 뿐 [#383](https://github.com/CursorTouch/Windows-MCP/issues/383)의 모든 형태에 대한 완전한 해결책은 아닙니다. 지정한 프로세스만 건너뛰므로, 목록에 없는 문제 창은 여전히 캡처를 멈추게 할 수 있습니다.

### UI 자동화 시간 제한

| 변수 | 기본값 | 설명 |
|---|---|---|
| `WINDOWS_MCP_UIA_CONNECTION_TIMEOUT_MS` | `2000` | UI 자동화가 창의 접근성 공급자에 연결되기를 기다리는 시간(밀리초)으로, 이 시간이 지나면 해당 창은 실패합니다. 양의 정수이며, 그 밖의 값은 기본값을 사용합니다. |
| `WINDOWS_MCP_UIA_TRANSACTION_TIMEOUT_MS` | `5000` | 공급자에 대한 UI 자동화 호출 하나가 실패하기 전까지 걸릴 수 있는 시간(밀리초)입니다. 양의 정수이며, 그 밖의 값은 기본값을 사용합니다. |

창이 UI 자동화에 응답하지 않으면(UI 스레드가 사용 중이거나, 교착 상태이거나, 아직 시작 중인 경우) 이제 `Snapshot`, `WaitFor` 및 기타 UI 트리 도구는 시간 초과 한 번 후에 해당 창을 건너뜁니다. 그 창은 실패한 캡처로 보고되고 나머지 바탕 화면은 그대로 반환됩니다. 이전에는 창이 복구될 때까지 호출이 기다렸고, 이후의 모든 도구 호출이 그 뒤에 대기했습니다. 애플리케이션이 접근성 호출 하나에 정당하게 더 긴 시간이 필요한 경우에만 이 값을 높입니다. 애플리케이션 탐색을 아예 중지하려면 `WINDOWS_MCP_EXCLUDE_PROCESSES`를 사용합니다.

### 바탕 화면 제어 설정

물리적 키/단추를 놓는 이벤트를 놓치면, 입력 모니터는 구성된 유휴 대기 시간 후에 남아 있는
누름 상태를 검사합니다. 최소 100ms 간격으로 연속 5번 모두 놓인 상태로 샘플링되면 오래된 기록이
지워집니다. 새로운 물리적 입력이나 누름 상태로 보고된 키/단추가 있으면 확인이 초기화됩니다. 이는 최선
노력(best-effort) 방식입니다. Windows가 상태를 제공할 수 없을 때에도 `GetAsyncKeyState` 결과가 0이면
놓인 것으로 간주하며, 반복 샘플링은 일시적인 값을 걸러 내지만 지속적인 쿼리 실패는 구별할 수 없습니다.

| 변수 | 기본값 | 설명 |
|---|---|---|
| `WINDOWS_MCP_CONTROL` | `true` | 바탕 화면 제어 조정을 활성화합니다. 비활성화하려면 `false`로 설정합니다. `--control/--no-control`과 같으며, 다시 시작해야 적용됩니다. |
| `WINDOWS_MCP_CONTROL_POLICY` | `relaxed` | 게이트 정책: `relaxed`, `balanced` 또는 `strict`. `--control-policy`와 같으며, 다시 시작해야 적용됩니다. |
| `WINDOWS_MCP_CONTROL_IDLE_TIMEOUT` | `10.0` | 유한한 양수의 유휴 대기 시간(초)입니다. `--control-idle-timeout`과 같으며, 다시 시작해야 적용됩니다. |

### 보안

| 변수 | 기본값 | 설명 |
|---|---|---|
| `WINDOWS_MCP_AUTH_KEY` | _(none)_ | 모든 HTTP 요청에 필요한 Bearer 토큰입니다. `--auth-key` CLI 플래그의 대안입니다. |
| `WINDOWS_MCP_IP_ALLOWLIST` | _(none)_ | 허용할 클라이언트 IP 또는 CIDR 범위를 쉼표로 구분한 목록입니다(예: `203.0.113.0/24,198.51.100.5`). `--ip-allowlist` CLI 플래그의 대안입니다. |
| `WINDOWS_MCP_CORS_ORIGINS` | _(none)_ | 교차 출처 브라우저 요청을 허용할 원본을 쉼표로 구분한 목록입니다(예: `https://my-client.example.com`). 설정하지 않으면 CORS 헤더를 보내지 않습니다. `--cors-origins` CLI 플래그의 대안입니다. |
| `WINDOWS_MCP_TOOLS` | _(all enabled)_ | 활성화할 도구를 쉼표로 구분한 명시적 목록입니다(예: `Screenshot,Click,Snapshot`). `--tools` CLI 플래그의 대안입니다. |
| `WINDOWS_MCP_EXCLUDE_TOOLS` | _(none)_ | 비활성화할 도구를 쉼표로 구분한 목록입니다(예: `PowerShell,Registry`). `--exclude-tools` CLI 플래그의 대안입니다. |
| `WINDOWS_MCP_SSL_CERTFILE` | _(none)_ | HTTPS용 TLS 인증서 파일(.pem)의 경로입니다. `WINDOWS_MCP_SSL_KEYFILE`과 함께 제공해야 합니다. |
| `WINDOWS_MCP_SSL_KEYFILE` | _(none)_ | HTTPS용 TLS 개인 키 파일(.pem)의 경로입니다. `WINDOWS_MCP_SSL_CERTFILE`과 함께 제공해야 합니다. |
| `WINDOWS_MCP_OAUTH_CLIENT_ID` | _(none)_ | HTTP 전송용 OAuth 클라이언트 ID입니다. `WINDOWS_MCP_OAUTH_CLIENT_SECRET`과 함께 제공해야 합니다. |
| `WINDOWS_MCP_OAUTH_CLIENT_SECRET` | _(none)_ | HTTP 전송용 OAuth 클라이언트 암호입니다. `WINDOWS_MCP_OAUTH_CLIENT_ID`와 함께 제공해야 합니다. |
| `WINDOWS_MCP_STATELESS_HTTP` | `false` | `1`, `true`, `yes` 또는 `on`으로 설정하면 `Mcp-Session-Id` 연결 상태 없이 `streamable-http`를 실행합니다. 다시 시작한 후의 재연결과 수평 확장 배포에 유용합니다. |

### 원격 분석

| 변수 | 기본값 | 설명 |
|---|---|---|
| `ANONYMIZED_TELEMETRY` | `true` | 익명 사용 원격 분석을 비활성화하려면 `false`로 설정합니다. 이 설정과 관계없이 개인 데이터, 도구 인수, 출력은 절대 수집하지 않습니다. |
| `POSTHOG_API_KEY` | Project default | 익명 원격 분석에 사용하는 PostHog 프로젝트 쓰기 키를 재정의합니다. PostHog 클라이언트 초기화를 건너뛰려면 빈 문자열로 설정합니다. |
| `POSTHOG_HOST` | `https://us.i.posthog.com` | 자체 호스팅 PostHog 배포 등을 위해 익명 원격 분석의 PostHog 호스트를 재정의합니다. |

### 디버그

| 변수 | 기본값 | 설명 |
|---|---|---|
| `WINDOWS_MCP_DEBUG` | `false` | `1`, `true`, `yes` 또는 `on`으로 설정하면 디버그 모드가 활성화되어 자세한 출력을 위해 로그 수준이 DEBUG로 설정됩니다. `--debug` CLI 플래그로도 사용할 수 있습니다. |

### 언어

| 변수 | 기본값 | 설명 |
|---|---|---|
| `WINDOWS_MCP_LANGUAGE` | `en` | 도구 설명, 서버 지침, 화면 프롬프트의 언어입니다. `en`은 영어를 유지하고, `auto`는 Windows 표시 언어를 따르며, `zh-CN` 같은 태그를 지정할 수도 있습니다. 번역이 없으면 영어로 대체됩니다. `config.toml`의 `[server] language`보다 우선하고 `--language`가 이 값보다 우선하며, 빈 값은 설정되지 않은 것으로 간주합니다. 다시 시작해야 적용됩니다. |

### WatchDog

| 변수 | 기본값 | 설명 |
|---|---|---|
| `WINDOWS_MCP_WATCHDOG` | `false` | `on`, `1`, `true`, `yes` 또는 `enabled`(대소문자 구분 안 함)로 설정하면 UIA 포커스 감시(watchdog)를 실행합니다. 남아 있는 유일한 효과가 포커스 변경의 디버그 로깅인 반면 백그라운드 스레드를 하나 사용하므로 기본적으로 꺼져 있습니다. 활성화하면 자체 STA 스레드에서 0.25초마다 `IUIAutomation.GetFocusedElement()`를 폴링하고, 포커스가 있는 요소의 RuntimeId가 바뀔 때만 Tree 서비스에 알립니다. COMError가 연속 5번 발생하면 지수 백오프를 적용해 UIA 클라이언트를 다시 만듭니다. `PumpEvents`는 구조 또는 속성 처리기가 등록되어 있을 때만 실행되며, 프로덕션 포커스 경로는 처리기를 등록하지 않습니다. 어느 경우든 접근성 트리는 도구 호출마다 필요할 때 만들어지므로 도구 동작에는 영향이 없습니다. |

**`claude_desktop_config.json` 예제:**

로컬(보안 없음):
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

원격(인증 + IP 허용 목록 + TLS):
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

## 🔨MCP 도구

MCP 클라이언트는 다음 도구에 액세스해 Windows와 상호 작용할 수 있습니다.

- `Click`: 지정한 좌표에서 화면을 클릭합니다.
- `Type`: 요소에 텍스트를 입력합니다(선택적으로 기존 텍스트를 지움).
- `Scroll`: 창 또는 특정 영역에서 세로나 가로로 스크롤합니다.
- `Move`: 마우스 포인터를 좌표로 이동하거나 끌어 옵니다(drag=True 설정). 끌기를 결정적으로
  수행하려면 `drag=True`와 함께 `from_loc=[x, y]`를 설정해, 한 번의 도구 호출로 명시한 시작점에서
  누르고 `loc`에서 놓습니다. 선택적 `duration`은 범위가 제한된 중간 이동을 추가합니다. 시작 메뉴
  타일이나 작업 표시줄에 고정된 단추 같은 XAML 셸 화면 요소에서는 끌기가 지원되지 않습니다. 이 요소는
  합성된 마우스 입력을 무시하므로, 호출은 성공해도 끌기는 조용히 아무 효과가 없습니다. 대신 해당 요소의
  바로 가기 메뉴 명령(시작 메뉴 타일의 `Move to front`, `Move left`, `Move right`)을 사용합니다.
- `Shortcut`: 바로 가기 키를 누릅니다(`Ctrl+c`, `Alt+Tab` 등).
- `Wait`: 정해진 시간 동안 일시 중지합니다.
- `WaitFor`: 한 번의 도구 호출 안에서 UI 상태를 폴링해 텍스트, 활성 창, 요소 또는 포커스가 있는 요소가 나타날 때까지 기다립니다.
- `ControlStatus`: 바탕 화면 제어 소유자와 남은 사용자 유휴 대기 시간을 읽습니다. `release=true`는 AI 제어를 종료합니다. 사용자가 제어권을 되찾아 새 도구 호출이 차단된 상태에서도 사용할 수 있습니다. AI 제어에는 시간 제한이 없습니다. 게이트를 거치는 호출이 바탕 화면을 넘겨받으면, 에이전트가 해제하거나 사용자가 되찾거나 서버가 중지될 때까지 호출 사이에도 AI가 계속 제어합니다. `idle_timeout_seconds`는 별개의 설정입니다. 사용자가 바탕 화면을 되찾은 후에는 사용자가 그 시간 동안 유휴 상태였을 때에만 AI가 다시 가져올 수 있으며, `wait_seconds`는 남은 시간입니다. 제어 설정은 서버 시작 시 읽히며 런타임에 변경할 수 없습니다. [바탕 화면 제어](#desktop-control)에 설명된 대로 설정한 다음 서버를 다시 시작합니다. AI 제어 중에는 화면 가장자리 표시와 `AI` 태그가 붙은 커서 광채로 소유권을 나타내며, AI가 클릭할 때마다 클릭 지점에 잠시 퍼지는 고리가 표시됩니다. 물리적 마우스를 크게 움직이거나 `Ctrl+Alt+Shift+Backspace`를 누르면 `idle_timeout_seconds`(기본값 10) 동안 입력이 없을 때까지 제어권이 사용자에게 돌아갑니다. 스크린샷 캡처 중에는 표시기가 잠시 숨겨지고 물리적 입력이 해제됩니다. 이 동안의 물리적 입력은 AI 제어를 선점하지만, 해당 이벤트가 처리될 때까지 `ControlStatus`가 잠시 `ai`를 보고할 수 있습니다. 단계별 바탕 화면 입력은 다음 검사 지점에서 멈추지만, 이미 실행 중인 외부 명령(예: `PowerShell` 또는 `App` 실행)은 제어권을 되찾은 후에도 계속될 수 있습니다. 이 제어 게이트는 프로세스를 취소하거나 이미 완료된 부작용을 되돌리지 않습니다. 후크 오류가 감지되면 주입된 키와 마우스 단추가 비동기적으로 해제되므로, 물리적 입력이 아직 눌려 있는 AI 키나 단추와 잠시 겹칠 수 있습니다. Windows는 이 프로세스에 알리지 않고 하위 수준 후크를 조용히 제거할 수도 있습니다. 주기적인 후크 교체로 이렇게 감지되지 않는 구간을 줄이지만 없애지는 못합니다. 따라서 사용자 제어권 되찾기는 최선 노력 방식이며, 보안 경계나 독점 제어를 보장하지 않습니다.
  세션 없는 MCP 2026-07-28 클라이언트는 요청하지 않은 제어 상태 로그를 받을 수 없으므로, 현재 소유자가 필요하면 `ControlStatus`를 쿼리해야 합니다.
- `DisplayInventory`: 디스플레이 레이아웃, 작업 영역, 유효 DPI, 배율 메타데이터를 읽습니다.
- `Screenshot`: 커서 위치, 활성/열린 창, 이미지를 포함하는 빠른 스크린샷 우선 바탕 화면 캡처입니다. 속도를 위해 UI 트리 추출을 건너뛰며, 주로 시각적 맥락이 필요할 때 기본적으로 가장 먼저 호출해야 합니다. 0부터 시작하는 활성 Windows 디스플레이 인덱스를 사용하는 `display=[0]` 또는 `display=[0,1]`과, 전체 화면 대신 해당 사각형만 캡처하는 `region=[left, top, right, bottom]`(가상 데스크톱 픽셀 좌표)을 지원합니다. 중요한 영역을 이미 알고 있다면 토큰을 절약할 수 있습니다. 둘 다 지정하면 `region`이 `display`보다 우선하며, 잘못되었거나 범위를 벗어난 영역은 오류를 발생시킵니다. 캡처 후에는 시각적 확인을 위해 캡처한 영역 안쪽에 주황빛 빨간색 테두리가 잠시 그려집니다(비활성화하려면 `WINDOWS_MCP_DISABLE_FLASH=1` 설정).
- `Snapshot`: 대화형 요소 ID, 스크롤 가능 영역 또는 `use_dom=True` 브라우저 추출이 필요한 워크플로를 위한 전체 바탕 화면 상태 캡처입니다. 스크린샷을 포함하는 `use_vision=True`, 0부터 시작하는 활성 Windows 디스플레이 인덱스를 사용하는 `display=[0]` 또는 `display=[0,1]`, 전체 화면 대신 해당 사각형만 검사하는 `region=[left, top, right, bottom]`(가상 데스크톱 픽셀 좌표)을 지원합니다. 둘 다 지정하면 `region`이 `display`보다 우선하며, 잘못되었거나 범위를 벗어난 영역은 오류를 발생시킵니다.
- `App`: 시작 메뉴 이름으로, 또는 분리된 argv와 선택적 cwd로 실행 파일 경로만 엄격하게 지정해 애플리케이션을 시작합니다. 창의 크기 조정, 이동, 전환도 수행합니다.
- `PowerShell`: PowerShell 명령을 실행합니다.
- `FileSystem`: 파일과 디렉터리를 읽고, 쓰고, 복사하고, 이동하고, 삭제하고, 나열하고, 검색하고, 검사합니다.
- `Scrape`: 정보를 얻기 위해 웹 페이지 전체를 스크랩합니다.
  읽기는 최대 `max_output`자(기본 40,000자, 0이면 상한 해제)를 반환하며 이어서 읽을 줄 오프셋을 알려 줍니다. 큰 파일은 `offset`/`limit`로 나누어 읽으세요.
- `MultiSelect`: 선택적으로 Ctrl 키를 사용해 여러 항목(파일, 폴더, 확인란)을 선택합니다. label이 제공되면 label을 좌표로 일괄 변환합니다.
- `MultiEdit`: 지정한 좌표의 여러 입력 필드에 텍스트를 입력합니다. label이 제공되면 label을 좌표로 일괄 변환합니다.
- `Clipboard`: Windows 클립보드 내용을 읽거나 설정합니다.
- `Process`: 실행 중인 프로세스를 나열하거나 PID 또는 이름으로 종료합니다.
- `Notification`: `title`과 `message`, 그리고 다른 앱의 알림으로 표시하기 위한 선택적 `app_id`(Windows AppUserModelID)로 Windows 토스트 알림을 보냅니다. 아래를 참조하세요.
- `Registry`: Windows 레지스트리 값과 키를 읽고, 쓰고, 삭제하고, 나열합니다.

### 토스트 알림

`Notification`에는 `title`과 `message`만 있으면 됩니다.

```json
{
  "name": "Notification",
  "arguments": {
    "title": "Windows-MCP",
    "message": "Task complete"
  }
}
```

Windows는 시작 메뉴에 있는 앱의 AppID처럼 등록된 AppUserModelID로만 데스크톱 프로그램의 토스트를
표시합니다. `app_id`가 없거나 비어 있으면 토스트는 Windows PowerShell로 전송되며, 그 시작 메뉴 바로 가기는
Windows 10과 11에 기본으로 포함되어 있습니다: `{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe`.
토스트를 보내는 프로그램도 Windows PowerShell이며, 서버는 아무것도 등록하지 않습니다. Windows 설정에서
Windows PowerShell의 알림이 꺼져 있으면 다른 `app_id`를 전달합니다.

토스트를 다른 앱의 알림으로 표시하려면 `app_id`에 해당 앱의 AppUserModelID를 전달합니다. 대상 컴퓨터에서
ID를 찾으려면 PowerShell에서(또는 `PowerShell` 도구로) 다음을 실행합니다.

```powershell
Get-StartApps | Select-Object Name, AppID
```

앱의 표시 이름이 아니라 `AppID` 값을 사용합니다. 예를 들어 목록에
`Microsoft.Windows.Explorer`가 있으면 MCP 도구 호출은 다음과 같습니다.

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


## 🤝 소통하기
최신 소식을 받고 커뮤니티에 참여하세요.

- 📢 최신 뉴스와 업데이트는 [X](https://x.com/CursorTouch)에서 팔로우하세요.

- 💬 [Discord 커뮤니티](https://discord.com/invite/Aue9Yj2VzS)에 참여하세요.

## Star 기록

[![Star History Chart](https://star-history.dera.page/svg?repos=CursorTouch/Windows-MCP&type=Date)](https://star-history.dera.page/#CursorTouch/Windows-MCP&Date)

## 🛠️ 메인테이너

- [@Jeomon](https://github.com/Jeomon) — 제작자
- [@tanishqbaweja](https://github.com/tanishqbaweja) — 메인테이너
- [@CJstate](https://github.com/CJstate) — 메인테이너
- [@thirawat27](https://github.com/thirawat27) — 메인테이너

## 👥 기여자

Windows-MCP에 기여해 주신 모든 분께 감사드립니다! 🎉

<a href="https://github.com/CursorTouch/Windows-MCP/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=CursorTouch/Windows-MCP" />
</a>

코드, 문서, 버그 보고, 기능 제안 등 모든 기여에 감사드립니다. 기여하고 싶으신가요? [기여 지침](CONTRIBUTING.md)을 확인하세요!

## 🔒 보안

**중요**: Windows-MCP는 전체 시스템 액세스 권한으로 동작하며 되돌릴 수 없는 작업을 수행할 수 있습니다. 배포하기 전에 보안 지침을 꼼꼼히 검토하세요.

다음을 포함한 자세한 보안 정보는:
- 도구별 위험 평가
- 배포 권장 사항
- 취약성 보고 절차
- 규정 준수 및 감사 지침

[보안 정책](SECURITY.md)을 읽어 보세요.

## 📊 원격 분석

Windows-MCP는 MCP 서버 개선을 위해 사용 데이터를 수집합니다. 개인 정보, 도구 인수, 출력은 추적하지 않습니다.

원격 분석을 비활성화하려면 MCP 클라이언트 구성에서 `ANONYMIZED_TELEMETRY`를 `false`로 설정합니다.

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

구성 가능한 옵션의 전체 목록은 [환경 변수](#-environment-variables) 섹션을 참조하세요.

어떤 데이터를 수집하고 어떻게 처리하는지에 대한 자세한 내용은 보안 정책의 [원격 분석 및 데이터 개인 정보](SECURITY.md#telemetry-and-data-privacy) 섹션을 참조하세요.

## 📝 제한 사항

- MCP가 접근성(a11y) 트리에 의존하므로 단락에서 텍스트의 특정 부분을 선택할 수 없습니다. (⌛ 작업 중입니다.)
- `Type-Tool`은 프로그램 전체를 파일에 한 번에 입력하므로, IDE에서 프로그래밍하는 용도가 아니라 텍스트 입력용입니다. (⌛ 작업 중입니다.)
- 이 MCP 서버로는 비디오 게임을 플레이할 수 없습니다 🎮.

## 🪪 라이선스

이 프로젝트는 MIT 라이선스에 따라 사용이 허가됩니다. 자세한 내용은 [LICENSE](LICENSE.md) 파일을 참조하세요.

## 🙏 감사의 말

뛰어난 작업과 오픈 소스 정신을 보여 주신 이 라이브러리들의 메인테이너와 기여자 여러분께 깊이 감사드립니다.

## 🤝기여

기여를 환영합니다! 설정 방법과 개발 지침은 [CONTRIBUTING](CONTRIBUTING.md)을 참조하세요.

[CursorTouch](https://github.com/CursorTouch)가 ❤️을 담아 만들었습니다.

## 인용

```bibtex
@software{
  author       = {Jeomon George},
  title        = {Windows-MCP: Lightweight open-source project for integrating LLM agents with Windows},
  year         = {2024},
  publisher    = {GitHub},
  url={https://github.com/CursorTouch/Windows-MCP}
}
```
