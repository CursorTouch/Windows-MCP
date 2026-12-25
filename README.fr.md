<div align="center">
  <h1>🪟 Windows-MCP</h1>

  <p>
    <a href="README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.ja.md">日本語</a> | <a href="README.ko.md">한국어</a> | <a href="README.es.md">Español</a> | <a href="README.pt-BR.md">Português (Brasil)</a> | <a href="README.de.md">Deutsch</a> | Français | <a href="README.ru.md">Русский</a> | <a href="README.ar.md">العربية</a> | <a href="README.th.md">ไทย</a>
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

> Ce document est une traduction de [README.md](README.md). En cas de divergence, c'est le README anglais qui fait foi et qui est à jour.

**Windows-MCP** est un projet open source léger qui intègre les agents IA au système d'exploitation Windows. En tant que serveur MCP, il fait le lien entre les LLM et le système d'exploitation Windows, ce qui permet aux agents d'effectuer des tâches telles que **la navigation dans les fichiers, le contrôle des applications, l'interaction avec l'interface utilisateur, les tests d'assurance qualité,** et bien plus.

mcp-name: io.github.CursorTouch/Windows-MCP

## Nouveautés
- Windows-MCP a atteint `2M+ Users` dans les [extensions Claude Desktop](https://claude.ai/directory). 
- Essayez [🪟Windows-Use](https://pypi.org/project/windows-use/), un agent construit avec Windows-MCP.
- Windows-MCP est désormais disponible sur [PyPI](https://pypi.org/project/windows-mcp/) (et prend donc en charge `uvx windows-mcp`)
- Windows-MCP a été ajouté au [MCP Registry](https://github.com/modelcontextprotocol/registry)

### Systèmes d'exploitation pris en charge

- Windows 10
- Windows 11

Le package actuel nécessite Python 3.14+, qui [prend en charge Windows 10 et versions ultérieures](https://docs.python.org/3.14/using/windows.html#supported-versions). Les versions antérieures de Windows ne sont pas prises en charge par l'installation actuelle.

## 🎥 Démos

<https://github.com/user-attachments/assets/d0e7ed1d-6189-4de6-838a-5ef8e1cad54e>

<https://github.com/user-attachments/assets/d2b372dc-8d00-4d71-9677-4c64f5987485>

## ✨ Fonctionnalités clés

- **Intégration native à Windows**  
  Interagit nativement avec les éléments d'interface de Windows, ouvre des applications, contrôle les fenêtres, simule les entrées de l'utilisateur, et bien plus.

- **Utilisez n'importe quel LLM (vision facultative)**
   Contrairement à de nombreux outils d'automatisation, Windows-MCP ne repose sur aucune technique classique de vision par ordinateur ni sur des modèles affinés spécifiques ; il fonctionne avec n'importe quel LLM, ce qui réduit la complexité et le temps de configuration.

- **Ensemble d'outils complet pour l'automatisation de l'interface**  
  Comprend des outils pour les opérations de base au clavier et à la souris, et pour capturer l'état des fenêtres et de l'interface.

- **Léger et open source**  
  Dépendances minimales et installation simple, avec l'intégralité du code source disponible sous licence MIT.

- **Personnalisable et extensible**  
  Adaptez ou étendez facilement les outils selon vos besoins d'automatisation ou d'intégration IA.

- **Interaction en temps réel**  
  La latence habituelle entre deux actions (par exemple d'un clic de souris au suivant) est de **0,2 à 0,5 s** ; elle peut varier légèrement selon le nombre d'applications actives, la charge du système et la vitesse d'inférence du LLM.

- **Mode DOM pour l'automatisation du navigateur**  
  Mode spécial `use_dom=True` du State-Tool, qui se concentre exclusivement sur le contenu de la page web en filtrant les éléments d'interface du navigateur, pour une automatisation web plus nette et plus efficace. Prend en charge Chrome, Edge et Firefox (Firefox utilise un repli IAccessible2, car il n'expose pas `RootWebArea` via UIA).

## 🛠️Installation

**Remarque :** la première installation de ce serveur MCP peut prendre une minute ou deux, le temps d'installer les dépendances de `pyproject.toml`. Au premier lancement, le serveur peut dépasser le délai d'attente : ignorez l'erreur et redémarrez-le.

### Prérequis

- Python 3.14+
- UV (gestionnaire de packages) d'Astral, à installer avec `pip install uv` ou `curl -LsSf https://astral.sh/uv/install.sh | sh`
- L'outil `App` reconnaît les noms d'affichage localisés du menu Démarrer ainsi que les noms internes des applications ; il n'est pas nécessaire que Windows soit affiché en anglais.

### Exécution à l'ouverture de session

Lancez directement le serveur lorsque vous en avez besoin :

```shell
uvx windows-mcp serve
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

Installez-le comme tâche d'arrière-plan qui démarre immédiatement et à chaque ouverture de session :

```shell
windows-mcp install

# Or choose the HTTP transport and bind address explicitly
windows-mcp install --transport sse --host 127.0.0.1 --port 8000
```

Cette commande crée une tâche planifiée propre à l'utilisateur, nommée `windows-mcp-server`, ainsi qu'un script wrapper dans
`~/.windows-mcp/start-server.cmd`. Utilisez `windows-mcp uninstall` pour la supprimer. Les journaux sont écrits
dans `~/.windows-mcp/server.log` et `~/.windows-mcp/server.error.log`.

<details>
  <summary>Installation dans Claude Desktop</summary>

  1. Installez [Claude Desktop](https://claude.ai/download).

```shell
npm install -g @anthropic-ai/mcpb
```

  2. Configurez le serveur MCP.

  **Option A : installation depuis PyPI (recommandée)**
  
  Utilisez `uvx` pour exécuter la dernière version directement depuis PyPI.

  Ajoutez ceci à votre `claude_desktop_config.json` :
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

  **Option B : installation depuis les sources**

  1. Clonez le dépôt :
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. Ajoutez ceci à votre `claude_desktop_config.json` :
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
  3. Redémarrez complètement Claude Desktop et vérifiez que le serveur apparaît dans la liste des outils MCP.

  **Claude Desktop MSIX (Windows Store)**

  La version de Claude Desktop empaquetée en MSIX (version du Microsoft Store) virtualise `%APPDATA%`. Cela entraîne deux problèmes principaux :
  1. Le fichier de configuration se trouve dans : `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json` (et non dans `%APPDATA%\Claude\`).
  2. L'installation automatique depuis le « Claude Directory » échoue, car la variable `${__dirname}` est résolue vers un chemin incorrect (non virtualisé).

  **Pour configurer Windows-MCP dans la version Windows Store de Claude :**
  
  Vous devez modifier manuellement le fichier de configuration. Les applications Electron du bac à sable MSIX n'héritent pas du `PATH` système : vous devez donc utiliser le **chemin absolu complet** de `uvx.exe` (ou `uv.exe`).

  **Option A : avec un exécutable préinstallé**

  1. Dans un terminal, exécutez `uv tool install windows-mcp`.
  2. Utilisez l'exécutable généré dans votre configuration :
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

  **Option B : avec uvx**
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

  **Option C : installation depuis les sources**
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

  Remplacez `<user>` par votre nom d'utilisateur Windows. Pour trouver les bons chemins, exécutez `where uvx`, `where windows-mcp` ou `where uv`. Après avoir enregistré la configuration, quittez complètement Claude Desktop (zone de notification → Quit) puis rouvrez-le.

  Pour d'autres conseils de dépannage de l'intégration à Claude Desktop, consultez la [documentation MCP](https://modelcontextprotocol.io/quickstart/server#claude-for-desktop-integration-issues).
</details>

<details>
  <summary>Installation dans Perplexity Desktop</summary>

  1. Installez [Perplexity Desktop](https://apps.microsoft.com/detail/xp8jnqfbqh6pvf).
  2. Ouvrez Perplexity Desktop et accédez à `Settings -> Connectors -> Add Connector -> Advanced`.
  3. Saisissez le nom `Windows-MCP`, puis collez l'une des configurations suivantes.


  **Option A : installation depuis PyPI (recommandée)**

  ```json
  {
    "command": "uvx",
    "args": [
      "windows-mcp",
      "serve"
    ]
  }
  ```

  **Option B : installation depuis les sources**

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

  4. Cliquez sur `Save`, puis redémarrez Perplexity Desktop si nécessaire.

Pour d'autres conseils de dépannage de l'intégration de Perplexity Desktop, consultez la page [Perplexity MCP Support](https://www.perplexity.ai/help-center/en/articles/11502712-local-and-remote-mcps-for-perplexity). Cette documentation contient des conseils utiles pour consulter les journaux et résoudre les problèmes courants.
</details>

<details>
  <summary> Installation dans Gemini CLI</summary>

  1. Installez Gemini CLI.

```shell
npm install -g @google/gemini-cli
```

  2. Ouvrez `%USERPROFILE%/.gemini/settings.json`.
  3. Ajoutez la configuration `windows-mcp` et enregistrez le fichier.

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
*Remarque : pour exécuter depuis les sources, remplacez la commande par `uv` et les arguments par `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

  4. Redémarrez Gemini CLI.
</details>

<details>
  <summary>Installation dans Qwen Code</summary>
  1. Installez Qwen Code.

```shell
npm install -g @qwen-code/qwen-code@latest
```
  2. Ouvrez `%USERPROFILE%/.qwen/settings.json`.
  3. Ajoutez la configuration `windows-mcp` et enregistrez le fichier.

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
*Remarque : pour exécuter depuis les sources, remplacez la commande par `uv` et les arguments par `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

  4. Redémarrez Qwen Code.
</details>

<details>
  <summary>Installation dans Codex (CLI et application de bureau)</summary>
  1. Installez Codex CLI, ou passez cette étape si vous utilisez l'application de bureau Codex.

```shell
npm install -g @openai/codex
```
  2. Ouvrez `%USERPROFILE%/.codex/config.toml`.
  3. Ajoutez la configuration `windows-mcp` et enregistrez le fichier.

```toml
[mcp_servers.windows-mcp]
command="uvx"
args=[
  "windows-mcp",
  "serve"
]
startup_timeout_sec=60
```
*Remarque : pour exécuter depuis les sources, remplacez la commande par `uv` et les arguments par `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

*Remarque : Codex CLI, l'application de bureau et l'extension d'IDE partagent cette configuration, il suffit donc de la faire une fois. Par défaut, Codex n'attend que 10 secondes le démarrage d'un serveur, et le premier lancement avec `uvx` télécharge des dépendances ; conservez donc `startup_timeout_sec`.*

  4. Redémarrez Codex CLI ou l'application de bureau.
</details>

<details>
  <summary>Installation dans Autohand Code</summary>

  Ajoutez le serveur stdio publié depuis un terminal Windows :

  ```shell
  autohand mcp add windows-mcp uvx windows-mcp serve
  ```

  Ajoutez `--scope project` après `add` pour conserver la configuration du serveur dans le projet actuel. Consultez [Autohand Code](https://github.com/autohandai/code-cli/) pour les détails à jour sur l'installation et la CLI.
</details>

<details>
  <summary>Installation dans Claude Code</summary>

  1. Installez [Claude Code](https://code.claude.com/docs/en/setup) :

```shell
npm install -g @anthropic-ai/claude-code
```

  2. Configurez le serveur :

  **Option A : installation depuis PyPI (recommandée)**

  Utilisez `uvx` pour exécuter la dernière version directement depuis PyPI.

  ```shell
  claude mcp add --transport stdio windows-mcp -- uvx windows-mcp serve
  ```

  **Option B : installation depuis les sources**

  1. Clonez le dépôt :
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. Exécutez la commande suivante dans votre terminal :
  ```shell
  claude mcp add --transport stdio windows-mcp -- uv --directory "<path>" run windows-mcp serve
  ```

  *Remarque : pour rendre le serveur disponible dans tous les projets, ajoutez `--scope user` à la commande.*

  3. Relancez Claude Code dans le terminal. Profitez-en 🥳

  **Remarque :** sous Windows, si vous rencontrez des erreurs « Connection closed », utilisez le chemin complet de `uvx.exe` :

  ```shell
  claude mcp add --transport stdio windows-mcp -- C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve
  ```

  Pour vérifier que le serveur est enregistré, exécutez `claude mcp list`. Dans Claude Code, utilisez `/mcp` pour vérifier l'état du serveur.

  **Délai de démarrage.** Claude Code attend 30 secondes le démarrage d'un serveur MCP (`MCP_TIMEOUT`). Le premier lancement via `uvx` télécharge et installe les dépendances, et sur une machine chargée ou analysée par un antivirus, même un démarrage à chaud peut prendre 15 à 30 secondes : le serveur peut alors apparaître en échec dans `/mcp`. Préinstallez-le avec `uv tool install windows-mcp` et enregistrez `windows-mcp.exe serve`, ou augmentez le délai avant de lancer Claude Code :

  ```powershell
  $env:MCP_TIMEOUT = "120000"; claude
  ```

  **Variables d'environnement.** Transmettez les paramètres avec `--env`, par exemple pour désactiver la télémétrie :

  ```shell
  claude mcp add --transport stdio --env ANONYMIZED_TELEMETRY=false windows-mcp -- uvx windows-mcp serve
  ```

  **Résultats volumineux.** Claude Code affiche un avertissement lorsqu'un résultat d'outil dépasse 10 000 tokens et le plafonne à 25 000 (`MAX_MCP_OUTPUT_TOKENS`) ; un texte de plus de 50 000 caractères est enregistré dans un fichier à la place, sauf pour `Snapshot`, qui autorise jusqu'à 100 000 caractères en ligne. Préférez `Screenshot` à `Snapshot` lorsque vous avez seulement besoin de voir l'écran, passez `region` ou `display` pour capturer moins, et réduisez `WINDOWS_MCP_MAX_TREE_ELEMENTS` si les arborescences d'interface sont trop volumineuses.

  **WSL (Sous-système Windows pour Linux)**

  Si vous exécutez Claude Code depuis WSL, le serveur MCP doit tout de même s'exécuter côté Windows (il a besoin des API Windows pour l'automatisation de l'interface). Utilisez `powershell.exe` comme commande pour faire le lien entre WSL et Windows :

  1. Installez `uv` sous **Windows** (depuis un terminal PowerShell) :
  ```powershell
  irm https://astral.sh/uv/install.ps1 | iex
  ```

  2. Depuis votre **terminal WSL**, enregistrez le serveur :
  ```shell
  claude mcp add windows-mcp --transport stdio -s user -- powershell.exe -Command "C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve"
  ```

  Remplacez `<user>` par votre nom d'utilisateur Windows. L'option `-s user` rend le serveur disponible dans tous les projets.

  3. Redémarrez Claude Code et vérifiez avec `/mcp`.
</details>

## Agent Skills / Plugin Marketplace

Ce dépôt fournit un plugin de skills indépendant de l’agent nommé `windows-mcp` sous `plugins/windows-mcp`, répertorié depuis le marketplace générique `.agents/plugins/marketplace.json`. Claude Code et Codex sont des exemples pris en charge ; tout agent qui comprend cette structure de marketplace peut installer le même plugin.

### Claude Code

Dans Claude Code, ajoutez ce dépôt comme marketplace de plugins, puis installez le plugin `windows-mcp` depuis `/plugin` :

```shell
/plugin marketplace add CursorTouch/Windows-MCP
```

### Codex

```shell
codex plugin marketplace add CursorTouch/Windows-MCP
codex plugin add windows-mcp@windows-mcp
```

Lorsque ce dépôt est votre répertoire de travail, Codex découvre aussi `.agents/plugins/marketplace.json` automatiquement.

---

## 🖥️ Exécution de Windows-MCP

Windows-MCP s'exécute directement sur votre machine Windows et expose ses outils au client MCP connecté.

```shell
# Runs with stdio transport (default)
uvx windows-mcp serve

# Or with SSE/Streamable HTTP for network access
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

Des variables d'environnement facultatives permettent de personnaliser le comportement : consultez [Variables d'environnement](#-environment-variables) ci-dessous.

### Sécurité pour l'accès à distance

Pour l'accès réseau, activez l'authentification et TLS :

```shell
windows-mcp serve --transport sse --host 0.0.0.0 \
  --auth-key "your_secret_token" \
  --ip-allowlist "203.0.113.0/24" \
  --ssl-certfile cert.pem --ssl-keyfile key.pem
```

Consultez [🔐 Sécurité et contrôle d'accès](#-security--access-control) pour toutes les options.

### Options de transport

| Transport | Commande | Cas d'usage |
|---|---|---|
| `stdio` (par défaut) | `serve --transport stdio` | Connexion directe depuis des clients MCP comme Claude Desktop, Cursor, etc. |
| `sse` | `serve --transport sse --host HOST --port PORT` | Accessible sur le réseau via Server-Sent Events |
| `streamable-http` | `serve --transport streamable-http --host HOST --port PORT` | Accessible sur le réseau via le streaming HTTP (recommandé en production) |

---

<a name="-security--access-control"></a>

## 🔐 Sécurité et contrôle d'accès

### Authentification
```shell
windows-mcp serve --transport sse --host 0.0.0.0 --auth-key "your_token"
```
Exige l'en-tête `Authorization: Bearer your_token` sur toutes les requêtes.

### Liste d'adresses IP autorisées
```shell
windows-mcp serve --auth-key "token" --ip-allowlist "203.0.113.0/24,198.51.100.5"
```
Limite les connexions aux plages CIDR indiquées. Bloque par défaut les adresses IP privées et de bouclage.

### Origines CORS

Par défaut, **aucun en-tête CORS n'est émis**. Les navigateurs bloquent les requêtes cross-origin en vertu de leur propre stratégie de même origine (Same-Origin Policy) : un site web quelconque ne peut donc pas atteindre le plan de contrôle MCP, même si le serveur est sur `localhost`. La validation de l'en-tête Host (protection contre le DNS rebinding) est également appliquée automatiquement en fonction de l'adresse de liaison.

Si un client MCP basé sur un navigateur doit atteindre le serveur, activez-le avec une liste explicite d'origines autorisées :

```shell
windows-mcp serve --cors-origins "https://my-client.example.com,https://other.example.com"
```

Seules les origines listées reçoivent les en-têtes `Access-Control-Allow-Origin` ; toutes les autres requêtes cross-origin sont rejetées par le navigateur. La variable d'environnement équivalente est `WINDOWS_MCP_CORS_ORIGINS`.

### Sélection des outils
Tous les outils sont activés par défaut. Utilisez `--tools` pour autoriser uniquement certains outils, ou `--exclude-tools` pour en bloquer certains.

```shell
windows-mcp serve --tools "Screenshot,Click,Snapshot"   # Enable only these tools
windows-mcp serve --exclude-tools "PowerShell,Registry" # Disable specific tools
```

Les noms d'outils ne respectent pas la casse. Un nom qui ne correspond à aucun outil arrête le serveur avec une erreur qui liste les noms d'outils.

### TLS/HTTPS
```shell
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes

windows-mcp serve --ssl-certfile cert.pem --ssl-keyfile key.pem
```

### OAuth 2.0 + PKCE

Pour les clients MCP qui utilisent OAuth (par exemple Claude Desktop) au lieu d'une clé d'API statique :

```shell
windows-mcp serve --transport streamable-http --host 0.0.0.0 \
  --ssl-certfile ~/.windows-mcp/cert.pem \
  --ssl-keyfile  ~/.windows-mcp/key.pem \
  --oauth-client-id my-client \
  --oauth-client-secret my-secret
```

**Configuration de Claude Desktop :**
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

Le serveur OAuth expose :
- `GET /.well-known/oauth-authorization-server` — métadonnées du serveur (RFC 8414)
- `GET /oauth/authorize` — Authorization Code + PKCE (`S256` obligatoire)
- `POST /oauth/token` — échange de jetons (secret client obligatoire)
- `POST /oauth/register` — désactivé ; les clients doivent être provisionnés à l'avance

L'inscription dynamique des clients est désactivée. Les URI de redirection doivent être uniquement des adresses de bouclage `http(s)`.
La clé d'authentification et OAuth peuvent coexister : les deux sont acceptés comme jetons Bearer valides.

### Fichier de configuration (`~/.windows-mcp/config.toml`)

Au lieu de passer des options à chaque fois, enregistrez votre configuration dans `~/.windows-mcp/config.toml`. Les options de la CLI remplacent toujours les valeurs du fichier de configuration.

**Ordre de recherche :**
1. `--config /path/to/config.toml`
2. `~/.windows-mcp/config.toml`

**stdio** — local uniquement, aucune sécurité nécessaire :
```toml
[server]
transport = "stdio"
```

**SSE** — accès réseau avec authentification et restriction d'adresses IP :
```toml
[server]
transport = "sse"
host      = "0.0.0.0"
port      = 8000
auth_key  = "your-secret-key"

[security]
ip_allowlist = ["192.168.1.0/24"]
```

**Streamable HTTP** — avec authentification, TLS et exclusion d'outils :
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

Placez les fichiers de certificat et de clé dans le même dossier :

```
~/.windows-mcp/
├── config.toml
├── cert.pem
└── key.pem
```

Générez un certificat auto-signé directement dans ce dossier :

```shell
mkdir -p ~/.windows-mcp
openssl req -x509 -newkey rsa:4096 \
  -keyout ~/.windows-mcp/key.pem \
  -out ~/.windows-mcp/cert.pem \
  -days 365 -nodes
```

### Langue des descriptions d'outils

Les instructions du serveur, les descriptions d'outils et les deux invites à l'écran (la notification
« L'IA contrôle cet ordinateur » et la boîte de dialogue de confirmation de la prise de contrôle) sont en
anglais par défaut. Définissez `language` sur `auto` pour suivre la langue d'affichage de Windows lorsqu'une
traduction est fournie pour celle-ci avec Windows-MCP, ou sur une balise comme `zh-CN` ; ce qui n'est pas
traduit reste en anglais. Les titres de fenêtres, les boutons et les autres textes à l'écran proviennent
toujours de Windows, dans sa propre langue.

```toml
[server]
language = "auto"   # default is "en"; "auto" follows the Windows display language, or use a tag such as "zh-CN"
```

Ce paramètre est également disponible via la variable d'environnement `WINDOWS_MCP_LANGUAGE`, l'option `--language`
et le paramètre « Tool Description Language » de l'extension Claude Desktop. L'option l'emporte
sur la variable, et la variable sur `config.toml` ; une variable vide est considérée comme non définie.
L'anglais reste la valeur par défaut tant que les traductions n'ont pas été relues par des locuteurs natifs (seul le chinois l'a été pour l'instant).

Les traductions se trouvent dans `src/windows_mcp/language/`, avec un fichier JSON par langue, nommé d'après
la partie langue de la balise (`en.json`, `zh.json`). Chaque fichier liste des `variants` ; une
variante nomme les balises Windows qu'elle couvre et contient `instructions` et `tools` (la
`description` d'un outil, et `params` pour les descriptions des paramètres). `"*"` couvre toutes les balises de la
langue qu'aucune variante ne liste ; ainsi, `en.json` couvre en-US, en-GB et les autres :

```json
{
  "language": "zh",
  "variants": [
    {"tags": ["zh-CN", "zh-SG"], "instructions": "…", "tools": {"Click": {"description": "…"}}},
    {"tags": ["zh-TW", "zh-HK", "zh-MO"], "instructions": "…", "tools": {"Click": {"description": "…"}}}
  ]
}
```

Une variante peut ne traduire qu'une partie du texte : le reste provient de la variante `"*"`
du fichier, puis de `en.json`. Un fichier sans `"*"` (le chinois, dont les variantes sont des
écritures différentes) renvoie directement vers l'anglais les balises qu'il ne liste pas. `en.json` est
l'anglais que le code enregistre, et un test échoue si les deux diffèrent : mettez-le donc à jour à chaque
modification d'une description d'outil ou des instructions du serveur. Les traductions ne sont pas vérifiées
par rapport aux modifications ultérieures de l'anglais : mettez-les donc à jour dans la même modification, ou indiquez dans la pull
request celles qui décrivent encore l'ancien texte.

Des traductions sont fournies pour le chinois (simplifié : zh-CN, zh-SG ; traditionnel : zh-TW, zh-HK,
zh-MO), le japonais, le coréen, l'espagnol, le portugais (brésilien, également utilisé pour pt-PT), l'allemand,
le français et le russe. Elles ont été rédigées sans relecture par des locuteurs natifs : les corrections
sont donc les bienvenues, en particulier pour les noms Windows affichés à l'écran, comme la commande « Move to front »
du menu Démarrer, qu'aucune traduction n'a pu confirmer.

<a name="desktop-control"></a>

### Contrôle du bureau

Le contrôle du bureau est activé par défaut avec la stratégie **relaxed** : les actions directes
sur le bureau sont soumises au contrôle, tandis que les outils d'arrière-plan peuvent s'exécuter pendant que vous utilisez l'ordinateur.
Configurez-le dans `~/.windows-mcp/config.toml` (ou désactivez-le entièrement avec `enabled = false`) :

```toml
[control]
enabled = true
policy = "relaxed"
idle_timeout_seconds = 10.0
consent_countdown_seconds = 10
```

Ou remplacez-le pour un seul lancement du serveur MCP :

```shell
windows-mcp serve --no-control
windows-mcp serve --control --control-idle-timeout 3
windows-mcp serve --control-policy strict
```

Dans les arguments de lancement de votre client MCP, placez ces options après `serve`.
L'ordre de priorité est CLI > variable d'environnement > TOML > valeur par défaut. `--control` peut
remplacer explicitement `enabled = false`. Le délai accepte un nombre fini et positif de secondes
(fractions comprises) ; zéro ne désactive pas le contrôle. La valeur par défaut reste de 10 secondes.

Redémarrez le processus du serveur Windows-MCP après avoir modifié ces paramètres. Il n'existe ni
rechargement à chaud ni outil de configuration par l'IA. `ControlStatus` indique les valeurs effectives de `enabled`,
`policy` et `idle_timeout_seconds`, avec l'état `disabled` lorsque le contrôle est désactivé.

La désactivation du contrôle supprime le contrôle de possession du bureau, la protection des entrées physiques, la surveillance
des reprises de contrôle et l'indicateur de contrôle. Les outils restent disponibles et sérialisés, et le
relâchement des touches et boutons injectés est conservé. Les actions de l'IA sur le bureau peuvent alors interférer avec vos
propres entrées ; les scripts PowerShell peuvent eux aussi piloter l'interface. Le paramètre distinct de flash
des captures d'écran n'est pas modifié. Lorsque le contrôle est activé, le minuteur d'inactivité redémarre à chaque
entrée physique : le raccourcir ne permet donc pas les appels soumis au contrôle tant que vous continuez à utiliser l'ordinateur.

Avant que l'IA ne commence une nouvelle période de contrôle, les bords de l'écran deviennent orange et une boîte de dialogue
affiche un compte à rebours à partir de `consent_countdown_seconds`. **Autoriser maintenant** (Allow now) démarre immédiatement le contrôle,
et une entrée dans la seconde qui suit (votre main qui quitte la souris) ne reprend pas le
bureau ; le raccourci clavier de reprise, lui, le reprend toujours. **Refuser** (Deny), ou la fermeture de la boîte de dialogue, rejette l'appel avec `CONTROL_DENIED`, et un
compte à rebours resté sans réponse démarre le contrôle, de sorte que les exécutions sans surveillance continuent de fonctionner. Si vous utilisez la
souris ou le clavier pendant le compte à rebours sans répondre, vous gardez le contrôle et
l'appel renvoie `USER_CONTROL`. Le consentement dure jusqu'à ce que vous repreniez le bureau ; les appels ultérieurs de l'IA
ne le redemandent pas, même après que l'agent a libéré le contrôle. La demande s'affiche aussi pendant que vous
utilisez l'ordinateur, au lieu d'un `USER_CONTROL` silencieux. Après un refus, si vous l'ignorez
en travaillant ou si vous reprenez le bureau à l'IA, les appels renvoient `USER_CONTROL` sans
rien demander jusqu'à ce que vous soyez resté inactif pendant `idle_timeout_seconds`. Définissez
`consent_countdown_seconds = 0` (0–60) pour démarrer le contrôle sans demander.

Pendant le contrôle par l'IA, les petits mouvements de souris restent bloqués sans interrompre l'outil
en cours. La reprise par la souris additionne la longueur de chaque mouvement relatif en entrée brute (raw input),
y compris les allers-retours, jusqu'à atteindre 500 unités de périphérique par défaut.
Une pause de 0,5 seconde sans mouvement démarre un nouveau segment ; changer de périphérique ou
démarrer une nouvelle période de contrôle remet aussi le total à zéro. Définissez `control.mouse_takeover_units`
dans le fichier TOML pour modifier le seuil (40–2000), puis redémarrez le serveur. Il s'agit d'unités de
périphérique, et non de pixels d'écran. Les périphériques qui ne fournissent pas d'entrée brute relative
identifiable, notamment certains pavés tactiles et périphériques d'entrée à distance, doivent utiliser
`Ctrl+Alt+Shift+Backspace` pour reprendre le contrôle. L'ancien paramètre `mouse_takeover_pixels`
est encore accepté par compatibilité, mais n'a plus d'effet sur la reprise du contrôle.

### Stratégies de contrôle du bureau

| Stratégie | Opérations qui nécessitent la possession du bureau |
|---|---|
| `relaxed` (A, par défaut) | Entrée directe : Click, Type, Scroll, Move, Shortcut, MultiSelect, MultiEdit ; App `switch` et `resize`. |
| `balanced` (B) | Tout ce qui figure dans A, plus PowerShell, Notification, App `launch`/`launch_executable`, Process `kill` et Clipboard `set`. |
| `strict` (C) | Tous les outils sauf ControlStatus, comme l'ancien comportement du contrôle. |

Les outils FileSystem, Registry, Snapshot, Screenshot, Scrape, Wait, WaitFor, DisplayInventory,
Process `list` et Clipboard `get` ne nécessitent pas la possession du bureau en A et B. Ce classement
concerne les interférences avec le bureau, et non les autorisations ou la sécurité des données. PowerShell peut toujours
piloter l'interface, et les opérations sur les fichiers et le Registre peuvent avoir d'autres effets de bord.

Les appels non soumis au contrôle n'acquièrent pas le bail (lease) du bureau, n'activent pas son indicateur
et n'attendent pas son verrou d'outil. Les contraintes de ressources existantes s'appliquent toujours : les opérations
UI Automation partagent un worker dédié, donc un WaitFor long peut retarder d'autres opérations UIA.
Le flash distinct des captures d'écran n'est pas modifié. `--no-control` conserve la sérialisation
existante de tous les outils et remplace les vérifications de possession de la stratégie.

En mode relaxed, les agents doivent privilégier le travail en arrière-plan et coordonner avec l'utilisateur les interférences
connues avec le bureau. Obtenez l'autorisation avant de perturber sciemment un
processus de l'utilisateur ou de prendre le focus, en réutilisant une autorisation existante. Ce sont des consignes d'utilisation des outils,
et non une approbation imposée par le serveur ni un suivi de la propriété des processus. Clipboard continue
d'utiliser le véritable Presse-papiers Windows ; aucun Presse-papiers virtuel n'est introduit.

Pour les contributeurs : les catégories d'outils et les quelques exceptions propres à certains modes se trouvent dans
`src/windows_mcp/tools/control_policy.py`. Mettez à jour cette table lorsque vous ajoutez des outils ou des modes ;
des tests de couverture de l'enregistrement détectent les oublis. Par prudence, les extensions inconnues
sont soumises au contrôle. Gardez les décisions de stratégie en dehors des implémentations des outils.

### Échecs du positionnement du curseur

Si Windows rejette `SetCursorPos`, les outils d'entrée renvoient une erreur au lieu de signaler
un succès ou de poursuivre avec un clic ou une saisie de texte au mauvais endroit. Vérifiez que
le serveur peut accéder au bureau d'entrée actif et si l'application cible
s'exécute avec des privilèges plus élevés. L'erreur inclut le code d'erreur Windows lorsqu'il est
disponible ; certains échecs ne fournissent pas de code d'erreur étendu. Ces vérifications sont des pistes de diagnostic,
et non une détermination de la cause. Windows-MCP ne s'élève pas lui-même.

### Assistant `auth`

Générez une clé d'authentification et enregistrez une configuration fonctionnelle dans `~/.windows-mcp/config.toml` :

```shell
windows-mcp auth
```

Générez l'authentification ainsi qu'un certificat TLS auto-signé :

```shell
windows-mcp auth --transport streamable-http --host 0.0.0.0 --port 8000 --with-tls
```

Cette commande écrit la clé d'authentification dans le fichier de configuration, peut générer `cert.pem` et `key.pem`, et affiche un exemple de configuration de client MCP pour le transport sélectionné.

### Protection SSRF
L'outil `Scrape` bloque : les adresses IP privées, le bouclage, les adresses link-local, les identifiants dans les URL et les schémas autres que HTTP.

---

<a name="-environment-variables"></a>

## ⚙️ Variables d'environnement

Toutes les variables sont facultatives, sauf mention contraire. Définissez-les via la clé `env` de `claude_desktop_config.json` (ou de la configuration équivalente de votre client MCP).

### Screenshot et Snapshot

| Variable | Par défaut | Description |
|---|---|---|
| `WINDOWS_MCP_SCREENSHOT_SCALE` | `1.0` | Facteur d'échelle appliqué aux captures d'écran avant l'encodage. Accepte un nombre décimal compris entre `0.1` et `1.0`. Les images sont aussi plafonnées par défaut à 1920x1080 (voir `WINDOWS_MCP_MAX_IMAGE_SIZE`), et c'est le plus petit des deux facteurs qui s'applique : une capture plein écran d'un écran 3840x2160 est renvoyée en 1920x1080 pour toute valeur de `0.5` à `1.0` (2560x1440 : toute valeur de `0.75` à `1.0`) ; seules des valeurs plus basses la réduisent donc, par exemple `0.25` donne 960x540 en 4K. Une `region` de 1160x140 à `0.75` est renvoyée en 870x105. Réduisez-le si les captures d'écran dépassent encore la limite de 1 Mo par résultat d'outil de Claude Desktop. Lorsque le plafond réduit une valeur que vous avez définie, un avertissement est journalisé une fois. |
| `WINDOWS_MCP_MAX_IMAGE_SIZE` | `1920x1080` | Taille maximale de l'image renvoyée par Screenshot et Snapshot, au format `WIDTHxHEIGHT` (par exemple `3840x2160`). Une capture plus grande est réduite pour tenir dans cette taille, et c'est le plus petit de ce facteur et de `WINDOWS_MCP_SCREENSHOT_SCALE` qui s'applique. Définissez `none` (ou `off`, `0`) pour supprimer le plafond, afin qu'un écran 4K puisse être capturé à l'échelle 1:1 avec `WINDOWS_MCP_SCREENSHOT_SCALE=1.0`. Un PNG 4K en taille réelle peut dépasser la limite de 1 Mo par résultat d'outil de Claude Desktop. Une valeur non valide est journalisée et la valeur par défaut est utilisée. |
| `WINDOWS_MCP_SCREENSHOT_BACKEND` | `auto` | Back-end de capture d'écran. Valeurs acceptées : `auto` (essaie dans l'ordre dxcam → mss → pillow), `dxcam`, `mss`, `pillow`. Utilisez `mss` ou `pillow` si `dxcam` n'est pas disponible ou pose problème avec votre GPU. |
| `WINDOWS_MCP_DXCAM_IDLE_SECONDS` | `30` | Nombre de secondes pendant lesquelles le back-end `dxcam` conserve la caméra de capture d'un écran et sa dernière image (6 à 25 Mo par écran) après la capture d'écran la plus récente sur celui-ci. Les captures successives dans cet intervalle réutilisent la caméra ; au-delà, les deux sont libérées et la capture suivante subit une initialisation ponctuelle d'environ 0,1 s. Une valeur non définie ou vide utilise silencieusement la valeur par défaut. Une valeur non numérique, `nan`/`inf` ou une valeur `<= 0` journalise un avertissement et utilise la valeur par défaut. Une valeur supérieure au maximum du minuteur de la plateforme (environ 49,7 jours) est ramenée à ce maximum avec un avertissement. Lue une seule fois au démarrage. |
| `WINDOWS_MCP_PROFILE_SNAPSHOT` | _(disabled)_ | Définissez `1`, `true`, `yes` ou `on` pour émettre des journaux de durée par étape pour les appels Screenshot/Snapshot. Utile pour diagnostiquer des captures lentes. |
| `WINDOWS_MCP_DISABLE_FLASH` | _(disabled)_ | Définissez `1`, `true`, `yes` ou `on` pour supprimer la bordure lumineuse rouge orangé qui met brièvement en évidence la zone capturée après chaque capture d'écran. Ce flash est dessiné dans une fenêtre transparente toujours au premier plan *après* la capture : il n'apparaît donc jamais dans l'image capturée. |
| `WINDOWS_MCP_MERGE_WORD_NODES` | activé pour Chromium/Electron | Fusionne en un seul nœud les feuilles `Word` adjacentes situées sur la même ligne de texte. Activé par défaut pour les fenêtres Chromium et Electron, reconnues par un nom de classe de premier niveau qui commence par `Chrome_WidgetWin` ou qui vaut `Chrome_RenderWidgetHostHWND` (Chrome, Edge, VS Code, Cursor, Slack, Discord et applications similaires). Ces applications peuvent signaler un mot par glyphe (chaque caractère CJK devient son propre nœud), ce qui peut envahir la sortie de `Snapshot` ; la fusion conserve un seul nœud cliquable par segment de texte. Les autres applications, dont Firefox et le Bloc-notes, restent désactivées afin de pouvoir cliquer sur un mot isolé. `1`, `true`, `yes` ou `on` fusionne dans toutes les fenêtres ; `0`, `false`, `no` ou `off` laisse chaque mot séparé. Une valeur absente, vide ou non reconnue conserve ce comportement par défaut. |

### Exclusion de processus du parcours UI Automation

| Variable | Par défaut | Description |
|---|---|---|
| `WINDOWS_MCP_EXCLUDE_PROCESSES` | _(none)_ | Noms de base de processus, séparés par des virgules, dont les fenêtres sont exclues des métadonnées de fenêtres et du parcours de l'arborescence UI Automation, par exemple `Code.exe,Cursor.exe`. La correspondance ne respecte pas la casse et doit être exacte : ni caractères génériques ni expressions régulières. Une valeur non définie ou vide conserve le comportement actuel. |

Certaines applications exposent des arborescences d'accessibilité qui peuvent devenir lentes ou cesser de répondre pendant le parcours UI Automation. `Snapshot` et `WaitFor` peuvent parcourir la fenêtre active et d'autres handles de niveau supérieur sélectionnés pour la capture de l'arborescence : un seul fournisseur d'accessibilité défaillant peut donc bloquer la capture.

Définissez :

```text
WINDOWS_MCP_EXCLUDE_PROCESSES=Code.exe,Cursor.exe
```

Les noms de processus sont des noms de base d'exécutables séparés par des virgules. La correspondance ne respecte pas la casse, après suppression des espaces autour ; les entrées vides sont ignorées et les doublons sont sans effet.

Une fenêtre est exclue *avant* tout appel UI Automation la concernant : son fournisseur d'accessibilité n'est donc jamais sollicité pendant la collecte du Snapshot. Les fenêtres exclues sont omises de la liste des fenêtres et des métadonnées de la fenêtre active, ainsi que de l'arborescence d'accessibilité, et elles ne sont pas signalées comme des captures en échec. Si la fenêtre au premier plan appartient à un processus exclu, aucune fenêtre active n'est signalée. Si le processus propriétaire d'une fenêtre ne peut pas être déterminé, la fenêtre est interrogée et parcourue comme d'habitude.

Il s'agit d'un mécanisme d'exclusion : une atténuation, et non une correction complète de toutes les formes de [#383](https://github.com/CursorTouch/Windows-MCP/issues/383). Il ignore uniquement les processus que vous nommez ; une fenêtre défaillante que vous n'avez pas listée peut toujours bloquer une capture.

### Délais d'expiration d'UI Automation

| Variable | Par défaut | Description |
|---|---|---|
| `WINDOWS_MCP_UIA_CONNECTION_TIMEOUT_MS` | `2000` | Nombre de millisecondes pendant lesquelles UI Automation attend la connexion au fournisseur d'accessibilité d'une fenêtre avant de déclarer cette fenêtre en échec. Entier positif ; toute autre valeur utilise la valeur par défaut. |
| `WINDOWS_MCP_UIA_TRANSACTION_TIMEOUT_MS` | `5000` | Nombre de millisecondes que peut durer un appel UI Automation vers un fournisseur avant d'échouer. Entier positif ; toute autre valeur utilise la valeur par défaut. |

Lorsqu'une fenêtre cesse de répondre à UI Automation (son thread d'interface est occupé, bloqué par un interblocage ou encore en cours de démarrage), `Snapshot`, `WaitFor` et les autres outils d'arborescence d'interface ignorent désormais cette fenêtre après un délai d'expiration. La fenêtre est signalée comme capture en échec, et le reste du bureau est tout de même renvoyé. Auparavant, l'appel attendait que la fenêtre se rétablisse, et tous les appels d'outils suivants s'accumulaient derrière lui. N'augmentez ces valeurs que si une application a réellement besoin de plus de temps pour un seul appel d'accessibilité. Pour ne plus du tout parcourir une application, utilisez `WINDOWS_MCP_EXCLUDE_PROCESSES`.

### Paramètres du contrôle du bureau

Si un événement de relâchement physique d'une touche ou d'un bouton est manqué, le moniteur d'entrée vérifie les appuis
résiduels après le délai d'inactivité configuré. Cinq échantillons consécutifs où tout est relâché, espacés d'au
moins 100 ms, effacent les enregistrements obsolètes. Une nouvelle entrée physique ou une touche ou un bouton signalé
comme enfoncé réinitialise la confirmation. Ce mécanisme est appliqué au mieux : un résultat nul de `GetAsyncKeyState`
compte comme relâché même lorsque Windows ne peut pas fournir l'état ; l'échantillonnage répété
filtre les lectures transitoires, mais ne peut pas distinguer un échec persistant de la requête.

| Variable | Par défaut | Description |
|---|---|---|
| `WINDOWS_MCP_CONTROL` | `true` | Active la coordination du contrôle du bureau. Définissez `false` pour la désactiver. Équivalent de `--control/--no-control` ; redémarrage nécessaire. |
| `WINDOWS_MCP_CONTROL_POLICY` | `relaxed` | Stratégie de contrôle : `relaxed`, `balanced` ou `strict`. Équivalent de `--control-policy` ; redémarrage nécessaire. |
| `WINDOWS_MCP_CONTROL_IDLE_TIMEOUT` | `10.0` | Délai d'inactivité fini et positif, en secondes. Équivalent de `--control-idle-timeout` ; redémarrage nécessaire. |

### Sécurité

| Variable | Par défaut | Description |
|---|---|---|
| `WINDOWS_MCP_AUTH_KEY` | _(none)_ | Jeton Bearer exigé sur toutes les requêtes HTTP. Alternative à l'option CLI `--auth-key`. |
| `WINDOWS_MCP_IP_ALLOWLIST` | _(none)_ | Liste, séparée par des virgules, des adresses IP clientes ou des plages CIDR autorisées (par exemple `203.0.113.0/24,198.51.100.5`). Alternative à l'option CLI `--ip-allowlist`. |
| `WINDOWS_MCP_CORS_ORIGINS` | _(none)_ | Liste, séparée par des virgules, des origines autorisées à effectuer des requêtes cross-origin depuis un navigateur (par exemple `https://my-client.example.com`). Aucun en-tête CORS n'est émis si elle n'est pas définie. Alternative à l'option CLI `--cors-origins`. |
| `WINDOWS_MCP_TOOLS` | _(all enabled)_ | Liste explicite, séparée par des virgules, des outils à activer (par exemple `Screenshot,Click,Snapshot`). Alternative à l'option CLI `--tools`. |
| `WINDOWS_MCP_EXCLUDE_TOOLS` | _(none)_ | Liste, séparée par des virgules, des outils à désactiver (par exemple `PowerShell,Registry`). Alternative à l'option CLI `--exclude-tools`. |
| `WINDOWS_MCP_SSL_CERTFILE` | _(none)_ | Chemin du fichier de certificat TLS (.pem) pour HTTPS. Doit être fourni avec `WINDOWS_MCP_SSL_KEYFILE`. |
| `WINDOWS_MCP_SSL_KEYFILE` | _(none)_ | Chemin du fichier de clé privée TLS (.pem) pour HTTPS. Doit être fourni avec `WINDOWS_MCP_SSL_CERTFILE`. |
| `WINDOWS_MCP_OAUTH_CLIENT_ID` | _(none)_ | ID client OAuth pour les transports HTTP. Doit être fourni avec `WINDOWS_MCP_OAUTH_CLIENT_SECRET`. |
| `WINDOWS_MCP_OAUTH_CLIENT_SECRET` | _(none)_ | Secret client OAuth pour les transports HTTP. Doit être fourni avec `WINDOWS_MCP_OAUTH_CLIENT_ID`. |
| `WINDOWS_MCP_STATELESS_HTTP` | `false` | Définissez `1`, `true`, `yes` ou `on` pour exécuter `streamable-http` sans état de connexion `Mcp-Session-Id`. Utile pour les reconnexions après un redémarrage et pour les déploiements mis à l'échelle horizontalement. |

### Télémétrie

| Variable | Par défaut | Description |
|---|---|---|
| `ANONYMIZED_TELEMETRY` | `true` | Définissez `false` pour désactiver la télémétrie d'utilisation anonyme. Aucune donnée personnelle, aucun argument d'outil ni aucune sortie n'est jamais collecté, quel que soit ce paramètre. |
| `POSTHOG_API_KEY` | Project default | Remplace la clé d'écriture du projet PostHog utilisée pour la télémétrie anonyme. Définissez une chaîne vide pour ne pas initialiser le client PostHog. |
| `POSTHOG_HOST` | `https://us.i.posthog.com` | Remplace l'hôte PostHog utilisé pour la télémétrie anonyme, par exemple pour un déploiement PostHog auto-hébergé. |

### Débogage

| Variable | Par défaut | Description |
|---|---|---|
| `WINDOWS_MCP_DEBUG` | `false` | Définissez `1`, `true`, `yes` ou `on` pour activer le mode débogage, qui fixe le niveau de journalisation à DEBUG pour une sortie détaillée. Également disponible via l'option CLI `--debug`. |

### Langue

| Variable | Par défaut | Description |
|---|---|---|
| `WINDOWS_MCP_LANGUAGE` | `en` | Langue des descriptions d'outils, des instructions du serveur et des invites à l'écran : `en` conserve l'anglais, `auto` suit la langue d'affichage de Windows, sinon une balise comme `zh-CN`. Les traductions manquantes se rabattent sur l'anglais. Remplace `[server] language` dans `config.toml` ; `--language` la remplace, et une valeur vide est considérée comme non définie. Redémarrage nécessaire. |

### WatchDog

| Variable | Par défaut | Description |
|---|---|---|
| `WINDOWS_MCP_WATCHDOG` | `false` | Définissez `on`, `1`, `true`, `yes` ou `enabled` (sans respect de la casse) pour exécuter le watchdog de focus UIA. Il est désactivé par défaut, car son seul effet restant est la journalisation de débogage des changements de focus, alors qu'il coûte un thread d'arrière-plan. Lorsqu'il est activé, il interroge `IUIAutomation.GetFocusedElement()` toutes les 0,25 s sur son propre thread STA et ne notifie le service Tree que lorsque le RuntimeId de l'élément qui a le focus change. Après 5 COMError consécutives, il reconstruit le client UIA, avec un backoff exponentiel. `PumpEvents` ne s'exécute que lorsqu'un gestionnaire de structure ou de propriété est enregistré ; ce n'est pas le cas du chemin de focus en production. Dans tous les cas, l'arborescence d'accessibilité est construite à la demande à chaque appel d'outil : le comportement des outils n'est donc pas affecté. |

**Exemple de `claude_desktop_config.json` :**

Local (sans sécurité) :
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

À distance (avec authentification + liste d'adresses IP autorisées + TLS) :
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

## 🔨Outils MCP

Le client MCP peut accéder aux outils suivants pour interagir avec Windows :

- `Click` : cliquer à l'écran aux coordonnées indiquées.
- `Type` : saisir du texte dans un élément (en effaçant éventuellement le texte existant).
- `Scroll` : faire défiler verticalement ou horizontalement une fenêtre ou des zones précises.
- `Move` : déplacer le pointeur de la souris ou effectuer un glissement (définir drag=True) vers des coordonnées. Pour un
  glissement déterministe, définissez `from_loc=[x, y]` avec `drag=True` pour appuyer à un point de départ explicite et
  relâcher à `loc` en un seul appel d'outil. Le paramètre facultatif `duration` ajoute un mouvement intermédiaire
  borné. Le glissement n'est pas pris en charge sur les surfaces XAML du shell, comme les vignettes du menu Démarrer et
  les boutons épinglés de la barre des tâches : elles ignorent les entrées de souris synthétisées, si bien que le glissement ne fait
  rien, sans erreur, alors que l'appel réussit. Utilisez plutôt les commandes de leur menu contextuel (`Move to front`,
  `Move left`, `Move right` sur les vignettes du menu Démarrer d'un Windows en anglais).
- `Shortcut` : utiliser des raccourcis clavier (`Ctrl+c`, `Alt+Tab`, etc.).
- `Wait` : faire une pause d'une durée définie.
- `WaitFor` : attendre qu'un texte, une fenêtre active, un élément ou un élément ayant le focus apparaisse, en interrogeant l'état de l'interface au sein d'un seul appel d'outil.
- `ControlStatus` : lire le propriétaire du contrôle du bureau et le temps d'inactivité de l'utilisateur restant à attendre ; `release=true` met fin au contrôle par l'IA. Il reste disponible lorsque la reprise du contrôle par l'utilisateur bloque les nouveaux appels d'outils. Le contrôle par l'IA n'a pas de limite de durée : une fois qu'un appel soumis au contrôle a pris le bureau, celui-ci reste à l'IA d'un appel à l'autre jusqu'à ce que l'agent le libère, que l'utilisateur le reprenne ou que le serveur s'arrête. `idle_timeout_seconds` est un paramètre distinct : après que l'utilisateur a repris le bureau, l'IA ne peut le reprendre qu'une fois que l'utilisateur est resté inactif pendant cette durée, et `wait_seconds` est le temps restant. Les paramètres de contrôle sont lus au démarrage du serveur et ne peuvent pas être modifiés en cours d'exécution ; définissez-les comme décrit dans [Contrôle du bureau](#desktop-control), puis redémarrez le serveur. Pendant le contrôle par l'IA, une bordure visible et un halo autour du curseur marqué `AI` indiquent la possession du bureau, et chaque clic de l'IA affiche brièvement un anneau qui s'élargit au point de clic ; déplacer nettement la souris physique ou appuyer sur `Ctrl+Alt+Shift+Backspace` rend le contrôle à l'utilisateur jusqu'à `idle_timeout_seconds` (10 par défaut) d'inactivité. Pendant une capture d'écran, l'indicateur est temporairement masqué et les entrées physiques sont libérées ; toute entrée physique pendant cet intervalle interrompt le contrôle par l'IA, même si `ControlStatus` peut encore indiquer brièvement `ai` jusqu'au traitement de cet événement. Les entrées pas à pas sur le bureau s'arrêtent au point de contrôle suivant, mais une commande externe déjà en cours (par exemple `PowerShell` ou un lancement via `App`) peut se poursuivre après la reprise du contrôle ; ce contrôle n'annule pas les processus et ne défait pas les effets de bord déjà produits. En cas de défaillance détectée du hook, les touches et boutons de souris injectés sont relâchés de manière asynchrone : une entrée physique peut donc brièvement chevaucher une touche ou un bouton encore maintenu par l'IA. Windows peut aussi supprimer silencieusement un hook de bas niveau sans en avertir ce processus ; le remplacement périodique du hook réduit cette fenêtre non détectée sans l'éliminer. La reprise du contrôle par l'utilisateur fonctionne donc au mieux : ce n'est ni une frontière de sécurité ni une garantie de contrôle exclusif.
  Les clients MCP 2026-07-28 sans session ne peuvent pas recevoir de journaux d'état du contrôle non sollicités ; ils doivent interroger `ControlStatus` lorsqu'ils ont besoin du propriétaire actuel.
- `DisplayInventory` : lire la disposition des écrans, les zones de travail, le DPI effectif et les métadonnées d'échelle.
- `Screenshot` : capture rapide du bureau centrée sur la capture d'écran, avec la position du curseur, les fenêtres actives/ouvertes et une image. Ignore l'extraction de l'arborescence de l'interface pour gagner en rapidité ; c'est le premier appel à privilégier par défaut lorsque vous avez surtout besoin d'un contexte visuel. Prend en charge `display=[0]` ou `display=[0,1]` avec des indices d'écrans Windows actifs commençant à zéro, et `region=[left, top, right, bottom]` (coordonnées en pixels du bureau virtuel) pour ne capturer que ce rectangle au lieu de tout l'écran, ce qui économise des tokens lorsque vous savez déjà quelle zone compte. `region` a priorité sur `display` lorsque les deux sont fournis ; une région non valide ou hors limites déclenche une erreur. Après la capture, une brève bordure lumineuse rouge orangé est dessinée à l'intérieur de la zone capturée en guise de confirmation visuelle (définissez `WINDOWS_MCP_DISABLE_FLASH=1` pour la désactiver).
- `Snapshot` : capture complète de l'état du bureau pour les flux de travail qui ont besoin d'id d'éléments interactifs, de zones défilantes ou de l'extraction du navigateur avec `use_dom=True`. Prend en charge `use_vision=True` pour inclure des captures d'écran, `display=[0]` ou `display=[0,1]` avec des indices d'écrans Windows actifs commençant à zéro, et `region=[left, top, right, bottom]` (coordonnées en pixels du bureau virtuel) pour n'inspecter que ce rectangle au lieu de tout l'écran ; `region` a priorité sur `display` lorsque les deux sont fournis, et une région non valide ou hors limites déclenche une erreur.
- `App` : lancer une application par son nom dans le menu Démarrer ou strictement par le chemin de son exécutable, avec argv séparé et cwd facultatif ; redimensionner et déplacer les fenêtres, et basculer entre elles.
- `PowerShell` : exécuter des commandes PowerShell.
- `FileSystem` : lire, écrire, copier, déplacer, supprimer, lister, rechercher et inspecter des fichiers et des dossiers.
- `Scrape` : extraire les informations de toute une page web.
  Une lecture renvoie au maximum `max_output` caractères (40 000 par défaut ; 0 désactive la limite) et indique l'offset de ligne qui la poursuit ; utilisez `offset`/`limit` pour parcourir un fichier plus volumineux par pages.
- `MultiSelect` : sélectionner plusieurs éléments (fichiers, dossiers, cases à cocher), avec la touche Ctrl en option. Résout les labels en coordonnées en une seule fois lorsque des labels sont fournis.
- `MultiEdit` : saisir du texte dans plusieurs champs de saisie aux coordonnées indiquées. Résout les labels en coordonnées en une seule fois lorsque des labels sont fournis.
- `Clipboard` : lire ou définir le contenu du Presse-papiers Windows.
- `Process` : lister les processus en cours d'exécution ou les arrêter par PID ou par nom.
- `Notification` : envoyer une notification toast Windows avec `title` et `message`, et un `app_id` facultatif (AppUserModelID Windows) pour l'attribuer à une autre application. Voir ci-dessous.
- `Registry` : lire, écrire, supprimer ou lister des valeurs et des clés du Registre Windows.

### Notifications toast

`Notification` n'a besoin que de `title` et `message` :

```json
{
  "name": "Notification",
  "arguments": {
    "title": "Windows-MCP",
    "message": "Task complete"
  }
}
```

Windows n'affiche le toast d'un programme de bureau que sous un AppUserModelID enregistré,
comme l'AppID d'une application du menu Démarrer. Sans `app_id` (ou avec une valeur vide), le toast est envoyé en tant que
Windows PowerShell, dont le raccourci du menu Démarrer est fourni avec Windows 10 et 11 : `{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe`.
Windows PowerShell est aussi le programme qui envoie le toast, et le serveur n'enregistre
rien. Si les notifications de Windows PowerShell sont désactivées dans les Paramètres Windows,
passez un autre `app_id`.

Pour attribuer le toast à une autre application, passez son AppUserModelID dans `app_id`. Pour trouver
les ID sur la machine cible, exécutez ceci dans PowerShell (ou via l'outil `PowerShell`) :

```powershell
Get-StartApps | Select-Object Name, AppID
```

Utilisez la valeur `AppID`, et non le nom d'affichage de l'application. Par exemple, si la liste contient
`Microsoft.Windows.Explorer`, un appel d'outil MCP est :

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


## 🤝 Restons en contact
Restez informé et rejoignez notre communauté :

- 📢 Suivez-nous sur [X](https://x.com/CursorTouch) pour les dernières nouvelles et mises à jour

- 💬 Rejoignez notre [communauté Discord](https://discord.com/invite/Aue9Yj2VzS)

## Historique des étoiles

[![Star History Chart](https://star-history.dera.page/svg?repos=CursorTouch/Windows-MCP&type=Date)](https://star-history.dera.page/#CursorTouch/Windows-MCP&Date)

## 🛠️ Mainteneurs

- [@Jeomon](https://github.com/Jeomon) — créateur
- [@tanishqbaweja](https://github.com/tanishqbaweja) — mainteneur
- [@CJstate](https://github.com/CJstate) — mainteneur
- [@thirawat27](https://github.com/thirawat27) — mainteneur

## 👥 Contributeurs

Merci à toutes les personnes formidables qui ont contribué à Windows-MCP ! 🎉

<a href="https://github.com/CursorTouch/Windows-MCP/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=CursorTouch/Windows-MCP" />
</a>

Nous apprécions chaque contribution, qu'il s'agisse de code, de documentation, de signalements de bogues ou de suggestions de fonctionnalités. Vous souhaitez contribuer ? Consultez nos [règles de contribution](CONTRIBUTING.md) !

## 🔒 Sécurité

**Important** : Windows-MCP fonctionne avec un accès complet au système et peut effectuer des opérations irréversibles. Lisez attentivement nos consignes de sécurité détaillées avant tout déploiement.

Pour des informations de sécurité détaillées, notamment :
- les évaluations des risques propres à chaque outil
- les recommandations de déploiement
- les procédures de signalement des vulnérabilités
- les consignes de conformité et d'audit

Lisez notre [politique de sécurité](SECURITY.md).

## 📊 Télémétrie

Windows-MCP collecte des données d'utilisation pour aider à améliorer le serveur MCP. Aucune information personnelle, aucun argument d'outil et aucune sortie ne sont suivis.

Pour désactiver la télémétrie, définissez `ANONYMIZED_TELEMETRY` sur `false` dans la configuration de votre client MCP :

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

Consultez la section [Variables d'environnement](#-environment-variables) pour la liste complète des options configurables.

Pour savoir en détail quelles données sont collectées et comment elles sont traitées, consultez la section [Télémétrie et confidentialité des données](SECURITY.md#telemetry-and-data-privacy) de notre politique de sécurité.

## 📝 Limitations

- La sélection de passages précis du texte d'un paragraphe, car le MCP s'appuie sur l'arborescence d'accessibilité (a11y). (⌛ En cours.)
- `Type-Tool` est conçu pour saisir du texte, et non pour programmer dans un IDE, car il saisit le programme d'un seul bloc dans un fichier. (⌛ En cours.)
- Ce serveur MCP ne permet pas de jouer à des jeux vidéo 🎮.

## 🪪 Licence

Ce projet est distribué sous licence MIT ; consultez le fichier [LICENSE](LICENSE.md) pour plus de détails.

## 🙏 Remerciements

Un grand merci aux mainteneurs et contributeurs de ces bibliothèques pour leur travail remarquable et leur esprit open source.

## 🤝Contribuer

Les contributions sont les bienvenues ! Consultez [CONTRIBUTING](CONTRIBUTING.md) pour les instructions d'installation et les règles de développement.

Fait avec ❤️ par [CursorTouch](https://github.com/CursorTouch)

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
