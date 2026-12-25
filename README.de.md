<div align="center">
  <h1>🪟 Windows-MCP</h1>

  <p>
    <a href="README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.ja.md">日本語</a> | <a href="README.ko.md">한국어</a> | <a href="README.es.md">Español</a> | <a href="README.pt-BR.md">Português (Brasil)</a> | Deutsch | <a href="README.fr.md">Français</a> | <a href="README.ru.md">Русский</a> | <a href="README.ar.md">العربية</a> | <a href="README.th.md">ไทย</a>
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

> Dies ist eine Übersetzung von [README.md](README.md). Bei Abweichungen gilt die englische README als aktuelle Fassung.

**Windows-MCP** ist ein schlankes Open-Source-Projekt, das KI-Agents nahtlos in das Windows-Betriebssystem integriert. Als MCP-Server schließt es die Lücke zwischen LLMs und dem Windows-Betriebssystem, sodass Agents Aufgaben wie **Dateinavigation, App-Steuerung, UI-Interaktion, QA-Tests** und mehr ausführen können.

mcp-name: io.github.CursorTouch/Windows-MCP

## Neuigkeiten
- Windows-MCP hat `2M+ Users` in den [Claude Desktop Extensions](https://claude.ai/directory) erreicht. 
- Probieren Sie [🪟Windows-Use](https://pypi.org/project/windows-use/) aus, einen mit Windows-MCP erstellten Agent.
- Windows-MCP ist jetzt auf [PyPI](https://pypi.org/project/windows-mcp/) verfügbar (und unterstützt damit `uvx windows-mcp`)
- Windows-MCP wurde in die [MCP Registry](https://github.com/modelcontextprotocol/registry) aufgenommen

### Unterstützte Betriebssysteme

- Windows 10
- Windows 11

Das aktuelle Paket erfordert Python 3.14+, das [Windows 10 und neuer unterstützt](https://docs.python.org/3.14/using/windows.html#supported-versions). Ältere Windows-Versionen werden von der aktuellen Installation nicht unterstützt.

## 🎥 Demos

<https://github.com/user-attachments/assets/d0e7ed1d-6189-4de6-838a-5ef8e1cad54e>

<https://github.com/user-attachments/assets/d2b372dc-8d00-4d71-9677-4c64f5987485>

## ✨ Hauptfunktionen

- **Nahtlose Windows-Integration**  
  Interagiert nativ mit Windows-UI-Elementen, öffnet Apps, steuert Fenster, simuliert Benutzereingaben und mehr.

- **Beliebiges LLM verwenden (Vision optional)**
   Anders als viele Automatisierungstools ist Windows-MCP weder auf klassische Computer-Vision-Verfahren noch auf speziell feinabgestimmte Modelle angewiesen; es funktioniert mit jedem LLM und verringert so Komplexität und Einrichtungsaufwand.

- **Umfangreiche Tools für die UI-Automatisierung**  
  Enthält Tools für grundlegende Tastatur- und Mausbedienung sowie zum Erfassen des Fenster- bzw. UI-Zustands.

- **Schlank und Open Source**  
  Minimale Abhängigkeiten und einfache Einrichtung, mit vollständigem Quellcode unter der MIT-Lizenz.

- **Anpassbar und erweiterbar**  
  Passen Sie Tools einfach an Ihre eigenen Anforderungen an Automatisierung oder KI-Integration an, oder erweitern Sie sie.

- **Interaktion in Echtzeit**  
  Die typische Latenz zwischen Aktionen (z. B. von einem Mausklick zum nächsten) liegt bei **0,2 bis 0,5 Sekunden** und kann je nach Anzahl aktiver Anwendungen, Systemlast und Inferenzgeschwindigkeit des LLM leicht schwanken.

- **DOM-Modus für die Browserautomatisierung**  
  Der spezielle Modus `use_dom=True` für das State-Tool konzentriert sich ausschließlich auf den Inhalt der Webseite und filtert Elemente der Browser-UI heraus, für eine sauberere, effizientere Webautomatisierung. Unterstützt Chrome, Edge und Firefox (Firefox verwendet einen IAccessible2-Fallback, da es `RootWebArea` nicht über UIA bereitstellt).

## 🛠️Installation

**Hinweis:** Wenn Sie diesen MCP-Server zum ersten Mal installieren, kann dies ein bis zwei Minuten dauern, da die Abhängigkeiten aus `pyproject.toml` installiert werden. Beim ersten Start kann beim Server ein Timeout auftreten; ignorieren Sie dies und starten Sie ihn neu.

### Voraussetzungen

- Python 3.14+
- UV (Paket-Manager) von Astral, installieren Sie ihn mit `pip install uv` oder `curl -LsSf https://astral.sh/uv/install.sh | sh`
- Das Tool `App` löst sowohl lokalisierte Anzeigenamen im Startmenü als auch interne App-Namen auf; eine englische Windows-Anzeigesprache ist nicht erforderlich.

### Bei der Anmeldung ausführen

Führen Sie den Server bei Bedarf direkt aus:

```shell
uvx windows-mcp serve
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

Installieren Sie ihn als Hintergrundaufgabe, die sofort und bei jeder Anmeldung startet:

```shell
windows-mcp install

# Or choose the HTTP transport and bind address explicitly
windows-mcp install --transport sse --host 127.0.0.1 --port 8000
```

Dadurch werden eine benutzerspezifische geplante Aufgabe namens `windows-mcp-server` und ein Wrapperskript unter
`~/.windows-mcp/start-server.cmd` erstellt. Verwenden Sie `windows-mcp uninstall`, um sie zu entfernen. Protokolle werden
in `~/.windows-mcp/server.log` und `~/.windows-mcp/server.error.log` geschrieben.

<details>
  <summary>In Claude Desktop installieren</summary>

  1. Installieren Sie [Claude Desktop](https://claude.ai/download).

```shell
npm install -g @anthropic-ai/mcpb
```

  2. Konfigurieren Sie den MCP-Server.

  **Option A: Installation über PyPI (empfohlen)**
  
  Verwenden Sie `uvx`, um die neueste Version direkt über PyPI auszuführen.

  Fügen Sie Folgendes zu Ihrer `claude_desktop_config.json` hinzu:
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

  **Option B: Installation aus dem Quellcode**

  1. Klonen Sie das Repository:
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. Fügen Sie Folgendes zu Ihrer `claude_desktop_config.json` hinzu:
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
  3. Starten Sie Claude Desktop vollständig neu und prüfen Sie, ob der Server in der Liste der MCP-Tools erscheint.

  **Claude Desktop MSIX (Windows Store)**

  Das als MSIX gepackte Claude Desktop (Microsoft Store-Version) virtualisiert `%APPDATA%`. Dies führt zu zwei Hauptproblemen:
  1. Die Konfigurationsdatei befindet sich unter: `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json` (nicht unter `%APPDATA%\Claude\`).
  2. Die automatische Installation aus dem „Claude Directory“ schlägt fehl, da die Variable `${__dirname}` zum falschen (nicht virtualisierten) Pfad aufgelöst wird.

  **So konfigurieren Sie Windows-MCP in der Windows Store-Version von Claude:**
  
  Sie müssen die Konfigurationsdatei manuell bearbeiten. Beachten Sie, dass Electron-Apps in der MSIX-Sandbox den System-`PATH` nicht erben; Sie müssen daher den **vollständigen absoluten Pfad** zu `uvx.exe` (oder `uv.exe`) angeben.

  **Option A: Vorinstallierte ausführbare Datei verwenden**

  1. Führen Sie in einem Terminal `uv tool install windows-mcp` aus.
  2. Verwenden Sie die erzeugte ausführbare Datei in Ihrer Konfiguration:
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

  **Option B: uvx verwenden**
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

  **Option C: Installation aus dem Quellcode**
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

  Ersetzen Sie `<user>` durch Ihren Windows-Benutzernamen. Um die richtigen Pfade zu ermitteln, führen Sie `where uvx`, `where windows-mcp` oder `where uv` aus. Beenden Sie Claude Desktop vollständig (Infobereich → Beenden) und öffnen Sie es nach dem Speichern der Konfiguration erneut.

  Weitere Hinweise zur Fehlerbehebung bei der Integration in Claude Desktop finden Sie in der [MCP-Dokumentation](https://modelcontextprotocol.io/quickstart/server#claude-for-desktop-integration-issues).
</details>

<details>
  <summary>In Perplexity Desktop installieren</summary>

  1. Installieren Sie [Perplexity Desktop](https://apps.microsoft.com/detail/xp8jnqfbqh6pvf).
  2. Öffnen Sie Perplexity Desktop und wechseln Sie zu `Settings -> Connectors -> Add Connector -> Advanced`.
  3. Geben Sie als Namen `Windows-MCP` ein und fügen Sie dann eine der folgenden Konfigurationen ein.


  **Option A: Installation über PyPI (empfohlen)**

  ```json
  {
    "command": "uvx",
    "args": [
      "windows-mcp",
      "serve"
    ]
  }
  ```

  **Option B: Installation aus dem Quellcode**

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

  4. Klicken Sie auf `Save` und starten Sie Perplexity Desktop bei Bedarf neu.

Weitere Hinweise zur Fehlerbehebung bei der Integration in Perplexity Desktop finden Sie unter [Perplexity MCP Support](https://www.perplexity.ai/help-center/en/articles/11502712-local-and-remote-mcps-for-perplexity). Die Dokumentation enthält hilfreiche Tipps zum Prüfen von Protokollen und zum Beheben häufiger Probleme.
</details>

<details>
  <summary> In Gemini CLI installieren</summary>

  1. Installieren Sie Gemini CLI.

```shell
npm install -g @google/gemini-cli
```

  2. Öffnen Sie `%USERPROFILE%/.gemini/settings.json`.
  3. Fügen Sie die Konfiguration `windows-mcp` hinzu und speichern Sie sie.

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
*Hinweis: Um aus dem Quellcode auszuführen, ersetzen Sie den Befehl durch `uv` und die Argumente durch `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

  4. Starten Sie Gemini CLI neu.
</details>

<details>
  <summary>In Qwen Code installieren</summary>
  1. Installieren Sie Qwen Code.

```shell
npm install -g @qwen-code/qwen-code@latest
```
  2. Öffnen Sie `%USERPROFILE%/.qwen/settings.json`.
  3. Fügen Sie die Konfiguration `windows-mcp` hinzu und speichern Sie sie.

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
*Hinweis: Um aus dem Quellcode auszuführen, ersetzen Sie den Befehl durch `uv` und die Argumente durch `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

  4. Starten Sie Qwen Code neu.
</details>

<details>
  <summary>In Codex (CLI und Desktop-App) installieren</summary>
  1. Installieren Sie Codex CLI, oder überspringen Sie diesen Schritt, wenn Sie die Codex-Desktop-App verwenden.

```shell
npm install -g @openai/codex
```
  2. Öffnen Sie `%USERPROFILE%/.codex/config.toml`.
  3. Fügen Sie die Konfiguration `windows-mcp` hinzu und speichern Sie sie.

```toml
[mcp_servers.windows-mcp]
command="uvx"
args=[
  "windows-mcp",
  "serve"
]
startup_timeout_sec=60
```
*Hinweis: Um aus dem Quellcode auszuführen, ersetzen Sie den Befehl durch `uv` und die Argumente durch `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

*Hinweis: Codex CLI, Desktop-App und IDE-Erweiterung teilen sich diese Konfiguration, einmal einrichten genügt also. Codex wartet standardmäßig nur 10 Sekunden auf den Start eines Servers, und der erste Start mit `uvx` lädt Abhängigkeiten herunter; behalten Sie daher `startup_timeout_sec` bei.*

  4. Starten Sie Codex CLI oder die Desktop-App neu.
</details>

<details>
  <summary>In Autohand Code installieren</summary>

  Fügen Sie den veröffentlichten stdio-Server über ein Windows-Terminal hinzu:

  ```shell
  autohand mcp add windows-mcp uvx windows-mcp serve
  ```

  Fügen Sie `--scope project` nach `add` hinzu, um die Serverkonfiguration im aktuellen Projekt zu speichern. Aktuelle Details zur Installation und CLI finden Sie unter [Autohand Code](https://github.com/autohandai/code-cli/).
</details>

<details>
  <summary>In Claude Code installieren</summary>

  1. Installieren Sie [Claude Code](https://code.claude.com/docs/en/setup):

```shell
npm install -g @anthropic-ai/claude-code
```

  2. Konfigurieren Sie den Server:

  **Option A: Installation über PyPI (empfohlen)**

  Verwenden Sie `uvx`, um die neueste Version direkt über PyPI auszuführen.

  ```shell
  claude mcp add --transport stdio windows-mcp -- uvx windows-mcp serve
  ```

  **Option B: Installation aus dem Quellcode**

  1. Klonen Sie das Repository:
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. Führen Sie den folgenden Befehl in Ihrem Terminal aus:
  ```shell
  claude mcp add --transport stdio windows-mcp -- uv --directory "<path>" run windows-mcp serve
  ```

  *Hinweis: Um den Server in allen Projekten verfügbar zu machen, fügen Sie dem Befehl `--scope user` hinzu.*

  3. Starten Sie Claude Code im Terminal erneut. Viel Spaß 🥳

  **Hinweis:** Wenn unter Windows Fehler vom Typ „Connection closed“ auftreten, verwenden Sie den vollständigen Pfad zu `uvx.exe`:

  ```shell
  claude mcp add --transport stdio windows-mcp -- C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve
  ```

  Um zu prüfen, ob der Server registriert ist, führen Sie `claude mcp list` aus. Verwenden Sie in Claude Code `/mcp`, um den Serverstatus zu prüfen.

  **Starttimeout.** Claude Code wartet 30 Sekunden auf den Start eines MCP-Servers (`MCP_TIMEOUT`). Beim ersten Start über `uvx` werden Abhängigkeiten heruntergeladen und installiert, und auf einem ausgelasteten oder vom Virenschutz überprüften Computer kann selbst ein Warmstart 15–30 Sekunden dauern, sodass der Server in `/mcp` möglicherweise als fehlgeschlagen angezeigt wird. Installieren Sie ihn entweder vorab mit `uv tool install windows-mcp` und registrieren Sie `windows-mcp.exe serve`, oder erhöhen Sie das Timeout, bevor Sie Claude Code starten:

  ```powershell
  $env:MCP_TIMEOUT = "120000"; claude
  ```

  **Umgebungsvariablen.** Übergeben Sie Einstellungen mit `--env`, zum Beispiel um die Telemetrie zu deaktivieren:

  ```shell
  claude mcp add --transport stdio --env ANONYMIZED_TELEMETRY=false windows-mcp -- uvx windows-mcp serve
  ```

  **Große Ergebnisse.** Claude Code gibt eine Warnung aus, wenn ein Toolergebnis 10.000 Tokens überschreitet, und begrenzt es auf 25.000 (`MAX_MCP_OUTPUT_TOKENS`); Text mit mehr als 50.000 Zeichen wird stattdessen in einer Datei gespeichert, außer bei `Snapshot`, das bis zu 100.000 Zeichen inline erlaubt. Bevorzugen Sie `Screenshot` gegenüber `Snapshot`, wenn Sie nur den Bildschirm sehen müssen, übergeben Sie `region` oder `display`, um weniger aufzunehmen, und verringern Sie `WINDOWS_MCP_MAX_TREE_ELEMENTS`, wenn die UI-Strukturen zu groß sind.

  **WSL (Windows-Subsystem für Linux)**

  Wenn Sie Claude Code aus WSL ausführen, muss der MCP-Server trotzdem auf der Windows-Seite laufen (er benötigt Windows-APIs für die UI-Automatisierung). Verwenden Sie `powershell.exe` als Befehl, um WSL und Windows zu verbinden:

  1. Installieren Sie `uv` unter **Windows** (in einem PowerShell-Terminal):
  ```powershell
  irm https://astral.sh/uv/install.ps1 | iex
  ```

  2. Registrieren Sie den Server in Ihrem **WSL-Terminal**:
  ```shell
  claude mcp add windows-mcp --transport stdio -s user -- powershell.exe -Command "C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve"
  ```

  Ersetzen Sie `<user>` durch Ihren Windows-Benutzernamen. Das Flag `-s user` macht den Server in allen Projekten verfügbar.

  3. Starten Sie Claude Code neu und prüfen Sie dies mit `/mcp`.
</details>

## Agent Skills / Plugin Marketplace

Dieses Repository liefert ein agentenunabhängiges Skills-Plugin namens `windows-mcp` unter `plugins/windows-mcp`, gelistet über den generischen Marketplace in `.agents/plugins/marketplace.json`. Claude Code und Codex sind unterstützte Beispiele; jeder Agent, der dieses Marketplace-Layout versteht, kann dasselbe Plugin installieren.

### Claude Code

Fügen Sie in Claude Code dieses Repository als Plugin-Marketplace hinzu und installieren Sie anschließend das Plugin `windows-mcp` über `/plugin`:

```shell
/plugin marketplace add CursorTouch/Windows-MCP
```

### Codex

```shell
codex plugin marketplace add CursorTouch/Windows-MCP
codex plugin add windows-mcp@windows-mcp
```

Wenn dieses Repository Ihr Arbeitsverzeichnis ist, erkennt Codex `.agents/plugins/marketplace.json` außerdem automatisch.

---

## 🖥️ Windows-MCP ausführen

Windows-MCP läuft direkt auf Ihrem Windows-Computer und stellt seine Tools dem verbundenen MCP-Client bereit.

```shell
# Runs with stdio transport (default)
uvx windows-mcp serve

# Or with SSE/Streamable HTTP for network access
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

Mit optionalen Umgebungsvariablen können Sie das Verhalten anpassen – siehe [Umgebungsvariablen](#-environment-variables) weiter unten.

### Sicherheit für den Remotezugriff

Aktivieren Sie für den Netzwerkzugriff Authentifizierung und TLS:

```shell
windows-mcp serve --transport sse --host 0.0.0.0 \
  --auth-key "your_secret_token" \
  --ip-allowlist "203.0.113.0/24" \
  --ssl-certfile cert.pem --ssl-keyfile key.pem
```

Alle Optionen finden Sie unter [🔐 Sicherheit und Zugriffssteuerung](#-security--access-control).

### Transportoptionen

| Transport | Befehl | Anwendungsfall |
|---|---|---|
| `stdio` (Standard) | `serve --transport stdio` | Direkte Verbindung von MCP-Clients wie Claude Desktop, Cursor usw. |
| `sse` | `serve --transport sse --host HOST --port PORT` | Über das Netzwerk erreichbar per Server-Sent Events |
| `streamable-http` | `serve --transport streamable-http --host HOST --port PORT` | Über das Netzwerk erreichbar per HTTP-Streaming (für den Produktivbetrieb empfohlen) |

---

<a name="-security--access-control"></a>

## 🔐 Sicherheit und Zugriffssteuerung

### Authentifizierung
```shell
windows-mcp serve --transport sse --host 0.0.0.0 --auth-key "your_token"
```
Erfordert den Header `Authorization: Bearer your_token` bei allen Anforderungen.

### IP-Zulassungsliste
```shell
windows-mcp serve --auth-key "token" --ip-allowlist "203.0.113.0/24,198.51.100.5"
```
Beschränkt Verbindungen auf die angegebenen CIDR-Bereiche. Blockiert standardmäßig private und Loopback-IP-Adressen.

### CORS-Ursprünge

Standardmäßig werden **keine CORS-Header ausgegeben**. Browser blockieren ursprungsübergreifende Anforderungen durch ihre eigene Same-Origin-Policy, sodass beliebige Websites die MCP-Steuerungsebene nicht erreichen können, selbst wenn der Server auf `localhost` läuft. Zusätzlich wird anhand der Bindungsadresse automatisch eine Prüfung des Host-Headers (Schutz vor DNS-Rebinding) angewendet.

Wenn ein browserbasierter MCP-Client den Server erreichen muss, aktivieren Sie dies ausdrücklich mit einer Zulassungsliste von Ursprüngen:

```shell
windows-mcp serve --cors-origins "https://my-client.example.com,https://other.example.com"
```

Nur die aufgeführten Ursprünge erhalten `Access-Control-Allow-Origin`-Header; alle anderen ursprungsübergreifenden Anforderungen werden vom Browser abgelehnt. Die entsprechende Umgebungsvariable ist `WINDOWS_MCP_CORS_ORIGINS`.

### Toolauswahl
Alle Tools sind standardmäßig aktiviert. Verwenden Sie `--tools`, um nur bestimmte Tools zuzulassen, oder `--exclude-tools`, um bestimmte Tools zu sperren.

```shell
windows-mcp serve --tools "Screenshot,Click,Snapshot"   # Enable only these tools
windows-mcp serve --exclude-tools "PowerShell,Registry" # Disable specific tools
```

Bei Toolnamen wird die Groß-/Kleinschreibung nicht beachtet. Ein Name, der zu keinem Tool passt, beendet den Server mit einem Fehler, der die Toolnamen auflistet.

### TLS/HTTPS
```shell
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes

windows-mcp serve --ssl-certfile cert.pem --ssl-keyfile key.pem
```

### OAuth 2.0 + PKCE

Für MCP-Clients, die OAuth (z. B. Claude Desktop) statt eines statischen API-Schlüssels verwenden:

```shell
windows-mcp serve --transport streamable-http --host 0.0.0.0 \
  --ssl-certfile ~/.windows-mcp/cert.pem \
  --ssl-keyfile  ~/.windows-mcp/key.pem \
  --oauth-client-id my-client \
  --oauth-client-secret my-secret
```

**Konfiguration für Claude Desktop:**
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

Der OAuth-Server stellt Folgendes bereit:
- `GET /.well-known/oauth-authorization-server` — Servermetadaten (RFC 8414)
- `GET /oauth/authorize` — Authorization Code + PKCE (`S256` erforderlich)
- `POST /oauth/token` — Tokenaustausch (geheimer Clientschlüssel erforderlich)
- `POST /oauth/register` — deaktiviert; Clients müssen vorab bereitgestellt werden

Die dynamische Clientregistrierung ist deaktiviert. Umleitungs-URIs müssen Loopback-Adressen mit `http(s)` sein.
Authentifizierungsschlüssel und OAuth können gleichzeitig verwendet werden – beide werden als gültige Bearer-Tokens akzeptiert.

### Konfigurationsdatei (`~/.windows-mcp/config.toml`)

Statt jedes Mal Flags zu übergeben, können Sie Ihre Konfiguration in `~/.windows-mcp/config.toml` speichern. CLI-Flags haben immer Vorrang vor Werten aus der Konfigurationsdatei.

**Suchreihenfolge:**
1. `--config /path/to/config.toml`
2. `~/.windows-mcp/config.toml`

**stdio** — nur lokal, keine Sicherheitsmaßnahmen erforderlich:
```toml
[server]
transport = "stdio"
```

**SSE** — Netzwerkzugriff mit Authentifizierung und IP-Beschränkung:
```toml
[server]
transport = "sse"
host      = "0.0.0.0"
port      = 8000
auth_key  = "your-secret-key"

[security]
ip_allowlist = ["192.168.1.0/24"]
```

**Streamable HTTP** — mit Authentifizierung, TLS und ausgeschlossenen Tools:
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

Legen Sie Zertifikat- und Schlüsseldatei im selben Verzeichnis ab:

```
~/.windows-mcp/
├── config.toml
├── cert.pem
└── key.pem
```

Erzeugen Sie ein selbstsigniertes Zertifikat direkt in diesem Verzeichnis:

```shell
mkdir -p ~/.windows-mcp
openssl req -x509 -newkey rsa:4096 \
  -keyout ~/.windows-mcp/key.pem \
  -out ~/.windows-mcp/cert.pem \
  -days 365 -nodes
```

### Sprache der Toolbeschreibungen

Die Serveranweisungen, die Toolbeschreibungen und die beiden Hinweise auf dem Bildschirm (die Meldung
„Die KI steuert diesen Computer“ und der Bestätigungsdialog für die Übernahme der Steuerung) sind
standardmäßig auf Englisch. Setzen Sie `language` auf `auto`, um der Windows-Anzeigesprache zu folgen, wenn
Windows-MCP eine Übersetzung dafür mitliefert, oder auf ein Tag wie `zh-CN`; nicht übersetzte Teile bleiben auf
Englisch. Fenstertitel, Schaltflächen und anderer Bildschirmtext stammen immer von Windows in dessen eigener Sprache.

```toml
[server]
language = "auto"   # default is "en"; "auto" follows the Windows display language, or use a tag such as "zh-CN"
```

Auch verfügbar als Umgebungsvariable `WINDOWS_MCP_LANGUAGE`, als Flag `--language`
und als Einstellung „Tool Description Language“ der Claude Desktop-Erweiterung. Das Flag hat Vorrang
vor der Variablen und die Variable vor `config.toml`; eine leere Variable gilt als nicht gesetzt.
Englisch bleibt Standard, bis die Übersetzungen von Muttersprachlern geprüft wurden (bisher nur Chinesisch).

Übersetzungen liegen in `src/windows_mcp/language/`, eine JSON-Datei pro Sprache, benannt nach
dem Sprachteil des Tags (`en.json`, `zh.json`). Jede Datei listet `variants` auf; eine
Variante nennt die Windows-Tags, die sie bedient, und enthält `instructions` und `tools` (die
`description` eines Tools sowie `params` für Parameterbeschreibungen). `"*"` bedient jedes Tag der
Sprache, das keine Variante aufführt, sodass `en.json` en-US, en-GB und alle übrigen abdeckt:

```json
{
  "language": "zh",
  "variants": [
    {"tags": ["zh-CN", "zh-SG"], "instructions": "…", "tools": {"Click": {"description": "…"}}},
    {"tags": ["zh-TW", "zh-HK", "zh-MO"], "instructions": "…", "tools": {"Click": {"description": "…"}}}
  ]
}
```

Eine Variante kann auch nur einen Teil des Texts übersetzen: Der Rest stammt aus der Variante `"*"`
der Datei und danach aus `en.json`. Eine Datei ohne `"*"` (Chinesisch, dessen Varianten
unterschiedliche Schriftsysteme sind) leitet nicht aufgeführte Tags direkt an Englisch weiter. `en.json` ist das
Englisch, das der Code registriert, und ein Test schlägt fehl, wenn beide voneinander abweichen; aktualisieren Sie die Datei daher bei jeder
Änderung an einer Toolbeschreibung oder an den Serveranweisungen. Übersetzungen werden nicht
gegen spätere englische Änderungen geprüft; aktualisieren Sie sie daher in derselben Änderung, oder vermerken Sie im Pull
Request, welche noch den alten Text beschreiben.

Übersetzungen werden für Chinesisch (vereinfacht: zh-CN, zh-SG; traditionell: zh-TW, zh-HK,
zh-MO), Japanisch, Koreanisch, Spanisch, Portugiesisch (brasilianisch, auch für pt-PT verwendet), Deutsch,
Französisch und Russisch mitgeliefert. Sie wurden ohne Prüfung durch Muttersprachler erstellt; Korrekturen
sind daher willkommen, insbesondere bei Windows-Bezeichnungen auf dem Bildschirm wie dem Befehl „Move to front“
des Startmenüs, den keine Übersetzung bestätigen konnte.

<a name="desktop-control"></a>

### Desktopsteuerung

Die Desktopsteuerung ist standardmäßig mit der Richtlinie **relaxed** aktiviert: Direkte
Desktopaktionen unterliegen dem Gate, während Hintergrundtools laufen können, während Sie den Computer verwenden.
Konfigurieren Sie sie in `~/.windows-mcp/config.toml` (oder deaktivieren Sie sie vollständig mit `enabled = false`):

```toml
[control]
enabled = true
policy = "relaxed"
idle_timeout_seconds = 10.0
consent_countdown_seconds = 10
```

Oder überschreiben Sie sie für einen einzelnen Start des MCP-Servers:

```shell
windows-mcp serve --no-control
windows-mcp serve --control --control-idle-timeout 3
windows-mcp serve --control-policy strict
```

Geben Sie diese Optionen in den Startargumenten Ihres MCP-Clients nach `serve` an.
Die Priorität ist CLI > Umgebungsvariable > TOML > Standard. `--control` kann
`enabled = false` ausdrücklich überschreiben. Das Timeout akzeptiert endliche positive Sekundenwerte
(auch Bruchteile); null deaktiviert die Steuerung nicht. Der Standardwert bleibt 10 Sekunden.

Starten Sie den Windows-MCP-Serverprozess neu, nachdem Sie diese Einstellungen geändert haben. Es gibt weder
ein Neuladen im laufenden Betrieb noch ein KI-Konfigurationstool. `ControlStatus` meldet die wirksamen Werte `enabled`,
`policy` und `idle_timeout_seconds`, mit dem Status `disabled`, wenn die Steuerung deaktiviert ist.

Das Deaktivieren der Steuerung schaltet die Besitzprüfung, den Schutz physischer Eingaben, die
Übernahmeüberwachung und die Steuerungsanzeige ab. Tools bleiben verfügbar und werden nacheinander ausgeführt, wobei
das Aufräumen eingeschleuster Tasten und Maustasten erhalten bleibt. KI-Aktionen am Desktop können dann Ihre
eigenen Eingaben stören; auch PowerShell-Skripts können die UI bedienen. Die separate Einstellung für das
Aufblitzen bei Screenshots bleibt unverändert. Ist die Steuerung aktiviert, startet der Leerlauftimer bei
physischen Eingaben neu, sodass ein kürzerer Wert keine Aufrufe mit Gate zulässt, solange Sie den Computer weiter verwenden.

Bevor die KI einen neuen Steuerungszeitraum beginnt, färben sich die Bildschirmränder bernsteinfarben, und ein Dialogfeld
zählt ab `consent_countdown_seconds` herunter. **Allow now** startet die Steuerung sofort,
und Eingaben in der ersten Sekunde danach (wenn Ihre Hand die Maus loslässt) nehmen den
Desktop nicht zurück; die Übernahme-Tastenkombination tut dies weiterhin. **Deny** (oder das Schließen des Dialogfelds) lehnt den Aufruf mit `CONTROL_DENIED` ab, und ein
unbeantworteter Countdown startet die Steuerung, sodass unbeaufsichtigte Ausführungen weiter funktionieren. Wenn Sie während des Countdowns
Maus oder Tastatur verwenden, ohne zu antworten, behalten Sie die Steuerung, und der
Aufruf gibt `USER_CONTROL` zurück. Die Zustimmung gilt, bis Sie den Desktop zurücknehmen; spätere KI-Aufrufe
fragen nicht erneut, auch nicht, nachdem der Agent die Steuerung freigegeben hat. Die Abfrage erscheint auch, während Sie
den Computer verwenden, statt eines stillen `USER_CONTROL`. Nachdem Sie abgelehnt, die Abfrage während der Arbeit ignoriert
oder den Desktop von der KI zurückgenommen haben, geben Aufrufe `USER_CONTROL` zurück, ohne
zu fragen, bis Sie für `idle_timeout_seconds` inaktiv waren. Setzen Sie
`consent_countdown_seconds = 0` (0–60), um die Steuerung ohne Rückfrage zu starten.

Während der KI-Steuerung bleiben kleine Mausbewegungen blockiert, ohne das aktuelle
Tool anzuhalten. Die Mausübernahme summiert die Länge jeder relativen Raw-Input-Bewegung,
einschließlich Hin- und Herbewegungen, bis standardmäßig 500 Geräteeinheiten erreicht sind.
Eine Pause von 0,5 Sekunden ohne Bewegung beginnt ein neues Segment; auch ein Gerätewechsel oder
der Beginn eines neuen Steuerungszeitraums setzt die Summe zurück. Setzen Sie `control.mouse_takeover_units`
in der TOML-Datei, um den Schwellenwert zu ändern (40–2000), und starten Sie dann den Server neu. Dies sind Geräteeinheiten,
keine Bildschirmpixel. Geräte, die keine identifizierbaren relativen Raw-Input-Daten
liefern, darunter manche Touchpads und Remoteeingabegeräte, müssen zur Übernahme
`Ctrl+Alt+Shift+Backspace` verwenden. Die ältere Einstellung `mouse_takeover_pixels`
wird aus Kompatibilitätsgründen weiterhin akzeptiert, wirkt sich aber nicht mehr auf die Übernahme aus.

### Gate-Richtlinien für den Desktop

| Richtlinie | Vorgänge, die den Besitz des Desktops erfordern |
|---|---|
| `relaxed` (A, Standard) | Direkte Eingabe: Click, Type, Scroll, Move, Shortcut, MultiSelect, MultiEdit; App `switch` und `resize`. |
| `balanced` (B) | Alles aus A, dazu PowerShell, Notification, App `launch`/`launch_executable`, Process `kill` und Clipboard `set`. |
| `strict` (C) | Alle Tools außer ControlStatus, entsprechend dem bisherigen Gate-Verhalten. |

FileSystem, Registry, Snapshot, Screenshot, Scrape, Wait, WaitFor, DisplayInventory, Process `list` und Clipboard `get` umgehen in A und B die Besitzprüfung. Diese Einstufung
betrifft Störungen am Desktop, nicht Berechtigungen oder Datensicherheit. PowerShell kann weiterhin
die UI bedienen, und Datei- bzw. Registrierungsvorgänge können andere Nebenwirkungen haben.

Aufrufe ohne Gate erwerben weder die Desktop-Lease noch aktivieren sie deren Anzeige,
und sie warten nicht auf deren Toolsperre. Bestehende Ressourcenbeschränkungen gelten weiterhin: Vorgänge
der UI-Automatisierung teilen sich einen eigenen Worker, sodass ein langes WaitFor andere UIA-Arbeit verzögern kann.
Das separate Aufblitzen bei Screenshots bleibt unverändert. `--no-control` behält die bisherige
Serialisierung aller Tools bei und setzt die Besitzprüfungen der Richtlinie außer Kraft.

Im Modus relaxed sollten Agents Arbeit im Hintergrund bevorzugen und bekannte Störungen am Desktop
mit dem Benutzer abstimmen. Holen Sie eine Erlaubnis ein, bevor Sie wissentlich einen Prozess des Benutzers
stören oder den Fokus übernehmen, und verwenden Sie dabei eine bereits erteilte Autorisierung wieder. Dies sind Richtlinien für die Toolverwendung,
keine vom Server erzwungene Genehmigung und keine Nachverfolgung des Prozessbesitzes. Clipboard verwendet weiterhin
die echte Windows-Zwischenablage; es wird keine virtuelle Zwischenablage eingeführt.

Für Mitwirkende: Die Toolkategorien und die wenigen modusspezifischen Ausnahmen liegen in
`src/windows_mcp/tools/control_policy.py`. Aktualisieren Sie diese Tabelle, wenn Sie Tools oder Modi hinzufügen;
Tests zur Registrierungsabdeckung erkennen Auslassungen. Unbekannte Erweiterungen verwenden
vorsichtshalber das Gate. Halten Sie Richtlinienentscheidungen aus den einzelnen Toolimplementierungen heraus.

### Fehler bei der Cursorpositionierung

Wenn Windows `SetCursorPos` ablehnt, geben Eingabetools einen Fehler zurück, statt
Erfolg zu melden oder mit einem Klick oder einer Texteingabe an der falschen Stelle fortzufahren. Prüfen Sie, ob
der Server auf den aktiven Eingabedesktop zugreifen kann und ob die Zielanwendung
mit höheren Rechten ausgeführt wird. Der Fehler enthält den Windows-Fehlercode, sofern
verfügbar; manche Fehler liefern keinen erweiterten Fehlercode. Diese Prüfungen sind Vorschläge zur Diagnose,
keine Feststellung der Ursache. Windows-MCP erhöht seine eigenen Rechte nicht.

### `auth`-Hilfsbefehl

Erzeugen Sie einen Authentifizierungsschlüssel und speichern Sie eine funktionsfähige Konfiguration in `~/.windows-mcp/config.toml`:

```shell
windows-mcp auth
```

Erzeugen Sie die Authentifizierung samt selbstsigniertem TLS-Zertifikat:

```shell
windows-mcp auth --transport streamable-http --host 0.0.0.0 --port 8000 --with-tls
```

Dieser Befehl schreibt den Authentifizierungsschlüssel in die Konfigurationsdatei, kann `cert.pem` und `key.pem` erzeugen und gibt eine Beispielkonfiguration für den MCP-Client für den gewählten Transport aus.

### SSRF-Schutz
Das Tool `Scrape` blockiert: private IP-Adressen, Loopback, Link-Local-Adressen, Anmeldeinformationen in URLs und Nicht-HTTP-Schemas.

---

<a name="-environment-variables"></a>

## ⚙️ Umgebungsvariablen

Sofern nicht anders angegeben, sind alle Variablen optional. Legen Sie sie über den Schlüssel `env` in `claude_desktop_config.json` (oder der entsprechenden Konfiguration Ihres MCP-Clients) fest.

### Screenshot und Snapshot

| Variable | Standardwert | Beschreibung |
|---|---|---|
| `WINDOWS_MCP_SCREENSHOT_SCALE` | `1.0` | Skalierungsfaktor, der vor der Codierung auf Screenshots angewendet wird. Akzeptiert eine Gleitkommazahl im Bereich `0.1`–`1.0`. Bilder werden außerdem standardmäßig auf 1920x1080 begrenzt (siehe `WINDOWS_MCP_MAX_IMAGE_SIZE`), und es gilt der kleinere der beiden Faktoren: Eine Vollbildaufnahme einer 3840x2160-Anzeige wird bei jedem Wert von `0.5` bis `1.0` mit 1920x1080 zurückgegeben (2560x1440: bei jedem Wert von `0.75` bis `1.0`), sodass nur niedrigere Werte sie verkleinern, z. B. ergibt `0.25` bei 4K 960x540. Eine `region` von 1160x140 wird bei `0.75` mit 870x105 zurückgegeben. Verringern Sie den Wert, wenn Screenshots das Limit von 1 MB für Toolergebnisse in Claude Desktop weiterhin überschreiten. Wenn die Obergrenze einen von Ihnen gesetzten Wert verringert, wird einmalig eine Warnung protokolliert. |
| `WINDOWS_MCP_MAX_IMAGE_SIZE` | `1920x1080` | Größtes Bild, das Screenshot und Snapshot zurückgeben, als `WIDTHxHEIGHT` (zum Beispiel `3840x2160`). Eine größere Aufnahme wird passend verkleinert, und es gilt der kleinere Wert aus diesem Faktor und `WINDOWS_MCP_SCREENSHOT_SCALE`. Setzen Sie `none` (oder `off`, `0`), um die Obergrenze aufzuheben, sodass eine 4K-Anzeige mit `WINDOWS_MCP_SCREENSHOT_SCALE=1.0` im Verhältnis 1:1 aufgenommen werden kann. Ein 4K-PNG in voller Größe kann das Limit von 1 MB für Toolergebnisse in Claude Desktop überschreiten. Ein ungültiger Wert wird protokolliert, und der Standardwert wird verwendet. |
| `WINDOWS_MCP_SCREENSHOT_BACKEND` | `auto` | Back-End für die Screenshotaufnahme. Zulässige Werte: `auto` (versucht der Reihe nach dxcam → mss → pillow), `dxcam`, `mss`, `pillow`. Verwenden Sie `mss` oder `pillow`, wenn `dxcam` nicht verfügbar ist oder auf Ihrer GPU Probleme verursacht. |
| `WINDOWS_MCP_DXCAM_IDLE_SECONDS` | `30` | Sekunden, die das Back-End `dxcam` die Aufnahmekamera einer Anzeige und ihr letztes Bild (6–25 MB pro Anzeige) nach dem letzten Screenshot dieser Anzeige behält. Direkt aufeinanderfolgende Screenshots innerhalb dieses Zeitfensters verwenden die Kamera wieder; danach werden beide freigegeben, und die nächste Aufnahme kostet einmalig ca. 0,1 s Einrichtungszeit. Ist die Variable nicht gesetzt oder leer, wird ohne Meldung der Standardwert verwendet. Eine Nicht-Zahl, `nan`/`inf` oder ein Wert `<= 0` protokolliert eine Warnung und verwendet den Standardwert. Ein Wert über dem Maximum des Plattformtimers (etwa 49,7 Tage) wird mit einer Warnung auf dieses Maximum begrenzt. Wird einmal beim Start gelesen. |
| `WINDOWS_MCP_PROFILE_SNAPSHOT` | _(disabled)_ | Setzen Sie den Wert auf `1`, `true`, `yes` oder `on`, um Zeitprotokolle pro Phase für Screenshot-/Snapshot-Aufrufe auszugeben. Nützlich zur Diagnose langsamer Aufnahmen. |
| `WINDOWS_MCP_DISABLE_FLASH` | _(disabled)_ | Setzen Sie den Wert auf `1`, `true`, `yes` oder `on`, um den orangeroten leuchtenden Rahmen zu unterdrücken, der nach jedem Screenshot kurz den aufgenommenen Bereich hervorhebt. Das Aufblitzen wird *nach* der Aufnahme in einem transparenten, immer im Vordergrund liegenden Fenster gezeichnet, sodass es nie im aufgenommenen Bild erscheint. |
| `WINDOWS_MCP_MERGE_WORD_NODES` | für Chromium/Electron an | Führt benachbarte `Word`-Blätter in derselben Textzeile zu einem Knoten zusammen. Für Chromium- und Electron-Fenster ist das standardmäßig aktiv, erkannt an einem Top-Level-Klassennamen, der mit `Chrome_WidgetWin` beginnt oder `Chrome_RenderWidgetHostHWND` lautet (Chrome, Edge, VS Code, Cursor, Slack, Discord und ähnliche Apps). Diese Apps können ein Wort pro Glyphe melden (jedes CJK-Zeichen wird zu einem eigenen Knoten), was die Ausgabe von `Snapshot` dominieren kann; das Zusammenführen behält einen anklickbaren Knoten pro Textabschnitt. Andere Apps, darunter Firefox und Notepad, bleiben aus, damit einzelne Wörter weiter anklickbar sind. `1`, `true`, `yes` oder `on` führt in jedem Fenster zusammen, `0`, `false`, `no` oder `off` lässt jedes Wort getrennt. Ein nicht gesetzter, leerer oder unerkannter Wert behält diese Vorgabe. |

### Prozesse von der UI Automation-Durchquerung ausschließen

| Variable | Standardwert | Beschreibung |
|---|---|---|
| `WINDOWS_MCP_EXCLUDE_PROCESSES` | _(none)_ | Durch Kommas getrennte Basisnamen von Prozessen, deren Fenster von den UI Automation-Fenstermetadaten und der Strukturdurchquerung ausgeschlossen werden, z. B. `Code.exe,Cursor.exe`. Der Abgleich erfolgt ohne Beachtung der Groß-/Kleinschreibung und exakt – ohne Platzhalter oder reguläre Ausdrücke. Ist die Variable nicht gesetzt oder leer, bleibt das aktuelle Verhalten erhalten. |

Manche Anwendungen stellen Barrierefreiheitsstrukturen bereit, die während der UI Automation-Durchquerung langsam werden oder nicht mehr reagieren können. `Snapshot` und `WaitFor` durchqueren unter Umständen das aktive Fenster und andere für die Strukturaufnahme ausgewählte Fensterhandles der obersten Ebene, sodass ein einziger fehlerhafter Barrierefreiheitsanbieter die Aufnahme blockieren kann.

Legen Sie Folgendes fest:

```text
WINDOWS_MCP_EXCLUDE_PROCESSES=Code.exe,Cursor.exe
```

Prozessnamen sind durch Kommas getrennte Basisnamen ausführbarer Dateien. Sie werden nach dem Entfernen umgebender Leerzeichen ohne Beachtung der Groß-/Kleinschreibung abgeglichen; leere Einträge werden ignoriert, und Duplikate sind unschädlich.

Ein Fenster wird ausgeschlossen, *bevor* ein UI Automation-Aufruf dafür erfolgt, sodass sein Barrierefreiheitsanbieter während der Snapshot-Erfassung nie aufgerufen wird. Ausgeschlossene Fenster werden sowohl in der Fensterliste und den Metadaten des aktiven Fensters als auch in der Barrierefreiheitsstruktur weggelassen und nicht als fehlgeschlagene Aufnahmen gemeldet. Gehört das Vordergrundfenster zu einem ausgeschlossenen Prozess, wird kein aktives Fenster gemeldet. Lässt sich der besitzende Prozess eines Fensters nicht ermitteln, wird das Fenster wie gewohnt abgefragt und durchquert.

Dies ist ein Ausschlussmechanismus – eine Abhilfe, keine vollständige Lösung für jede Form von [#383](https://github.com/CursorTouch/Windows-MCP/issues/383). Es werden nur die von Ihnen genannten Prozesse übersprungen; ein fehlerhaftes Fenster, das Sie nicht aufgeführt haben, kann eine Aufnahme weiterhin blockieren.

### Timeouts für UI Automation

| Variable | Standardwert | Beschreibung |
|---|---|---|
| `WINDOWS_MCP_UIA_CONNECTION_TIMEOUT_MS` | `2000` | Millisekunden, die UI Automation auf die Verbindung zum Barrierefreiheitsanbieter eines Fensters wartet, bevor dieses Fenster als fehlgeschlagen gilt. Positive Ganzzahl; jeder andere Wert führt zum Standardwert. |
| `WINDOWS_MCP_UIA_TRANSACTION_TIMEOUT_MS` | `5000` | Millisekunden, die ein einzelner UI Automation-Aufruf an einen Anbieter dauern darf, bevor er fehlschlägt. Positive Ganzzahl; jeder andere Wert führt zum Standardwert. |

Wenn ein Fenster nicht mehr auf UI Automation antwortet (sein UI-Thread ist ausgelastet, verklemmt oder startet noch), überspringen `Snapshot`, `WaitFor` und andere Tools für die UI-Struktur dieses Fenster jetzt nach einem Timeout. Das Fenster wird als fehlgeschlagene Aufnahme gemeldet, und der Rest des Desktops wird dennoch zurückgegeben. Früher wartete der Aufruf, bis sich das Fenster erholt hatte, und jeder spätere Toolaufruf reihte sich dahinter ein. Erhöhen Sie diese Werte nur, wenn eine Anwendung für einen einzelnen Barrierefreiheitsaufruf berechtigterweise länger braucht. Um eine Anwendung gar nicht mehr zu durchqueren, verwenden Sie `WINDOWS_MCP_EXCLUDE_PROCESSES`.

### Einstellungen der Desktopsteuerung

Wenn ein physisches Loslassereignis einer Taste oder Maustaste verpasst wird, prüft die Eingabeüberwachung nach der konfigurierten
Leerlaufwartezeit auf verbliebene gedrückte Tasten. Fünf aufeinanderfolgende Stichproben, in denen alles losgelassen ist, im Abstand von
mindestens 100 ms, löschen die veralteten Einträge. Neue physische Eingaben oder eine als gedrückt gemeldete
Taste bzw. Maustaste setzen die Bestätigung zurück. Dies erfolgt nach bestem Bemühen: Ein Ergebnis von null aus `GetAsyncKeyState`
gilt als losgelassen, auch wenn Windows den Zustand nicht liefern kann; wiederholte
Stichproben filtern vorübergehende Werte, können aber dauerhafte Abfragefehler nicht unterscheiden.

| Variable | Standardwert | Beschreibung |
|---|---|---|
| `WINDOWS_MCP_CONTROL` | `true` | Aktiviert die Koordinierung der Desktopsteuerung. Setzen Sie den Wert auf `false`, um sie zu deaktivieren. Entspricht `--control/--no-control`; Neustart erforderlich. |
| `WINDOWS_MCP_CONTROL_POLICY` | `relaxed` | Gate-Richtlinie: `relaxed`, `balanced` oder `strict`. Entspricht `--control-policy`; Neustart erforderlich. |
| `WINDOWS_MCP_CONTROL_IDLE_TIMEOUT` | `10.0` | Endliche positive Leerlaufwartezeit in Sekunden. Entspricht `--control-idle-timeout`; Neustart erforderlich. |

### Sicherheit

| Variable | Standardwert | Beschreibung |
|---|---|---|
| `WINDOWS_MCP_AUTH_KEY` | _(none)_ | Bearer-Token, das bei allen HTTP-Anforderungen erforderlich ist. Alternative zum CLI-Flag `--auth-key`. |
| `WINDOWS_MCP_IP_ALLOWLIST` | _(none)_ | Durch Kommas getrennte Liste zulässiger Client-IP-Adressen oder CIDR-Bereiche (z. B. `203.0.113.0/24,198.51.100.5`). Alternative zum CLI-Flag `--ip-allowlist`. |
| `WINDOWS_MCP_CORS_ORIGINS` | _(none)_ | Durch Kommas getrennte Liste von Ursprüngen, die ursprungsübergreifende Browseranforderungen senden dürfen (z. B. `https://my-client.example.com`). Ist die Variable nicht gesetzt, werden keine CORS-Header ausgegeben. Alternative zum CLI-Flag `--cors-origins`. |
| `WINDOWS_MCP_TOOLS` | _(all enabled)_ | Durch Kommas getrennte explizite Liste der zu aktivierenden Tools (z. B. `Screenshot,Click,Snapshot`). Alternative zum CLI-Flag `--tools`. |
| `WINDOWS_MCP_EXCLUDE_TOOLS` | _(none)_ | Durch Kommas getrennte Liste der zu deaktivierenden Tools (z. B. `PowerShell,Registry`). Alternative zum CLI-Flag `--exclude-tools`. |
| `WINDOWS_MCP_SSL_CERTFILE` | _(none)_ | Pfad zur TLS-Zertifikatdatei (.pem) für HTTPS. Muss zusammen mit `WINDOWS_MCP_SSL_KEYFILE` angegeben werden. |
| `WINDOWS_MCP_SSL_KEYFILE` | _(none)_ | Pfad zur Datei mit dem privaten TLS-Schlüssel (.pem) für HTTPS. Muss zusammen mit `WINDOWS_MCP_SSL_CERTFILE` angegeben werden. |
| `WINDOWS_MCP_OAUTH_CLIENT_ID` | _(none)_ | OAuth-Client-ID für HTTP-Transporte. Muss zusammen mit `WINDOWS_MCP_OAUTH_CLIENT_SECRET` angegeben werden. |
| `WINDOWS_MCP_OAUTH_CLIENT_SECRET` | _(none)_ | Geheimer OAuth-Clientschlüssel für HTTP-Transporte. Muss zusammen mit `WINDOWS_MCP_OAUTH_CLIENT_ID` angegeben werden. |
| `WINDOWS_MCP_STATELESS_HTTP` | `false` | Setzen Sie den Wert auf `1`, `true`, `yes` oder `on`, um `streamable-http` ohne Verbindungszustand über `Mcp-Session-Id` auszuführen. Nützlich für erneute Verbindungen nach Neustarts und für horizontal skalierte Bereitstellungen. |

### Telemetrie

| Variable | Standardwert | Beschreibung |
|---|---|---|
| `ANONYMIZED_TELEMETRY` | `true` | Setzen Sie den Wert auf `false`, um die anonyme Nutzungstelemetrie zu deaktivieren. Unabhängig von dieser Einstellung werden niemals personenbezogene Daten, Toolargumente oder Ausgaben erfasst. |
| `POSTHOG_API_KEY` | Project default | Überschreibt den PostHog-Projektschreibschlüssel, der für die anonyme Telemetrie verwendet wird. Setzen Sie eine leere Zeichenfolge, um die Initialisierung des PostHog-Clients zu überspringen. |
| `POSTHOG_HOST` | `https://us.i.posthog.com` | Überschreibt den PostHog-Host für die anonyme Telemetrie, etwa für eine selbst gehostete PostHog-Bereitstellung. |

### Debuggen

| Variable | Standardwert | Beschreibung |
|---|---|---|
| `WINDOWS_MCP_DEBUG` | `false` | Setzen Sie den Wert auf `1`, `true`, `yes` oder `on`, um den Debugmodus zu aktivieren, der die Protokollebene für ausführliche Ausgaben auf DEBUG setzt. Auch als CLI-Flag `--debug` verfügbar. |

### Sprache

| Variable | Standardwert | Beschreibung |
|---|---|---|
| `WINDOWS_MCP_LANGUAGE` | `en` | Sprache der Toolbeschreibungen, Serveranweisungen und Bildschirmhinweise: `en` behält Englisch bei, `auto` folgt der Windows-Anzeigesprache, oder ein Tag wie `zh-CN`. Fehlende Übersetzungen fallen auf Englisch zurück. Überschreibt `[server] language` in `config.toml`; `--language` überschreibt die Variable, und ein leerer Wert gilt als nicht gesetzt. Neustart erforderlich. |

### WatchDog

| Variable | Standardwert | Beschreibung |
|---|---|---|
| `WINDOWS_MCP_WATCHDOG` | `false` | Setzen Sie den Wert auf `on`, `1`, `true`, `yes` oder `enabled` (Groß-/Kleinschreibung wird nicht beachtet), um den UIA-Fokus-Watchdog auszuführen. Er ist standardmäßig deaktiviert, da seine einzige verbliebene Wirkung die Debugprotokollierung von Fokuswechseln ist, während er einen Hintergrundthread kostet. Wenn er aktiviert ist, fragt er alle 0,25 s in einem eigenen STA-Thread `IUIAutomation.GetFocusedElement()` ab und benachrichtigt den Tree-Dienst nur, wenn sich die RuntimeId des fokussierten Elements ändert. Nach 5 aufeinanderfolgenden COMErrors baut er den UIA-Client mit exponentiellem Backoff neu auf. `PumpEvents` läuft nur, solange ein Struktur- oder Eigenschaftshandler registriert ist; der Fokuspfad im Produktivbetrieb registriert keinen. Die Barrierefreiheitsstruktur wird in jedem Fall bei jedem Toolaufruf bei Bedarf erstellt, sodass das Verhalten der Tools nicht beeinflusst wird. |

**Beispiel für `claude_desktop_config.json`:**

Lokal (ohne Sicherheitsmaßnahmen):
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

Remote (mit Authentifizierung + IP-Zulassungsliste + TLS):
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

## 🔨MCP-Tools

Der MCP-Client kann über die folgenden Tools mit Windows interagieren:

- `Click`: Klickt an den angegebenen Koordinaten auf den Bildschirm.
- `Type`: Gibt Text in ein Element ein (löscht optional vorhandenen Text).
- `Scroll`: Scrollt vertikal oder horizontal im Fenster oder in bestimmten Bereichen.
- `Move`: Bewegt den Mauszeiger zu Koordinaten oder zieht dorthin (mit drag=True). Für ein deterministisches
  Ziehen setzen Sie `from_loc=[x, y]` mit `drag=True`, um an einem expliziten Startpunkt zu drücken und
  in einem einzigen Toolaufruf an `loc` loszulassen. Die optionale `duration` fügt eine begrenzte
  Zwischenbewegung hinzu. Ziehen wird auf XAML-Shelloberflächen wie Kacheln im Startmenü und
  an die Taskleiste angehefteten Schaltflächen nicht unterstützt: Sie ignorieren synthetisierte Mauseingaben, sodass das Ziehen
  ohne Meldung nichts bewirkt, während der Aufruf dennoch erfolgreich ist. Verwenden Sie stattdessen deren Kontextmenübefehle (`Move to front`,
  `Move left`, `Move right` bei Kacheln im Startmenü).
- `Shortcut`: Drückt Tastenkombinationen (`Ctrl+c`, `Alt+Tab` usw.).
- `Wait`: Hält für eine festgelegte Dauer an.
- `WaitFor`: Wartet, bis Text, ein aktives Fenster, ein Element oder ein fokussiertes Element erscheint, indem der UI-Zustand innerhalb eines einzigen Toolaufrufs abgefragt wird.
- `ControlStatus`: Liest den Besitzer der Desktopsteuerung und die verbleibende Wartezeit auf Benutzerinaktivität; `release=true` beendet die KI-Steuerung. Das Tool bleibt verfügbar, wenn eine Übernahme durch den Benutzer neue Toolaufrufe blockiert. Die KI-Steuerung hat kein Zeitlimit: Sobald ein Aufruf mit Gate den Desktop übernimmt, bleibt er zwischen Aufrufen bei der KI, bis der Agent ihn freigibt, der Benutzer übernimmt oder der Server beendet wird. `idle_timeout_seconds` ist eine andere Einstellung: Nachdem der Benutzer den Desktop zurückgenommen hat, darf die KI ihn erst wieder übernehmen, wenn der Benutzer so lange inaktiv war; `wait_seconds` ist die verbleibende Zeit. Die Steuerungseinstellungen werden beim Serverstart gelesen und können zur Laufzeit nicht geändert werden; legen Sie sie wie unter [Desktopsteuerung](#desktop-control) beschrieben fest und starten Sie dann den Server neu. Während der KI-Steuerung zeigen ein sichtbarer Rand und ein mit `AI` gekennzeichnetes Leuchten am Cursor den Besitz an, und jeder Klick der KI zeigt am Klickpunkt kurz einen sich ausdehnenden Ring; eine deutliche Bewegung der physischen Maus oder das Drücken von `Ctrl+Alt+Shift+Backspace` gibt die Steuerung an den Benutzer zurück, bis `idle_timeout_seconds` (standardmäßig 10) lang keine Aktivität erfolgt. Während der Screenshotaufnahme wird die Anzeige vorübergehend ausgeblendet, und physische Eingaben werden freigegeben; jede physische Eingabe in diesem Zeitraum hat Vorrang vor der KI-Steuerung, wobei `ControlStatus` kurzzeitig noch `ai` melden kann, bis dieses Ereignis verarbeitet ist. Schrittweise Desktopeingaben stoppen am nächsten Prüfpunkt, ein bereits laufender externer Befehl (zum Beispiel `PowerShell` oder ein Start über `App`) kann nach der Übernahme jedoch weiterlaufen; dieses Steuerungs-Gate bricht keine Prozesse ab und macht abgeschlossene Nebenwirkungen nicht rückgängig. Wird ein Hookfehler erkannt, werden eingeschleuste Tasten und Maustasten asynchron losgelassen, sodass sich physische Eingaben kurzzeitig mit einer noch gedrückten Taste oder Maustaste der KI überschneiden können. Windows kann außerdem einen Low-Level-Hook ohne Benachrichtigung dieses Prozesses entfernen; das regelmäßige Ersetzen des Hooks verkleinert dieses unentdeckte Zeitfenster, beseitigt es aber nicht. Die Übernahme durch den Benutzer erfolgt daher nach bestem Bemühen und ist weder eine Sicherheitsgrenze noch eine Garantie für exklusive Steuerung.
  Sitzungslose Clients nach MCP 2026-07-28 können keine unaufgefordert gesendeten Protokolle zum Steuerungszustand empfangen; sie sollten `ControlStatus` abfragen, wenn sie den aktuellen Besitzer benötigen.
- `DisplayInventory`: Liest das Anzeigelayout, die Arbeitsbereiche, die effektive DPI und Skalierungsmetadaten.
- `Screenshot`: Schnelle, screenshotbasierte Desktopaufnahme mit Cursorposition, aktiven/geöffneten Fenstern und einem Bild. Überspringt aus Geschwindigkeitsgründen die Extraktion der UI-Struktur und sollte der standardmäßige erste Aufruf sein, wenn Sie hauptsächlich visuellen Kontext benötigen. Unterstützt `display=[0]` oder `display=[0,1]` mit nullbasierten Indizes aktiver Windows-Anzeigen sowie `region=[left, top, right, bottom]` (Pixelkoordinaten des virtuellen Desktops), um statt des gesamten Bildschirms nur dieses Rechteck aufzunehmen – das spart Tokens, wenn Sie bereits wissen, welcher Bereich relevant ist. `region` hat Vorrang vor `display`, wenn beide angegeben sind; ein ungültiger oder außerhalb der Grenzen liegender Bereich löst einen Fehler aus. Nach der Aufnahme wird als visuelle Bestätigung kurz ein orangeroter leuchtender Rahmen innerhalb des aufgenommenen Bereichs gezeichnet (setzen Sie `WINDOWS_MCP_DISABLE_FLASH=1`, um dies zu deaktivieren).
- `Snapshot`: Vollständige Aufnahme des Desktopzustands für Arbeitsabläufe, die IDs interaktiver Elemente, scrollbare Bereiche oder die Browserextraktion mit `use_dom=True` benötigen. Unterstützt `use_vision=True` zum Einschließen von Screenshots, `display=[0]` oder `display=[0,1]` mit nullbasierten Indizes aktiver Windows-Anzeigen sowie `region=[left, top, right, bottom]` (Pixelkoordinaten des virtuellen Desktops), um statt des gesamten Bildschirms nur dieses Rechteck zu untersuchen; `region` hat Vorrang vor `display`, wenn beide angegeben sind, und ein ungültiger oder außerhalb der Grenzen liegender Bereich löst einen Fehler aus.
- `App`: Startet eine Anwendung über ihren Namen im Startmenü oder strikt über den Pfad einer ausführbaren Datei mit getrennten argv und optionalem cwd; ändert die Größe von Fenstern, verschiebt sie und wechselt zwischen ihnen.
- `PowerShell`: Führt PowerShell-Befehle aus.
- `FileSystem`: Liest, schreibt, kopiert, verschiebt, löscht, listet, durchsucht und untersucht Dateien und Verzeichnisse.
- `Scrape`: Liest die gesamte Webseite aus, um Informationen zu gewinnen.
  Ein Lesevorgang liefert höchstens `max_output` Zeichen (standardmäßig 40.000; 0 schaltet die Grenze ab) und nennt den Zeilen-Offset, der ihn fortsetzt; mit `offset`/`limit` kann man eine größere Datei seitenweise lesen.
- `MultiSelect`: Wählt mehrere Elemente (Dateien, Ordner, Kontrollkästchen) aus, optional mit gedrückter Strg-Taste. Löst Labels gesammelt in Koordinaten auf, wenn Labels angegeben werden.
- `MultiEdit`: Gibt Text in mehrere Eingabefelder an den angegebenen Koordinaten ein. Löst Labels gesammelt in Koordinaten auf, wenn Labels angegeben werden.
- `Clipboard`: Liest oder setzt den Inhalt der Windows-Zwischenablage.
- `Process`: Listet laufende Prozesse auf oder beendet sie anhand von PID oder Name.
- `Notification`: Sendet eine Windows-Popupbenachrichtigung mit `title` und `message` sowie einer optionalen `app_id` (Windows-AppUserModelID), um sie einer anderen App zuzuordnen. Siehe unten.
- `Registry`: Liest, schreibt, löscht oder listet Werte und Schlüssel der Windows-Registrierung.

### Popupbenachrichtigungen

`Notification` benötigt nur `title` und `message`:

```json
{
  "name": "Notification",
  "arguments": {
    "title": "Windows-MCP",
    "message": "Task complete"
  }
}
```

Windows zeigt eine Popupbenachrichtigung eines Desktopprogramms nur unter einer registrierten AppUserModelID an,
etwa der AppID einer App im Startmenü. Ohne `app_id` (oder mit einer leeren) wird die Benachrichtigung als
Windows PowerShell gesendet, deren Startmenüverknüpfung mit Windows 10 und 11 ausgeliefert wird: `{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe`.
Windows PowerShell ist auch das Programm, das die Benachrichtigung sendet, und der Server registriert
nichts. Wenn Benachrichtigungen von Windows PowerShell in den Windows-Einstellungen deaktiviert sind,
übergeben Sie eine andere `app_id`.

Um die Benachrichtigung einer anderen App zuzuordnen, übergeben Sie deren AppUserModelID in `app_id`. Um
die IDs auf dem Zielcomputer zu ermitteln, führen Sie Folgendes in PowerShell (oder über das Tool `PowerShell`) aus:

```powershell
Get-StartApps | Select-Object Name, AppID
```

Verwenden Sie den Wert `AppID`, nicht den Anzeigenamen der App. Wenn die Liste zum Beispiel
`Microsoft.Windows.Explorer` enthält, lautet ein MCP-Toolaufruf:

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


## 🤝 Kontakt
Bleiben Sie auf dem Laufenden und treten Sie unserer Community bei:

- 📢 Folgen Sie uns auf [X](https://x.com/CursorTouch) für die neuesten Nachrichten und Updates

- 💬 Treten Sie unserer [Discord-Community](https://discord.com/invite/Aue9Yj2VzS) bei

## Star-Verlauf

[![Star History Chart](https://star-history.dera.page/svg?repos=CursorTouch/Windows-MCP&type=Date)](https://star-history.dera.page/#CursorTouch/Windows-MCP&Date)

## 🛠️ Maintainer

- [@Jeomon](https://github.com/Jeomon) — Ersteller
- [@tanishqbaweja](https://github.com/tanishqbaweja) — Maintainer
- [@CJstate](https://github.com/CJstate) — Maintainer
- [@thirawat27](https://github.com/thirawat27) — Maintainer

## 👥 Mitwirkende

Vielen Dank an alle großartigen Menschen, die zu Windows-MCP beigetragen haben! 🎉

<a href="https://github.com/CursorTouch/Windows-MCP/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=CursorTouch/Windows-MCP" />
</a>

Wir schätzen jeden Beitrag, ob Code, Dokumentation, Fehlerberichte oder Funktionsvorschläge. Möchten Sie beitragen? Lesen Sie unsere [Richtlinien für Beiträge](CONTRIBUTING.md)!

## 🔒 Sicherheit

**Wichtig**: Windows-MCP arbeitet mit vollem Systemzugriff und kann nicht rückgängig zu machende Vorgänge ausführen. Lesen Sie vor der Bereitstellung bitte unsere umfassenden Sicherheitsrichtlinien.

Ausführliche Sicherheitsinformationen, darunter:
- Risikobewertungen für einzelne Tools
- Empfehlungen zur Bereitstellung
- Verfahren zum Melden von Sicherheitslücken
- Richtlinien zu Compliance und Überwachung

finden Sie in unserer [Sicherheitsrichtlinie](SECURITY.md).

## 📊 Telemetrie

Windows-MCP erfasst Nutzungsdaten, um den MCP-Server zu verbessern. Es werden keine personenbezogenen Daten, keine Toolargumente und keine Ausgaben erfasst.

Um die Telemetrie zu deaktivieren, setzen Sie `ANONYMIZED_TELEMETRY` in der Konfiguration Ihres MCP-Clients auf `false`:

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

Die vollständige Liste der konfigurierbaren Optionen finden Sie im Abschnitt [Umgebungsvariablen](#-environment-variables).

Ausführliche Informationen dazu, welche Daten erfasst werden und wie sie verarbeitet werden, finden Sie im Abschnitt [Telemetrie und Datenschutz](SECURITY.md#telemetry-and-data-privacy) unserer Sicherheitsrichtlinie.

## 📝 Einschränkungen

- Das Auswählen bestimmter Textabschnitte in einem Absatz, da der MCP-Server auf die Barrierefreiheitsstruktur (a11y tree) angewiesen ist. (⌛ In Arbeit.)
- `Type-Tool` ist zum Eingeben von Text gedacht, nicht zum Programmieren in einer IDE, da es ein Programm als Ganzes in eine Datei eingibt. (⌛ In Arbeit.)
- Dieser MCP-Server kann nicht zum Spielen von Videospielen verwendet werden 🎮.

## 🪪 Lizenz

Dieses Projekt steht unter der MIT-Lizenz – Einzelheiten finden Sie in der Datei [LICENSE](LICENSE.md).

## 🙏 Danksagungen

Ein großes Dankeschön an die Maintainer und Mitwirkenden dieser Bibliotheken für ihre hervorragende Arbeit und ihren Open-Source-Geist.

## 🤝Mitwirken

Beiträge sind willkommen! Anweisungen zur Einrichtung und Richtlinien für die Entwicklung finden Sie unter [CONTRIBUTING](CONTRIBUTING.md).

Mit ❤️ erstellt von [CursorTouch](https://github.com/CursorTouch)

## Zitieren

```bibtex
@software{
  author       = {Jeomon George},
  title        = {Windows-MCP: Lightweight open-source project for integrating LLM agents with Windows},
  year         = {2024},
  publisher    = {GitHub},
  url={https://github.com/CursorTouch/Windows-MCP}
}
```
