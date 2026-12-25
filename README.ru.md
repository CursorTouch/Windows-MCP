<div align="center">
  <h1>🪟 Windows-MCP</h1>

  <p>
    <a href="README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.ja.md">日本語</a> | <a href="README.ko.md">한국어</a> | <a href="README.es.md">Español</a> | <a href="README.pt-BR.md">Português (Brasil)</a> | <a href="README.de.md">Deutsch</a> | <a href="README.fr.md">Français</a> | Русский | <a href="README.ar.md">العربية</a> | <a href="README.th.md">ไทย</a>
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

> Это перевод [README.md](README.md). Если они расходятся, актуальной версией считается английский README.

**Windows-MCP** — лёгкий проект с открытым исходным кодом, который интегрирует ИИ-агентов с операционной системой Windows. Работая как MCP-сервер, он связывает LLM с операционной системой Windows и позволяет агентам выполнять такие задачи, как **навигация по файлам, управление приложениями, взаимодействие с пользовательским интерфейсом, QA-тестирование** и многое другое.

mcp-name: io.github.CursorTouch/Windows-MCP

## Обновления
- Windows-MCP достиг `2M+ Users` в [Claude Desktop Extensions](https://claude.ai/directory). 
- Попробуйте [🪟Windows-Use](https://pypi.org/project/windows-use/) — агента, созданного на основе Windows-MCP.
- Windows-MCP теперь доступен на [PyPI](https://pypi.org/project/windows-mcp/) (поэтому поддерживается `uvx windows-mcp`)
- Windows-MCP добавлен в [MCP Registry](https://github.com/modelcontextprotocol/registry)

### Поддерживаемые операционные системы

- Windows 10
- Windows 11

Текущий пакет требует Python 3.14+, который [поддерживает Windows 10 и более новые версии](https://docs.python.org/3.14/using/windows.html#supported-versions). Более ранние версии Windows текущей установкой не поддерживаются.

## 🎥 Демонстрации

<https://github.com/user-attachments/assets/d0e7ed1d-6189-4de6-838a-5ef8e1cad54e>

<https://github.com/user-attachments/assets/d2b372dc-8d00-4d71-9677-4c64f5987485>

## ✨ Основные возможности

- **Тесная интеграция с Windows**  
  Нативно взаимодействует с элементами пользовательского интерфейса Windows, открывает приложения, управляет окнами, имитирует ввод пользователя и многое другое.

- **Любая LLM (зрение не обязательно)**
   В отличие от многих средств автоматизации, Windows-MCP не опирается на традиционные методы компьютерного зрения или специально дообученные модели; он работает с любыми LLM, что упрощает работу и сокращает время настройки.

- **Богатый набор инструментов для автоматизации пользовательского интерфейса**  
  Включает инструменты для базовых операций с клавиатурой и мышью и для захвата состояния окон и интерфейса.

- **Лёгкий и с открытым исходным кодом**  
  Минимум зависимостей и простая настройка; полный исходный код доступен по лицензии MIT.

- **Настраиваемость и расширяемость**  
  Инструменты легко адаптировать или расширить под ваши задачи автоматизации или интеграции ИИ.

- **Взаимодействие в реальном времени**  
  Типичная задержка между действиями (например, от одного щелчка мышью до следующего) составляет от **0,2 до 0,5 с** и может немного меняться в зависимости от числа запущенных приложений, нагрузки на систему, а также скорости вывода LLM.

- **Режим DOM для автоматизации браузера**  
  Специальный режим `use_dom=True` для State-Tool, который работает только с содержимым веб-страницы и отфильтровывает элементы интерфейса браузера, делая веб-автоматизацию чище и эффективнее. Поддерживаются Chrome, Edge и Firefox (для Firefox используется резервный вариант IAccessible2, поскольку он не предоставляет `RootWebArea` через UIA).

## 🛠️Установка

**Примечание.** При первой установке этого MCP-сервера может пройти минута-две из-за установки зависимостей из `pyproject.toml`. При первом запуске сервер может завершиться по тайм-ауту — не обращайте на это внимания и перезапустите его.

### Предварительные требования

- Python 3.14+
- UV (диспетчер пакетов) от Astral; установите его с помощью `pip install uv` или `curl -LsSf https://astral.sh/uv/install.sh | sh`
- Инструмент `App` распознаёт локализованные отображаемые имена в меню «Пуск», а также внутренние имена приложений; английский язык интерфейса Windows не требуется.

### Запуск при входе в систему

Запустите сервер напрямую, когда он нужен:

```shell
uvx windows-mcp serve
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

Установите его как фоновую задачу, которая запускается сейчас и при каждом входе в систему:

```shell
windows-mcp install

# Or choose the HTTP transport and bind address explicitly
windows-mcp install --transport sse --host 127.0.0.1 --port 8000
```

Эта команда создаёт задачу планировщика заданий для текущего пользователя с именем `windows-mcp-server` и скрипт-обёртку
`~/.windows-mcp/start-server.cmd`. Чтобы удалить её, используйте `windows-mcp uninstall`. Журналы записываются
в `~/.windows-mcp/server.log` и `~/.windows-mcp/server.error.log`.

<details>
  <summary>Установка в Claude Desktop</summary>

  1. Установите [Claude Desktop](https://claude.ai/download).

```shell
npm install -g @anthropic-ai/mcpb
```

  2. Настройте MCP-сервер.

  **Вариант A. Установка из PyPI (рекомендуется)**
  
  Используйте `uvx`, чтобы запускать последнюю версию прямо из PyPI.

  Добавьте следующее в `claude_desktop_config.json`:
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

  **Вариант B. Установка из исходного кода**

  1. Клонируйте репозиторий:
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. Добавьте следующее в `claude_desktop_config.json`:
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
  3. Полностью перезапустите Claude Desktop и убедитесь, что сервер появился в списке инструментов MCP.

  **Claude Desktop MSIX (Microsoft Store)**

  Версия Claude Desktop в пакете MSIX (из Microsoft Store) виртуализирует `%APPDATA%`. Из-за этого возникают две основные проблемы:
  1. Файл конфигурации находится по пути `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json` (а не в `%APPDATA%\Claude\`).
  2. Автоматическая установка из «Claude Directory» завершится ошибкой, поскольку переменная `${__dirname}` разрешается в неверный (невиртуализированный) путь.

  **Чтобы настроить Windows-MCP в версии Claude из Microsoft Store:**
  
  Файл конфигурации нужно отредактировать вручную. Учтите, что приложения Electron в песочнице MSIX не наследуют системную переменную `PATH`, поэтому необходимо указывать **полный абсолютный путь** к `uvx.exe` (или `uv.exe`).

  **Вариант A. Предварительно установленный исполняемый файл**

  1. В терминале выполните `uv tool install windows-mcp`.
  2. Укажите созданный исполняемый файл в конфигурации:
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

  **Вариант B. Через uvx**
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

  **Вариант C. Установка из исходного кода**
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

  Замените `<user>` своим именем пользователя Windows. Чтобы найти правильные пути, выполните `where uvx`, `where windows-mcp` или `where uv`. После сохранения конфигурации полностью закройте Claude Desktop (область уведомлений → Quit) и откройте его снова.

  Дополнительные сведения об устранении неполадок интеграции с Claude Desktop см. в [документации MCP](https://modelcontextprotocol.io/quickstart/server#claude-for-desktop-integration-issues).
</details>

<details>
  <summary>Установка в Perplexity Desktop</summary>

  1. Установите [Perplexity Desktop](https://apps.microsoft.com/detail/xp8jnqfbqh6pvf).
  2. Откройте Perplexity Desktop и перейдите в `Settings -> Connectors -> Add Connector -> Advanced`.
  3. Введите имя `Windows-MCP`, затем вставьте одну из следующих конфигураций.


  **Вариант A. Установка из PyPI (рекомендуется)**

  ```json
  {
    "command": "uvx",
    "args": [
      "windows-mcp",
      "serve"
    ]
  }
  ```

  **Вариант B. Установка из исходного кода**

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

  4. Нажмите `Save`, затем при необходимости перезапустите Perplexity Desktop.

Дополнительные сведения об устранении неполадок интеграции с Perplexity Desktop см. в [Perplexity MCP Support](https://www.perplexity.ai/help-center/en/articles/11502712-local-and-remote-mcps-for-perplexity). В документации есть полезные советы по просмотру журналов и решению распространённых проблем.
</details>

<details>
  <summary> Установка в Gemini CLI</summary>

  1. Установите Gemini CLI.

```shell
npm install -g @google/gemini-cli
```

  2. Откройте `%USERPROFILE%/.gemini/settings.json`.
  3. Добавьте конфигурацию `windows-mcp` и сохраните файл.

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
*Примечание. Чтобы запускать из исходного кода, замените команду на `uv`, а аргументы — на `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

  4. Перезапустите Gemini CLI.
</details>

<details>
  <summary>Установка в Qwen Code</summary>
  1. Установите Qwen Code.

```shell
npm install -g @qwen-code/qwen-code@latest
```
  2. Откройте `%USERPROFILE%/.qwen/settings.json`.
  3. Добавьте конфигурацию `windows-mcp` и сохраните файл.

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
*Примечание. Чтобы запускать из исходного кода, замените команду на `uv`, а аргументы — на `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

  4. Перезапустите Qwen Code.
</details>

<details>
  <summary>Установка в Codex (CLI и приложение для ПК)</summary>
  1. Установите Codex CLI или пропустите этот шаг, если используете приложение Codex для ПК.

```shell
npm install -g @openai/codex
```
  2. Откройте `%USERPROFILE%/.codex/config.toml`.
  3. Добавьте конфигурацию `windows-mcp` и сохраните файл.

```toml
[mcp_servers.windows-mcp]
command="uvx"
args=[
  "windows-mcp",
  "serve"
]
startup_timeout_sec=60
```
*Примечание. Чтобы запускать из исходного кода, замените команду на `uv`, а аргументы — на `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

*Примечание. Codex CLI, приложение для ПК и расширение для IDE используют общую конфигурацию, поэтому достаточно настроить её один раз. По умолчанию Codex ждёт запуска сервера всего 10 секунд, а при первом запуске через `uvx` загружаются зависимости, поэтому оставьте `startup_timeout_sec`.*

  4. Перезапустите Codex CLI или приложение для ПК.
</details>

<details>
  <summary>Установка в Autohand Code</summary>

  Добавьте опубликованный stdio-сервер из терминала Windows:

  ```shell
  autohand mcp add windows-mcp uvx windows-mcp serve
  ```

  Добавьте `--scope project` после `add`, чтобы хранить конфигурацию сервера в текущем проекте. Актуальные сведения об установке и CLI см. в [Autohand Code](https://github.com/autohandai/code-cli/).
</details>

<details>
  <summary>Установка в Claude Code</summary>

  1. Установите [Claude Code](https://code.claude.com/docs/en/setup):

```shell
npm install -g @anthropic-ai/claude-code
```

  2. Настройте сервер:

  **Вариант A. Установка из PyPI (рекомендуется)**

  Используйте `uvx`, чтобы запускать последнюю версию прямо из PyPI.

  ```shell
  claude mcp add --transport stdio windows-mcp -- uvx windows-mcp serve
  ```

  **Вариант B. Установка из исходного кода**

  1. Клонируйте репозиторий:
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. Выполните в терминале следующую команду:
  ```shell
  claude mcp add --transport stdio windows-mcp -- uv --directory "<path>" run windows-mcp serve
  ```

  *Примечание. Чтобы сервер был доступен во всех проектах, добавьте к команде `--scope user`.*

  3. Снова запустите Claude Code в терминале. Готово 🥳

  **Примечание.** Если в Windows возникают ошибки «Connection closed», укажите полный путь к `uvx.exe`:

  ```shell
  claude mcp add --transport stdio windows-mcp -- C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve
  ```

  Чтобы убедиться, что сервер зарегистрирован, выполните `claude mcp list`. В Claude Code проверить состояние сервера можно командой `/mcp`.

  **Тайм-аут запуска.** Claude Code ждёт запуска MCP-сервера 30 секунд (`MCP_TIMEOUT`). При первом запуске через `uvx` скачиваются и устанавливаются зависимости, а на загруженном компьютере или при проверке антивирусом даже повторный запуск может занимать 15–30 секунд, поэтому в `/mcp` сервер может отображаться как неудачно запущенный. Либо установите его заранее с помощью `uv tool install windows-mcp` и зарегистрируйте `windows-mcp.exe serve`, либо увеличьте тайм-аут перед запуском Claude Code:

  ```powershell
  $env:MCP_TIMEOUT = "120000"; claude
  ```

  **Переменные среды.** Передавайте параметры с помощью `--env`, например чтобы отключить телеметрию:

  ```shell
  claude mcp add --transport stdio --env ANONYMIZED_TELEMETRY=false windows-mcp -- uvx windows-mcp serve
  ```

  **Большие результаты.** Claude Code выдаёт предупреждение, когда результат инструмента превышает 10 000 токенов, и обрезает его до 25 000 (`MAX_MCP_OUTPUT_TOKENS`); текст длиннее 50 000 символов вместо этого сохраняется в файл, кроме `Snapshot`, для которого допускается до 100 000 символов в ответе. Если нужно только увидеть экран, предпочитайте `Screenshot` вместо `Snapshot`, передавайте `region` или `display`, чтобы захватывать меньше, и уменьшите `WINDOWS_MCP_MAX_TREE_ELEMENTS`, если деревья элементов интерфейса слишком велики.

  **WSL (подсистема Windows для Linux)**

  Если вы запускаете Claude Code из WSL, MCP-сервер всё равно должен выполняться на стороне Windows (для автоматизации интерфейса ему нужны API Windows). Используйте `powershell.exe` в качестве команды-моста между WSL и Windows:

  1. Установите `uv` в **Windows** (из терминала PowerShell):
  ```powershell
  irm https://astral.sh/uv/install.ps1 | iex
  ```

  2. В **терминале WSL** зарегистрируйте сервер:
  ```shell
  claude mcp add windows-mcp --transport stdio -s user -- powershell.exe -Command "C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve"
  ```

  Замените `<user>` своим именем пользователя Windows. Флаг `-s user` делает сервер доступным во всех проектах.

  3. Перезапустите Claude Code и проверьте с помощью `/mcp`.
</details>

## Agent Skills / Plugin Marketplace

В этом репозитории есть независимый от агента skills-плагин `windows-mcp` в каталоге `plugins/windows-mcp`; он указан в общем marketplace-файле `.agents/plugins/marketplace.json`. Claude Code и Codex приведены как примеры; любой агент, понимающий такой layout marketplace, может установить тот же плагин.

### Claude Code

В Claude Code добавьте этот репозиторий как marketplace плагинов, затем установите плагин `windows-mcp` через `/plugin`:

```shell
/plugin marketplace add CursorTouch/Windows-MCP
```

### Codex

```shell
codex plugin marketplace add CursorTouch/Windows-MCP
codex plugin add windows-mcp@windows-mcp
```

Если этот репозиторий — ваш рабочий каталог, Codex также автоматически обнаруживает `.agents/plugins/marketplace.json`.

---

## 🖥️ Запуск Windows-MCP

Windows-MCP работает непосредственно на вашем компьютере с Windows и предоставляет свои инструменты подключённому MCP-клиенту.

```shell
# Runs with stdio transport (default)
uvx windows-mcp serve

# Or with SSE/Streamable HTTP for network access
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

Для настройки поведения можно задать необязательные переменные среды — см. раздел [Переменные среды](#-environment-variables) ниже.

### Безопасность удалённого доступа

Для доступа по сети включите проверку подлинности и TLS:

```shell
windows-mcp serve --transport sse --host 0.0.0.0 \
  --auth-key "your_secret_token" \
  --ip-allowlist "203.0.113.0/24" \
  --ssl-certfile cert.pem --ssl-keyfile key.pem
```

Все параметры описаны в разделе [🔐 Безопасность и управление доступом](#-security--access-control).

### Варианты транспорта

| Транспорт | Команда | Сценарий использования |
|---|---|---|
| `stdio` (по умолчанию) | `serve --transport stdio` | Прямое подключение из MCP-клиентов, таких как Claude Desktop, Cursor и др. |
| `sse` | `serve --transport sse --host HOST --port PORT` | Доступ по сети через Server-Sent Events |
| `streamable-http` | `serve --transport streamable-http --host HOST --port PORT` | Доступ по сети через потоковую передачу HTTP (рекомендуется для рабочей среды) |

---

<a name="-security--access-control"></a>

## 🔐 Безопасность и управление доступом

### Проверка подлинности
```shell
windows-mcp serve --transport sse --host 0.0.0.0 --auth-key "your_token"
```
Во всех запросах требуется заголовок `Authorization: Bearer your_token`.

### Список разрешённых IP-адресов
```shell
windows-mcp serve --auth-key "token" --ip-allowlist "203.0.113.0/24,198.51.100.5"
```
Разрешает подключения только из указанных диапазонов CIDR. По умолчанию блокирует частные IP-адреса и адреса обратной петли.

### Источники CORS

По умолчанию **заголовки CORS не отправляются**. Браузеры блокируют междоменные запросы согласно собственной политике одного источника (Same-Origin Policy), поэтому произвольные веб-сайты не могут обратиться к уровню управления MCP, даже если сервер работает на `localhost`. Кроме того, автоматически применяется проверка заголовка Host (защита от DNS rebinding) в зависимости от адреса привязки.

Если браузерному MCP-клиенту нужен доступ к серверу, включите его явно, задав список разрешённых источников:

```shell
windows-mcp serve --cors-origins "https://my-client.example.com,https://other.example.com"
```

Заголовки `Access-Control-Allow-Origin` получают только перечисленные источники; все прочие междоменные запросы браузер отклоняет. Эквивалентная переменная среды — `WINDOWS_MCP_CORS_ORIGINS`.

### Выбор инструментов
По умолчанию включены все инструменты. Используйте `--tools`, чтобы разрешить только указанные инструменты, или `--exclude-tools`, чтобы заблокировать отдельные.

```shell
windows-mcp serve --tools "Screenshot,Click,Snapshot"   # Enable only these tools
windows-mcp serve --exclude-tools "PowerShell,Registry" # Disable specific tools
```

Имена инструментов не зависят от регистра. Если имя не соответствует ни одному инструменту, сервер останавливается с ошибкой, в которой перечислены имена инструментов.

### TLS/HTTPS
```shell
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes

windows-mcp serve --ssl-certfile cert.pem --ssl-keyfile key.pem
```

### OAuth 2.0 + PKCE

Для MCP-клиентов, которые используют OAuth (например, Claude Desktop) вместо статического ключа API:

```shell
windows-mcp serve --transport streamable-http --host 0.0.0.0 \
  --ssl-certfile ~/.windows-mcp/cert.pem \
  --ssl-keyfile  ~/.windows-mcp/key.pem \
  --oauth-client-id my-client \
  --oauth-client-secret my-secret
```

**Конфигурация Claude Desktop:**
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

OAuth-сервер предоставляет:
- `GET /.well-known/oauth-authorization-server` — метаданные сервера (RFC 8414)
- `GET /oauth/authorize` — Authorization Code + PKCE (требуется `S256`)
- `POST /oauth/token` — обмен токенов (требуется секрет клиента)
- `POST /oauth/register` — отключено; клиенты должны быть зарегистрированы заранее

Динамическая регистрация клиентов отключена. URI перенаправления должны указывать только на `http(s)` с адресом обратной петли.
Ключ проверки подлинности и OAuth могут использоваться одновременно — оба принимаются как действительные Bearer-токены.

### Файл конфигурации (`~/.windows-mcp/config.toml`)

Чтобы не передавать флаги каждый раз, храните конфигурацию в `~/.windows-mcp/config.toml`. Флаги CLI всегда переопределяют значения из файла конфигурации.

**Порядок поиска:**
1. `--config /path/to/config.toml`
2. `~/.windows-mcp/config.toml`

**stdio** — только локально, защита не требуется:
```toml
[server]
transport = "stdio"
```

**SSE** — доступ по сети с проверкой подлинности и ограничением по IP:
```toml
[server]
transport = "sse"
host      = "0.0.0.0"
port      = 8000
auth_key  = "your-secret-key"

[security]
ip_allowlist = ["192.168.1.0/24"]
```

**Streamable HTTP** — с проверкой подлинности, TLS и исключением инструментов:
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

Поместите файлы сертификата и ключа в тот же каталог:

```
~/.windows-mcp/
├── config.toml
├── cert.pem
└── key.pem
```

Создайте самозаверяющий сертификат прямо в этом каталоге:

```shell
mkdir -p ~/.windows-mcp
openssl req -x509 -newkey rsa:4096 \
  -keyout ~/.windows-mcp/key.pem \
  -out ~/.windows-mcp/cert.pem \
  -days 365 -nodes
```

### Язык описаний инструментов

Инструкции сервера, описания инструментов и два экранных сообщения (уведомление «ИИ управляет этим
компьютером» и диалог подтверждения передачи управления) по умолчанию на английском. Задайте для `language`
значение `auto`, чтобы следовать языку интерфейса Windows, если в составе Windows-MCP есть перевод на этот язык,
или тег, например `zh-CN`; всё, что не переведено, остаётся на английском. Заголовки окон, кнопки и другой текст
на экране всегда берутся из Windows на её собственном языке.

```toml
[server]
language = "auto"   # default is "en"; "auto" follows the Windows display language, or use a tag such as "zh-CN"
```

Этот параметр также доступен как переменная среды `WINDOWS_MCP_LANGUAGE`, флаг `--language`
и параметр «Tool Description Language» расширения Claude Desktop. Флаг имеет приоритет
над переменной, а переменная — над `config.toml`; пустая переменная считается незаданной.
Английский остаётся языком по умолчанию, пока переводы не проверят носители языка (пока проверен только китайский).

Переводы находятся в `src/windows_mcp/language/`: по одному JSON-файлу на язык, имя которого
совпадает с языковой частью тега (`en.json`, `zh.json`). В каждом файле перечислены `variants`;
вариант указывает теги Windows, которые он обслуживает, и содержит `instructions` и `tools`
(`description` инструмента и `params` для описаний параметров). `"*"` обслуживает все теги
языка, не указанные ни в одном варианте, поэтому `en.json` охватывает en-US, en-GB и остальные:

```json
{
  "language": "zh",
  "variants": [
    {"tags": ["zh-CN", "zh-SG"], "instructions": "…", "tools": {"Click": {"description": "…"}}},
    {"tags": ["zh-TW", "zh-HK", "zh-MO"], "instructions": "…", "tools": {"Click": {"description": "…"}}}
  ]
}
```

Вариант может переводить только часть текста: остальное берётся из варианта `"*"`
этого файла, а затем из `en.json`. Файл без `"*"` (китайский, варианты которого относятся
к разным системам письма) направляет теги, которых в нём нет, сразу к английскому. `en.json` —
это английский текст, который регистрирует код, и если они различаются, тест не проходит; поэтому
обновляйте его при любом изменении описания инструмента или инструкций сервера. Переводы не
сверяются с последующими изменениями английского текста, поэтому обновляйте их в том же изменении
или укажите в запросе на вытягивание, какие из них всё ещё описывают старый текст.

Переводы поставляются для китайского (упрощённое письмо: zh-CN, zh-SG; традиционное: zh-TW, zh-HK,
zh-MO), японского, корейского, испанского, португальского (бразильский вариант, используется и для pt-PT),
немецкого, французского и русского языков. Они составлены без проверки носителями языка, поэтому
исправления приветствуются, особенно для экранных названий Windows, таких как команда меню «Пуск»
«Move to front», которую не удалось подтвердить ни для одного перевода.

<a name="desktop-control"></a>

### Управление рабочим столом

Управление рабочим столом включено по умолчанию с политикой **relaxed**: прямые действия
на рабочем столе проходят через шлюз, а фоновые инструменты могут работать, пока вы пользуетесь компьютером.
Настройте его в `~/.windows-mcp/config.toml` (или полностью отключите с помощью `enabled = false`):

```toml
[control]
enabled = true
policy = "relaxed"
idle_timeout_seconds = 10.0
consent_countdown_seconds = 10
```

Либо переопределите его для одного запуска MCP-сервера:

```shell
windows-mcp serve --no-control
windows-mcp serve --control --control-idle-timeout 3
windows-mcp serve --control-policy strict
```

В аргументах запуска MCP-клиента указывайте эти параметры после `serve`.
Приоритет: CLI > переменная среды > TOML > значение по умолчанию. `--control` может
явно переопределить `enabled = false`. Тайм-аут принимает конечное положительное число секунд
(в том числе дробное); ноль не отключает управление. Значение по умолчанию — 10 секунд.

После изменения этих параметров перезапустите процесс сервера Windows-MCP. Горячей
перезагрузки и инструмента настройки для ИИ нет. `ControlStatus` сообщает действующие значения `enabled`
`policy` и `idle_timeout_seconds`, а когда управление выключено — состояние `disabled`.

Отключение управления выключает шлюз владения, защиту физического ввода, отслеживание
перехвата управления и индикатор управления. Инструменты остаются доступными и выполняются последовательно,
а очистка внедрённых нажатий клавиш и кнопок сохраняется. При этом действия ИИ на рабочем столе могут мешать
вашему собственному вводу; скрипты PowerShell также могут управлять интерфейсом. Отдельный параметр вспышки
при снимке экрана не меняется. Когда управление включено, таймер простоя перезапускается при физическом
вводе, поэтому его сокращение не позволяет выполнять вызовы через шлюз, пока вы продолжаете пользоваться компьютером.

Прежде чем ИИ начнёт новый период управления, края экрана становятся янтарными, а диалоговое окно
ведёт обратный отсчёт от `consent_countdown_seconds`. **Allow now** сразу запускает управление,
и ввод в первую секунду после этого (когда вы убираете руку с мыши) не возвращает вам
рабочий стол; сочетание клавиш перехвата по-прежнему работает. **Deny** (или закрытие диалогового окна) отклоняет вызов с `CONTROL_DENIED`, а
если на отсчёт не ответить, управление начинается, поэтому автоматические запуски без присмотра продолжают работать. Если во время
отсчёта вы используете мышь или клавиатуру, не ответив, управление остаётся за вами, а
вызов возвращает `USER_CONTROL`. Согласие действует, пока вы не заберёте рабочий стол обратно; последующие
вызовы ИИ больше не запрашивают его, даже после того, как агент освободит управление. Запрос также появляется, пока вы
пользуетесь компьютером, вместо молчаливого `USER_CONTROL`. После того как вы отклоните запрос, проигнорируете его
во время работы или заберёте рабочий стол у ИИ, вызовы возвращают `USER_CONTROL` без
запроса, пока вы не будете бездействовать в течение `idle_timeout_seconds`. Задайте
`consent_countdown_seconds = 0` (0–60), чтобы управление начиналось без запроса.

Во время управления ИИ небольшие движения мыши по-прежнему блокируются, не приостанавливая текущий
инструмент. Перехват управления мышью суммирует длину каждого относительного движения raw input,
включая движения туда и обратно, пока сумма по умолчанию не достигнет 500 единиц устройства.
Пауза в 0,5 секунды без движения начинает новый отрезок; переключение устройств или
начало нового периода управления также обнуляет сумму. Чтобы изменить порог (40–2000), задайте `control.mouse_takeover_units`
в TOML, а затем перезапустите сервер. Это единицы устройства,
а не пиксели экрана. На устройствах, которые не предоставляют идентифицируемый относительный raw
input, включая некоторые сенсорные панели и устройства удалённого ввода, для перехвата нужно использовать
`Ctrl+Alt+Shift+Backspace`. Устаревший параметр `mouse_takeover_pixels`
по-прежнему принимается для совместимости, но больше не влияет на перехват.

### Политики шлюза рабочего стола

| Политика | Операции, требующие владения рабочим столом |
|---|---|
| `relaxed` (A, по умолчанию) | Прямой ввод: Click, Type, Scroll, Move, Shortcut, MultiSelect, MultiEdit; App `switch` и `resize`. |
| `balanced` (B) | Всё из A, а также PowerShell, Notification, App `launch`/`launch_executable`, Process `kill` и Clipboard `set`. |
| `strict` (C) | Все инструменты, кроме ControlStatus, как в прежнем поведении шлюза. |

В режимах A и B инструменты FileSystem, Registry, Snapshot, Screenshot, Scrape, Wait, WaitFor, DisplayInventory,
Process `list` и Clipboard `get` обходят проверку владения. Эта классификация
касается помех на рабочем столе, а не разрешений или безопасности данных. PowerShell всё равно может
управлять интерфейсом, а операции с файлами и реестром могут иметь другие побочные эффекты.

Вызовы без шлюза не получают аренду рабочего стола, не включают его индикатор
и не ждут блокировки инструментов. Существующие ограничения ресурсов по-прежнему действуют: операции UI Automation
используют общий выделенный рабочий поток, поэтому долгий WaitFor может задержать другую работу UIA.
Отдельная вспышка при снимке экрана не меняется. `--no-control` сохраняет прежнее
последовательное выполнение всех инструментов и переопределяет проверки владения, заданные политикой.

В режиме relaxed агентам следует предпочитать фоновую работу и согласовывать с пользователем известные
помехи на рабочем столе. Прежде чем заведомо прервать процесс пользователя или перехватить фокус, получите
разрешение, повторно используя уже выданное. Это рекомендации по использованию инструментов,
а не одобрение, обеспечиваемое сервером, или отслеживание владения процессами. Clipboard по-прежнему
использует настоящий буфер обмена Windows; виртуальный буфер обмена не вводится.

Для участников проекта: категории инструментов и немногие исключения для отдельных режимов находятся в
`src/windows_mcp/tools/control_policy.py`. Обновляйте эту таблицу при добавлении инструментов или режимов;
тесты покрытия регистрации обнаруживают пропуски. Для неизвестных расширений из соображений осторожности
используется шлюз. Не включайте решения политики в реализации отдельных инструментов.

### Ошибки позиционирования курсора

Если Windows отклоняет `SetCursorPos`, инструменты ввода возвращают ошибку вместо того, чтобы сообщать
об успехе или продолжать щелчок либо ввод текста в неверном месте. Проверьте, что
сервер имеет доступ к активному рабочему столу ввода и не запущено ли целевое приложение
с более высокими привилегиями. Ошибка содержит код ошибки Windows, если он
доступен; для некоторых сбоев расширенный код ошибки не предоставляется. Эти проверки — диагностические
подсказки, а не установление причины. Windows-MCP не повышает свои привилегии самостоятельно.

### Вспомогательная команда `auth`

Создайте ключ проверки подлинности и сохраните рабочую конфигурацию в `~/.windows-mcp/config.toml`:

```shell
windows-mcp auth
```

Создайте ключ проверки подлинности и самозаверяющий сертификат TLS:

```shell
windows-mcp auth --transport streamable-http --host 0.0.0.0 --port 8000 --with-tls
```

Эта команда записывает ключ проверки подлинности в файл конфигурации, может создать `cert.pem` и `key.pem` и выводит пример конфигурации MCP-клиента для выбранного транспорта.

### Защита от SSRF
Инструмент `Scrape` блокирует: частные IP-адреса, адреса обратной петли, локальные адреса канала (link-local), учётные данные в URL, схемы, отличные от HTTP.

---

<a name="-environment-variables"></a>

## ⚙️ Переменные среды

Все переменные необязательны, если не указано иное. Задавайте их через ключ `env` в `claude_desktop_config.json` (или в аналогичной конфигурации вашего MCP-клиента).

### Screenshot и Snapshot

| Переменная | По умолчанию | Описание |
|---|---|---|
| `WINDOWS_MCP_SCREENSHOT_SCALE` | `1.0` | Коэффициент масштабирования, применяемый к снимкам экрана перед кодированием. Принимает число с плавающей запятой в диапазоне `0.1`–`1.0`. Кроме того, по умолчанию изображения ограничены размером 1920x1080 (см. `WINDOWS_MCP_MAX_IMAGE_SIZE`), и применяется меньший из двух коэффициентов: полноэкранный снимок дисплея 3840x2160 возвращается в размере 1920x1080 при любом значении от `0.5` до `1.0` (2560x1440 — при любом значении от `0.75` до `1.0`), поэтому уменьшают его только более низкие значения, например `0.25` даёт 960x540 на 4K. `region` размером 1160x140 при `0.75` возвращается в размере 870x105. Уменьшите значение, если снимки экрана всё ещё превышают ограничение Claude Desktop в 1 МБ на результат инструмента. Когда ограничение снижает заданное вами значение, в журнал один раз записывается предупреждение. |
| `WINDOWS_MCP_MAX_IMAGE_SIZE` | `1920x1080` | Наибольший размер изображения, возвращаемого Screenshot и Snapshot, в формате `WIDTHxHEIGHT` (например, `3840x2160`). Более крупный снимок уменьшается до этого размера, и применяется меньший из этого коэффициента и `WINDOWS_MCP_SCREENSHOT_SCALE`. Задайте `none` (или `off`, `0`), чтобы снять ограничение, — тогда дисплей 4K можно захватить в масштабе 1:1 с `WINDOWS_MCP_SCREENSHOT_SCALE=1.0`. Полноразмерный PNG в 4K может превысить ограничение Claude Desktop в 1 МБ на результат инструмента. Недопустимое значение записывается в журнал, и используется значение по умолчанию. |
| `WINDOWS_MCP_SCREENSHOT_BACKEND` | `auto` | Серверная часть (backend) для захвата снимков экрана. Допустимые значения: `auto` (пробует по порядку dxcam → mss → pillow), `dxcam`, `mss`, `pillow`. Используйте `mss` или `pillow`, если `dxcam` недоступен или вызывает проблемы с вашим графическим процессором. |
| `WINDOWS_MCP_DXCAM_IDLE_SECONDS` | `30` | Сколько секунд серверная часть `dxcam` хранит камеру захвата дисплея и её последний кадр (6–25 МБ на дисплей) после последнего снимка экрана на нём. Снимки, сделанные подряд в пределах этого окна, повторно используют камеру; по его истечении оба ресурса освобождаются, и следующий захват требует однократной настройки (~0,1 с). Если переменная не задана или пуста, без предупреждений используется значение по умолчанию. Нечисловое значение, `nan`/`inf` или значение `<= 0` приводят к записи предупреждения в журнал и использованию значения по умолчанию. Значение выше максимума системного таймера (около 49,7 дня) ограничивается им с предупреждением. Считывается один раз при запуске. |
| `WINDOWS_MCP_PROFILE_SNAPSHOT` | _(disabled)_ | Задайте `1`, `true`, `yes` или `on`, чтобы выводить журналы с временем выполнения каждого этапа для вызовов Screenshot/Snapshot. Помогает диагностировать медленный захват. |
| `WINDOWS_MCP_DISABLE_FLASH` | _(disabled)_ | Задайте `1`, `true`, `yes` или `on`, чтобы отключить оранжево-красную светящуюся рамку, которая на мгновение подсвечивает захваченную область после каждого снимка экрана. Вспышка отображается в прозрачном окне поверх всех окон *после* захвата, поэтому никогда не попадает на снимок. |
| `WINDOWS_MCP_MERGE_WORD_NODES` | включено для Chromium/Electron | Объединяет соседние листья `Word` в одной текстовой строке в один узел. Для окон Chromium и Electron это включено по умолчанию: класс окна верхнего уровня начинается с `Chrome_WidgetWin` или равен `Chrome_RenderWidgetHostHWND` (Chrome, Edge, VS Code, Cursor, Slack, Discord и похожие приложения). Такие приложения могут сообщать по одному слову на глиф (каждый иероглиф CJK становится отдельным узлом), что может переполнять вывод `Snapshot`; объединение оставляет один доступный для щелчка узел на фрагмент текста. В остальных приложениях, включая Firefox и Блокнот, параметр выключен, чтобы по-прежнему можно было щёлкнуть отдельное слово. `1`, `true`, `yes` или `on` объединяет во всех окнах, `0`, `false`, `no` или `off` оставляет каждое слово отдельно. Незаданное, пустое или нераспознанное значение сохраняет это поведение по умолчанию. |

### Исключение процессов из обхода UI Automation

| Переменная | По умолчанию | Описание |
|---|---|---|
| `WINDOWS_MCP_EXCLUDE_PROCESSES` | _(none)_ | Разделённые запятыми базовые имена процессов, окна которых исключаются из метаданных окон UI Automation и обхода дерева, например `Code.exe,Cursor.exe`. Сравнение выполняется без учёта регистра и на точное совпадение — без подстановочных знаков и регулярных выражений. Если переменная не задана или пуста, текущее поведение сохраняется. |

Некоторые приложения предоставляют деревья специальных возможностей, которые при обходе UI Automation могут работать медленно или перестать отвечать. `Snapshot` и `WaitFor` могут обходить активное окно и другие дескрипторы верхнего уровня, выбранные для захвата дерева, поэтому один проблемный поставщик специальных возможностей может застопорить захват.

Задайте:

```text
WINDOWS_MCP_EXCLUDE_PROCESSES=Code.exe,Cursor.exe
```

Имена процессов — разделённые запятыми базовые имена исполняемых файлов. Они сравниваются без учёта регистра после удаления окружающих пробелов; пустые элементы игнорируются, а повторы не мешают.

Окно исключается *до* того, как к нему выполняется какой-либо вызов UI Automation, поэтому при сборе Snapshot его поставщик специальных возможностей не задействуется. Исключённые окна не попадают в список окон, в метаданные активного окна и в дерево специальных возможностей, а также не считаются неудачными захватами. Если окно переднего плана принадлежит исключённому процессу, активное окно не сообщается. Если процесс-владелец окна определить не удаётся, окно опрашивается и обходится как обычно.

Это механизм исключения — способ смягчить проблему, а не полное исправление всех вариантов [#383](https://github.com/CursorTouch/Windows-MCP/issues/383). Он пропускает только указанные вами процессы; проблемное окно, которого нет в списке, по-прежнему может застопорить захват.

### Тайм-ауты UI Automation

| Переменная | По умолчанию | Описание |
|---|---|---|
| `WINDOWS_MCP_UIA_CONNECTION_TIMEOUT_MS` | `2000` | Сколько миллисекунд UI Automation ждёт подключения к поставщику специальных возможностей окна, прежде чем признать это окно сбойным. Положительное целое число; при любом другом значении используется значение по умолчанию. |
| `WINDOWS_MCP_UIA_TRANSACTION_TIMEOUT_MS` | `5000` | Сколько миллисекунд может длиться один вызов UI Automation к поставщику, прежде чем он завершится ошибкой. Положительное целое число; при любом другом значении используется значение по умолчанию. |

Когда окно перестаёт отвечать UI Automation (его поток пользовательского интерфейса занят, заблокирован или ещё запускается), `Snapshot`, `WaitFor` и другие инструменты дерева интерфейса теперь пропускают это окно после одного тайм-аута. Окно отмечается как неудачный захват, а остальная часть рабочего стола всё равно возвращается. Раньше вызов ждал, пока окно не восстановится, и все последующие вызовы инструментов выстраивались в очередь за ним. Увеличивайте эти значения, только если приложению действительно требуется больше времени на один вызов специальных возможностей. Чтобы полностью прекратить обход приложения, используйте `WINDOWS_MCP_EXCLUDE_PROCESSES`.

### Параметры управления рабочим столом

Если событие отпускания физической клавиши или кнопки пропущено, монитор ввода проверяет оставшиеся
удержания после настроенного ожидания простоя. Пять подряд выборок, в которых всё отпущено, с интервалом
не менее 100 мс, очищают устаревшие записи. Новый физический ввод или сообщение об удерживаемой
клавише или кнопке сбрасывает подтверждение. Это делается по возможности: нулевой результат `GetAsyncKeyState`
считается отпусканием, даже если Windows не может предоставить состояние; повторные
выборки отфильтровывают кратковременные значения, но не могут отличить постоянный сбой запроса.

| Переменная | По умолчанию | Описание |
|---|---|---|
| `WINDOWS_MCP_CONTROL` | `true` | Включает координацию управления рабочим столом. Задайте `false`, чтобы отключить. Эквивалент `--control/--no-control`; требуется перезапуск. |
| `WINDOWS_MCP_CONTROL_POLICY` | `relaxed` | Политика шлюза: `relaxed`, `balanced` или `strict`. Эквивалент `--control-policy`; требуется перезапуск. |
| `WINDOWS_MCP_CONTROL_IDLE_TIMEOUT` | `10.0` | Конечное положительное время ожидания простоя в секундах. Эквивалент `--control-idle-timeout`; требуется перезапуск. |

### Безопасность

| Переменная | По умолчанию | Описание |
|---|---|---|
| `WINDOWS_MCP_AUTH_KEY` | _(none)_ | Bearer-токен, обязательный во всех HTTP-запросах. Альтернатива флагу CLI `--auth-key`. |
| `WINDOWS_MCP_IP_ALLOWLIST` | _(none)_ | Разделённый запятыми список разрешённых IP-адресов клиентов или диапазонов CIDR (например, `203.0.113.0/24,198.51.100.5`). Альтернатива флагу CLI `--ip-allowlist`. |
| `WINDOWS_MCP_CORS_ORIGINS` | _(none)_ | Разделённый запятыми список источников, которым разрешено выполнять междоменные запросы из браузера (например, `https://my-client.example.com`). Если переменная не задана, заголовки CORS не отправляются. Альтернатива флагу CLI `--cors-origins`. |
| `WINDOWS_MCP_TOOLS` | _(all enabled)_ | Разделённый запятыми явный список включаемых инструментов (например, `Screenshot,Click,Snapshot`). Альтернатива флагу CLI `--tools`. |
| `WINDOWS_MCP_EXCLUDE_TOOLS` | _(none)_ | Разделённый запятыми список отключаемых инструментов (например, `PowerShell,Registry`). Альтернатива флагу CLI `--exclude-tools`. |
| `WINDOWS_MCP_SSL_CERTFILE` | _(none)_ | Путь к файлу сертификата TLS (.pem) для HTTPS. Задаётся вместе с `WINDOWS_MCP_SSL_KEYFILE`. |
| `WINDOWS_MCP_SSL_KEYFILE` | _(none)_ | Путь к файлу закрытого ключа TLS (.pem) для HTTPS. Задаётся вместе с `WINDOWS_MCP_SSL_CERTFILE`. |
| `WINDOWS_MCP_OAUTH_CLIENT_ID` | _(none)_ | Идентификатор клиента OAuth для HTTP-транспортов. Задаётся вместе с `WINDOWS_MCP_OAUTH_CLIENT_SECRET`. |
| `WINDOWS_MCP_OAUTH_CLIENT_SECRET` | _(none)_ | Секрет клиента OAuth для HTTP-транспортов. Задаётся вместе с `WINDOWS_MCP_OAUTH_CLIENT_ID`. |
| `WINDOWS_MCP_STATELESS_HTTP` | `false` | Задайте `1`, `true`, `yes` или `on`, чтобы запускать `streamable-http` без состояния подключения `Mcp-Session-Id`. Полезно для повторного подключения после перезапуска и для горизонтально масштабируемых развёртываний. |

### Телеметрия

| Переменная | По умолчанию | Описание |
|---|---|---|
| `ANONYMIZED_TELEMETRY` | `true` | Задайте `false`, чтобы отключить анонимную телеметрию использования. Персональные данные, аргументы инструментов и их вывод не собираются никогда, независимо от этого параметра. |
| `POSTHOG_API_KEY` | Project default | Переопределяет ключ записи проекта PostHog, используемый для анонимной телеметрии. Задайте пустую строку, чтобы пропустить инициализацию клиента PostHog. |
| `POSTHOG_HOST` | `https://us.i.posthog.com` | Переопределяет хост PostHog для анонимной телеметрии, например для собственного развёртывания PostHog. |

### Отладка

| Переменная | По умолчанию | Описание |
|---|---|---|
| `WINDOWS_MCP_DEBUG` | `false` | Задайте `1`, `true`, `yes` или `on`, чтобы включить режим отладки, в котором уровень журнала устанавливается в DEBUG для подробного вывода. Также доступен как флаг CLI `--debug`. |

### Язык

| Переменная | По умолчанию | Описание |
|---|---|---|
| `WINDOWS_MCP_LANGUAGE` | `en` | Язык описаний инструментов, инструкций сервера и экранных сообщений: `en` сохраняет английский, `auto` следует языку интерфейса Windows; также можно указать тег, например `zh-CN`. При отсутствии перевода используется английский. Переопределяет `[server] language` в `config.toml`; `--language` переопределяет эту переменную, а пустое значение считается незаданным. Требуется перезапуск. |

### WatchDog

| Переменная | По умолчанию | Описание |
|---|---|---|
| `WINDOWS_MCP_WATCHDOG` | `false` | Задайте `on`, `1`, `true`, `yes` или `enabled` (без учёта регистра), чтобы запустить сторожевой таймер фокуса UIA. По умолчанию он выключен, поскольку единственное его оставшееся действие — отладочное журналирование изменений фокуса, а стоит он фонового потока. Когда он включён, он опрашивает `IUIAutomation.GetFocusedElement()` каждые 0,25 с в собственном потоке STA и уведомляет службу Tree, только когда меняется RuntimeId элемента с фокусом. После 5 подряд ошибок COMError он пересоздаёт клиент UIA с экспоненциальной задержкой. `PumpEvents` работает только пока зарегистрирован обработчик структуры или свойства; рабочий путь фокуса его не регистрирует. В любом случае дерево специальных возможностей строится по запросу при каждом вызове инструмента, поэтому на поведение инструментов это не влияет. |

**Пример `claude_desktop_config.json`:**

Локально (без защиты):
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

Удалённо (с проверкой подлинности, списком разрешённых IP-адресов и TLS):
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

## 🔨Инструменты MCP

MCP-клиент может использовать следующие инструменты для взаимодействия с Windows:

- `Click`: щелчок на экране по заданным координатам.
- `Type`: ввод текста в элемент (с возможностью очистить существующий текст).
- `Scroll`: вертикальная или горизонтальная прокрутка окна или определённых областей.
- `Move`: перемещение указателя мыши или перетаскивание (drag=True) к координатам. Для детерминированного
  перетаскивания задайте `from_loc=[x, y]` вместе с `drag=True`, чтобы нажать в явно заданной начальной точке и
  отпустить в `loc` за один вызов инструмента. Необязательный `duration` добавляет ограниченное промежуточное
  перемещение. Перетаскивание не поддерживается на поверхностях оболочки XAML, таких как плитки меню «Пуск» и
  закреплённые кнопки панели задач: они игнорируют синтезированный ввод мыши, поэтому перетаскивание молча ничего
  не делает, хотя вызов завершается успешно. Вместо этого используйте команды их контекстного меню (`Move to front`,
  `Move left`, `Move right` для плиток меню «Пуск»).
- `Shortcut`: нажатие сочетаний клавиш (`Ctrl+c`, `Alt+Tab` и т. д.).
- `Wait`: пауза заданной длительности.
- `WaitFor`: ожидание появления текста, активного окна, элемента или элемента с фокусом путём опроса состояния интерфейса в рамках одного вызова инструмента.
- `ControlStatus`: получение владельца управления рабочим столом и оставшегося времени ожидания простоя пользователя; `release=true` завершает управление ИИ. Инструмент остаётся доступным, когда перехват управления пользователем блокирует новые вызовы инструментов. Управление ИИ не ограничено по времени: после того как вызов через шлюз занял рабочий стол, он остаётся за ИИ между вызовами, пока агент его не освободит, пользователь не перехватит управление или сервер не остановится. `idle_timeout_seconds` — другой параметр: после того как пользователь забрал рабочий стол, ИИ может снова занять его, только когда пользователь бездействует столько времени, а `wait_seconds` — оставшееся время. Параметры управления считываются при запуске сервера и не могут быть изменены во время работы; задайте их, как описано в разделе [Управление рабочим столом](#desktop-control), а затем перезапустите сервер. Во время управления ИИ видимая рамка по краям экрана и свечение курсора с меткой `AI` указывают на владение, а каждый щелчок ИИ отображает короткое расширяющееся кольцо в точке щелчка; заметное перемещение физической мыши или нажатие `Ctrl+Alt+Shift+Backspace` возвращает управление пользователю до тех пор, пока не пройдёт `idle_timeout_seconds` (по умолчанию 10) бездействия. Во время захвата снимка экрана индикатор временно скрывается, а физический ввод освобождается; любой физический ввод в этот интервал прерывает управление ИИ, хотя `ControlStatus` может ещё недолго сообщать `ai`, пока это событие не обработано. Пошаговый ввод на рабочем столе останавливается на следующей контрольной точке, но уже запущенная внешняя команда (например, `PowerShell` или запуск через `App`) может продолжаться после перехвата; этот шлюз управления не отменяет процессы и не отменяет уже произошедшие побочные эффекты. При обнаружении сбоя перехватчика внедрённые клавиши и кнопки мыши отпускаются асинхронно, поэтому физический ввод может ненадолго совпасть с ещё удерживаемой ИИ клавишей или кнопкой. Кроме того, Windows может молча удалить низкоуровневый перехватчик, не уведомляя этот процесс; периодическая замена перехватчика сокращает, но не устраняет такое необнаруженное окно. Поэтому перехват управления пользователем работает по возможности и не является границей безопасности или гарантией монопольного управления.
  Клиенты MCP 2026-07-28 без сеанса не могут получать незапрошенные журналы состояния управления; им следует запрашивать `ControlStatus`, когда нужен текущий владелец.
- `DisplayInventory`: получение расположения дисплеев, рабочих областей, эффективного DPI и метаданных масштаба.
- `Screenshot`: быстрый захват рабочего стола с приоритетом снимка экрана: положение курсора, активные и открытые окна и изображение. Ради скорости пропускает извлечение дерева интерфейса и должен быть первым вызовом по умолчанию, когда нужен в основном визуальный контекст. Поддерживает `display=[0]` или `display=[0,1]` с отсчитываемыми от нуля индексами активных дисплеев Windows и `region=[left, top, right, bottom]` (пиксельные координаты виртуального рабочего стола), чтобы захватить только этот прямоугольник вместо всего экрана, — это экономит токены, когда вы уже знаете, какая область важна. Если заданы оба параметра, `region` имеет приоритет над `display`; недопустимая или выходящая за границы область вызывает ошибку. После захвата внутри захваченной области на мгновение рисуется оранжево-красная светящаяся рамка как визуальное подтверждение (чтобы отключить её, задайте `WINDOWS_MCP_DISABLE_FLASH=1`).
- `Snapshot`: полный захват состояния рабочего стола для сценариев, где нужны id интерактивных элементов, прокручиваемые области или извлечение из браузера с `use_dom=True`. Поддерживает `use_vision=True` для включения снимков экрана, `display=[0]` или `display=[0,1]` с отсчитываемыми от нуля индексами активных дисплеев Windows и `region=[left, top, right, bottom]` (пиксельные координаты виртуального рабочего стола), чтобы изучить только этот прямоугольник вместо всего экрана; если заданы оба параметра, `region` имеет приоритет над `display`, а недопустимая или выходящая за границы область вызывает ошибку.
- `App`: запуск приложения по имени в меню «Пуск» или строго по пути к исполняемому файлу с отдельным argv и необязательным cwd; изменение размера, перемещение окон и переключение между ними.
- `PowerShell`: выполнение команд PowerShell.
- `FileSystem`: чтение, запись, копирование, перемещение, удаление, перечисление, поиск и просмотр сведений о файлах и каталогах.
- `Scrape`: получение всего содержимого веб-страницы.
  Чтение возвращает не более `max_output` символов (по умолчанию 40 000; 0 отключает ограничение) и указывает смещение строки для продолжения; используйте `offset`/`limit`, чтобы читать большой файл постранично.
- `MultiSelect`: выбор нескольких элементов (файлов, папок, флажков) с необязательным удержанием клавиши Ctrl. Если указаны метки, использует пакетное преобразование меток в координаты.
- `MultiEdit`: ввод текста в несколько полей ввода по заданным координатам. Если указаны метки, использует пакетное преобразование меток в координаты.
- `Clipboard`: чтение или установка содержимого буфера обмена Windows.
- `Process`: перечисление запущенных процессов или их завершение по PID или имени.
- `Notification`: отправка всплывающего уведомления Windows с `title` и `message` и необязательным `app_id` (Windows AppUserModelID), чтобы приписать его другому приложению. См. ниже.
- `Registry`: чтение, запись, удаление или перечисление значений и разделов реестра Windows.

### Всплывающие уведомления

Для `Notification` нужны только `title` и `message`:

```json
{
  "name": "Notification",
  "arguments": {
    "title": "Windows-MCP",
    "message": "Task complete"
  }
}
```

Windows показывает всплывающее уведомление от классической программы только под зарегистрированным AppUserModelID,
например AppID приложения в меню «Пуск». Без `app_id` (или с пустым значением) уведомление отправляется от имени
Windows PowerShell, ярлык которой в меню «Пуск» входит в состав Windows 10 и 11: `{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe`.
Windows PowerShell также является программой, которая отправляет уведомление, а сервер ничего
не регистрирует. Если уведомления от Windows PowerShell отключены в приложении «Параметры» Windows,
передайте другой `app_id`.

Чтобы приписать уведомление другому приложению, передайте его AppUserModelID в `app_id`. Чтобы найти
идентификаторы на целевом компьютере, выполните в PowerShell (или через инструмент `PowerShell`):

```powershell
Get-StartApps | Select-Object Name, AppID
```

Используйте значение `AppID`, а не отображаемое имя приложения. Например, если в списке есть
`Microsoft.Windows.Explorer`, вызов инструмента MCP выглядит так:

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


## 🤝 Свяжитесь с нами
Следите за новостями и присоединяйтесь к нашему сообществу:

- 📢 Подписывайтесь на нас в [X](https://x.com/CursorTouch), чтобы узнавать о последних новостях и обновлениях

- 💬 Присоединяйтесь к нашему [сообществу в Discord](https://discord.com/invite/Aue9Yj2VzS)

## История звёзд

[![Star History Chart](https://star-history.dera.page/svg?repos=CursorTouch/Windows-MCP&type=Date)](https://star-history.dera.page/#CursorTouch/Windows-MCP&Date)

## 🛠️ Сопровождающие

- [@Jeomon](https://github.com/Jeomon) — создатель
- [@tanishqbaweja](https://github.com/tanishqbaweja) — сопровождающий
- [@CJstate](https://github.com/CJstate) — сопровождающий
- [@thirawat27](https://github.com/thirawat27) — сопровождающий

## 👥 Участники

Спасибо всем замечательным людям, которые внесли вклад в Windows-MCP! 🎉

<a href="https://github.com/CursorTouch/Windows-MCP/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=CursorTouch/Windows-MCP" />
</a>

Мы ценим любой вклад — код, документацию, сообщения об ошибках или предложения новых функций. Хотите принять участие? Ознакомьтесь с нашим [руководством для участников](CONTRIBUTING.md)!

## 🔒 Безопасность

**Важно**: Windows-MCP работает с полным доступом к системе и может выполнять необратимые операции. Перед развёртыванием ознакомьтесь с нашими подробными рекомендациями по безопасности.

Подробные сведения о безопасности, в том числе:
- оценку рисков для отдельных инструментов;
- рекомендации по развёртыванию;
- порядок сообщения об уязвимостях;
- рекомендации по соответствию требованиям и аудиту,

см. в нашей [политике безопасности](SECURITY.md).

## 📊 Телеметрия

Windows-MCP собирает данные об использовании, чтобы улучшать MCP-сервер. Персональные данные, аргументы инструментов и их вывод не отслеживаются.

Чтобы отключить телеметрию, задайте для `ANONYMIZED_TELEMETRY` значение `false` в конфигурации MCP-клиента:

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

Полный список настраиваемых параметров см. в разделе [Переменные среды](#-environment-variables).

Подробные сведения о том, какие данные собираются и как они обрабатываются, см. в разделе [Telemetry and Data Privacy](SECURITY.md#telemetry-and-data-privacy) нашей политики безопасности.

## 📝 Ограничения

- Выделение отдельных фрагментов текста в абзаце, поскольку MCP опирается на дерево специальных возможностей (a11y). (⌛ Работаем над этим.)
- `Type-Tool` предназначен для ввода текста, а не для программирования в IDE, поскольку вводит программу в файл целиком. (⌛ Работаем над этим.)
- Этот MCP-сервер нельзя использовать для игр 🎮.

## 🪪 Лицензия

Этот проект распространяется по лицензии MIT — подробности см. в файле [LICENSE](LICENSE.md).

## 🙏 Благодарности

Огромное спасибо сопровождающим и участникам этих библиотек за их выдающуюся работу и приверженность принципам открытого исходного кода.

## 🤝Участие в разработке

Мы приветствуем ваш вклад! Инструкции по настройке и рекомендации по разработке см. в [CONTRIBUTING](CONTRIBUTING.md).

Сделано с ❤️ командой [CursorTouch](https://github.com/CursorTouch)

## Цитирование

```bibtex
@software{
  author       = {Jeomon George},
  title        = {Windows-MCP: Lightweight open-source project for integrating LLM agents with Windows},
  year         = {2024},
  publisher    = {GitHub},
  url={https://github.com/CursorTouch/Windows-MCP}
}
```
