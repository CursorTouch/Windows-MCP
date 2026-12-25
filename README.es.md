<div align="center">
  <h1>🪟 Windows-MCP</h1>

  <p>
    <a href="README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.ja.md">日本語</a> | <a href="README.ko.md">한국어</a> | Español | <a href="README.pt-BR.md">Português (Brasil)</a> | <a href="README.de.md">Deutsch</a> | <a href="README.fr.md">Français</a> | <a href="README.ru.md">Русский</a> | <a href="README.ar.md">العربية</a> | <a href="README.th.md">ไทย</a>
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

> Esta es una traducción de [README.md](README.md). Si difieren, el README en inglés es la versión actualizada.

**Windows-MCP** es un proyecto ligero y de código abierto que integra agentes de IA con el sistema operativo Windows. Como servidor MCP, conecta los LLM con el sistema operativo Windows y permite a los agentes realizar tareas como **navegar por archivos, controlar aplicaciones, interactuar con la UI, hacer pruebas de QA** y mucho más.

mcp-name: io.github.CursorTouch/Windows-MCP

## Novedades
- Windows-MCP alcanzó `2M+ Users` en [Extensiones de Claude Desktop](https://claude.ai/directory). 
- Prueba [🪟Windows-Use](https://pypi.org/project/windows-use/), un agente creado con Windows-MCP.
- Windows-MCP ya está disponible en [PyPI](https://pypi.org/project/windows-mcp/) (por lo que admite `uvx windows-mcp`)
- Windows-MCP se agregó al [MCP Registry](https://github.com/modelcontextprotocol/registry)

### Sistemas operativos compatibles

- Windows 10
- Windows 11

El paquete actual requiere Python 3.14+, que [admite Windows 10 y versiones posteriores](https://docs.python.org/3.14/using/windows.html#supported-versions). La instalación actual no admite versiones anteriores de Windows.

## 🎥 Demostraciones

<https://github.com/user-attachments/assets/d0e7ed1d-6189-4de6-838a-5ef8e1cad54e>

<https://github.com/user-attachments/assets/d2b372dc-8d00-4d71-9677-4c64f5987485>

## ✨ Características principales

- **Integración nativa con Windows**  
  Interactúa de forma nativa con los elementos de la UI de Windows, abre aplicaciones, controla ventanas, simula la entrada del usuario y mucho más.

- **Usa cualquier LLM (visión opcional)**
   A diferencia de muchas herramientas de automatización, Windows-MCP no depende de técnicas tradicionales de visión artificial ni de modelos ajustados específicos; funciona con cualquier LLM, lo que reduce la complejidad y el tiempo de configuración.

- **Amplio conjunto de herramientas para la automatización de la UI**  
  Incluye herramientas para operaciones básicas de teclado y mouse, y para capturar el estado de las ventanas y de la UI.

- **Ligero y de código abierto**  
  Dependencias mínimas y configuración sencilla, con todo el código fuente disponible bajo la licencia MIT.

- **Personalizable y ampliable**  
  Adapta o amplía fácilmente las herramientas según tus necesidades de automatización o de integración con IA.

- **Interacción en tiempo real**  
  La latencia habitual entre acciones (por ejemplo, de un clic del mouse al siguiente) es de **0,2 a 0,5 s**, y puede variar ligeramente según el número de aplicaciones activas, la carga del sistema y la velocidad de inferencia del LLM.

- **Modo DOM para la automatización del explorador**  
  Modo especial `use_dom=True` de State-Tool que se centra exclusivamente en el contenido de la página web y filtra los elementos de la UI del explorador para una automatización web más limpia y eficiente. Compatible con Chrome, Edge y Firefox (Firefox usa IAccessible2 como alternativa, ya que no expone `RootWebArea` a través de UIA).

## 🛠️Instalación

**Nota:** La primera vez que instales este servidor MCP puede tardar uno o dos minutos, porque se instalan las dependencias de `pyproject.toml`. En la primera ejecución puede que el servidor agote el tiempo de espera; ignóralo y reinícialo.

### Requisitos previos

- Python 3.14+
- UV (administrador de paquetes) de Astral; instálalo con `pip install uv` o `curl -LsSf https://astral.sh/uv/install.sh | sh`
- La herramienta `App` resuelve tanto los nombres para mostrar localizados del menú Inicio como los nombres internos de las aplicaciones; no es necesario que el idioma para mostrar de Windows sea el inglés.

### Ejecutar al iniciar sesión

Ejecuta el servidor directamente cuando lo necesites:

```shell
uvx windows-mcp serve
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

Instálalo como tarea en segundo plano que se inicia ahora y cada vez que inicias sesión:

```shell
windows-mcp install

# Or choose the HTTP transport and bind address explicitly
windows-mcp install --transport sse --host 127.0.0.1 --port 8000
```

Esto crea una tarea programada por usuario llamada `windows-mcp-server` y un script contenedor en
`~/.windows-mcp/start-server.cmd`. Usa `windows-mcp uninstall` para quitarla. Los registros se escriben
en `~/.windows-mcp/server.log` y `~/.windows-mcp/server.error.log`.

<details>
  <summary>Instalar en Claude Desktop</summary>

  1. Instala [Claude Desktop](https://claude.ai/download).

```shell
npm install -g @anthropic-ai/mcpb
```

  2. Configura el servidor MCP.

  **Opción A: Instalar desde PyPI (recomendado)**
  
  Usa `uvx` para ejecutar la versión más reciente directamente desde PyPI.

  Agrega esto a tu `claude_desktop_config.json`:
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

  **Opción B: Instalar desde el código fuente**

  1. Clona el repositorio:
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. Agrega esto a tu `claude_desktop_config.json`:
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
  3. Reinicia Claude Desktop por completo y comprueba que el servidor aparece en la lista de herramientas MCP.

  **Claude Desktop MSIX (Microsoft Store)**

  La versión de Claude Desktop empaquetada como MSIX (la versión de Microsoft Store) virtualiza `%APPDATA%`. Esto provoca dos problemas principales:
  1. El archivo de configuración se encuentra en: `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json` (no en `%APPDATA%\Claude\`).
  2. La instalación automática desde el "Claude Directory" fallará, porque la variable `${__dirname}` se resuelve en la ruta incorrecta (no virtualizada).

  **Para configurar Windows-MCP en la versión de Claude de Microsoft Store:**
  
  Debes editar manualmente el archivo de configuración. Ten en cuenta que las aplicaciones Electron del espacio aislado de MSIX no heredan el `PATH` del sistema, así que debes usar la **ruta absoluta completa** de `uvx.exe` (o `uv.exe`).

  **Opción A: Usar el ejecutable preinstalado**

  1. En un terminal, ejecuta `uv tool install windows-mcp`.
  2. Usa el ejecutable generado en tu configuración:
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

  **Opción B: Usar uvx**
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

  **Opción C: Instalar desde el código fuente**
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

  Reemplaza `<user>` por tu nombre de usuario de Windows. Para encontrar las rutas correctas, ejecuta `where uvx`, `where windows-mcp` o `where uv`. Cierra Claude Desktop por completo (bandeja del sistema → Quit) y vuelve a abrirlo después de guardar la configuración.

  Para solucionar otros problemas de integración con Claude Desktop, consulta la [documentación de MCP](https://modelcontextprotocol.io/quickstart/server#claude-for-desktop-integration-issues).
</details>

<details>
  <summary>Instalar en Perplexity Desktop</summary>

  1. Instala [Perplexity Desktop](https://apps.microsoft.com/detail/xp8jnqfbqh6pvf).
  2. Abre Perplexity Desktop y ve a `Settings -> Connectors -> Add Connector -> Advanced`.
  3. Escribe `Windows-MCP` como nombre y pega una de las siguientes configuraciones.


  **Opción A: Instalar desde PyPI (recomendado)**

  ```json
  {
    "command": "uvx",
    "args": [
      "windows-mcp",
      "serve"
    ]
  }
  ```

  **Opción B: Instalar desde el código fuente**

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

  4. Haz clic en `Save` y, si es necesario, reinicia Perplexity Desktop.

Para solucionar otros problemas de integración con Perplexity Desktop, consulta el [soporte de MCP de Perplexity](https://www.perplexity.ai/help-center/en/articles/11502712-local-and-remote-mcps-for-perplexity). La documentación incluye consejos útiles para revisar los registros y resolver problemas habituales.
</details>

<details>
  <summary> Instalar en Gemini CLI</summary>

  1. Instala Gemini CLI.

```shell
npm install -g @google/gemini-cli
```

  2. Abre `%USERPROFILE%/.gemini/settings.json`.
  3. Agrega la configuración de `windows-mcp` y guárdala.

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
*Nota: Para ejecutarlo desde el código fuente, reemplaza el comando por `uv` y los argumentos por `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

  4. Reinicia Gemini CLI.
</details>

<details>
  <summary>Instalar en Qwen Code</summary>
  1. Instala Qwen Code.

```shell
npm install -g @qwen-code/qwen-code@latest
```
  2. Abre `%USERPROFILE%/.qwen/settings.json`.
  3. Agrega la configuración de `windows-mcp` y guárdala.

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
*Nota: Para ejecutarlo desde el código fuente, reemplaza el comando por `uv` y los argumentos por `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

  4. Reinicia Qwen Code.
</details>

<details>
  <summary>Instalar en Codex (CLI y aplicación de escritorio)</summary>
  1. Instala Codex CLI, o salta este paso si usas la aplicación de escritorio de Codex.

```shell
npm install -g @openai/codex
```
  2. Abre `%USERPROFILE%/.codex/config.toml`.
  3. Agrega la configuración de `windows-mcp` y guárdala.

```toml
[mcp_servers.windows-mcp]
command="uvx"
args=[
  "windows-mcp",
  "serve"
]
startup_timeout_sec=60
```
*Nota: Para ejecutarlo desde el código fuente, reemplaza el comando por `uv` y los argumentos por `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

*Nota: Codex CLI, la aplicación de escritorio y la extensión de IDE comparten esta configuración, así que basta con configurarla una vez. Por defecto, Codex espera solo 10 segundos a que arranque un servidor y el primer inicio con `uvx` descarga dependencias, por lo que conviene mantener `startup_timeout_sec`.*

  4. Reinicia Codex CLI o la aplicación de escritorio.
</details>

<details>
  <summary>Instalar en Autohand Code</summary>

  Agrega el servidor stdio publicado desde un terminal de Windows:

  ```shell
  autohand mcp add windows-mcp uvx windows-mcp serve
  ```

  Agrega `--scope project` después de `add` para guardar la configuración del servidor en el proyecto actual. Consulta [Autohand Code](https://github.com/autohandai/code-cli/) para ver los detalles actuales de instalación y de la CLI.
</details>

<details>
  <summary>Instalar en Claude Code</summary>

  1. Instala [Claude Code](https://code.claude.com/docs/en/setup):

```shell
npm install -g @anthropic-ai/claude-code
```

  2. Configura el servidor:

  **Opción A: Instalar desde PyPI (recomendado)**

  Usa `uvx` para ejecutar la versión más reciente directamente desde PyPI.

  ```shell
  claude mcp add --transport stdio windows-mcp -- uvx windows-mcp serve
  ```

  **Opción B: Instalar desde el código fuente**

  1. Clona el repositorio:
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. Ejecuta el siguiente comando en tu terminal:
  ```shell
  claude mcp add --transport stdio windows-mcp -- uv --directory "<path>" run windows-mcp serve
  ```

  *Nota: Para que el servidor esté disponible en todos los proyectos, agrega `--scope user` al comando.*

  3. Vuelve a ejecutar Claude Code en el terminal. ¡Disfrútalo! 🥳

  **Nota:** En Windows, si aparecen errores "Connection closed", usa la ruta completa de `uvx.exe`:

  ```shell
  claude mcp add --transport stdio windows-mcp -- C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve
  ```

  Para comprobar que el servidor está registrado, ejecuta `claude mcp list`. Dentro de Claude Code, usa `/mcp` para ver el estado del servidor.

  **Tiempo de espera de inicio.** Claude Code espera 30 segundos a que se inicie un servidor MCP (`MCP_TIMEOUT`). El primer inicio con `uvx` descarga e instala las dependencias, y en un equipo ocupado o analizado por el antivirus incluso un inicio en caliente puede tardar entre 15 y 30 segundos, por lo que el servidor puede aparecer como fallido en `/mcp`. Preinstálalo con `uv tool install windows-mcp` y registra `windows-mcp.exe serve`, o bien aumenta el tiempo de espera antes de iniciar Claude Code:

  ```powershell
  $env:MCP_TIMEOUT = "120000"; claude
  ```

  **Variables de entorno.** Pasa la configuración con `--env`, por ejemplo para desactivar la telemetría:

  ```shell
  claude mcp add --transport stdio --env ANONYMIZED_TELEMETRY=false windows-mcp -- uvx windows-mcp serve
  ```

  **Resultados grandes.** Claude Code avisa cuando el resultado de una herramienta supera los 10.000 tokens y lo limita a 25.000 (`MAX_MCP_OUTPUT_TOKENS`); el texto de más de 50.000 caracteres se guarda en un archivo, excepto en `Snapshot`, que permite hasta 100.000 caracteres en línea. Prefiere `Screenshot` a `Snapshot` cuando solo necesites ver la pantalla, pasa `region` o `display` para capturar menos y reduce `WINDOWS_MCP_MAX_TREE_ELEMENTS` si los árboles de la UI son demasiado grandes.

  **WSL (Subsistema de Windows para Linux)**

  Si ejecutas Claude Code desde WSL, el servidor MCP debe seguir ejecutándose en el lado de Windows (necesita las API de Windows para la automatización de la UI). Usa `powershell.exe` como comando para conectar WSL y Windows:

  1. Instala `uv` en **Windows** (desde un terminal de PowerShell):
  ```powershell
  irm https://astral.sh/uv/install.ps1 | iex
  ```

  2. Desde tu **terminal de WSL**, registra el servidor:
  ```shell
  claude mcp add windows-mcp --transport stdio -s user -- powershell.exe -Command "C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve"
  ```

  Reemplaza `<user>` por tu nombre de usuario de Windows. La marca `-s user` hace que el servidor esté disponible en todos los proyectos.

  3. Reinicia Claude Code y compruébalo con `/mcp`.
</details>

## Agent Skills / Plugin Marketplace

Este repositorio incluye un complemento de skills independiente del agente llamado `windows-mcp` en `plugins/windows-mcp`, listado desde el marketplace genérico en `.agents/plugins/marketplace.json`. Claude Code y Codex son ejemplos admitidos; cualquier agente que entienda ese formato de marketplace puede instalar el mismo complemento.

### Claude Code

Dentro de Claude Code, añade este repositorio como marketplace de complementos y luego instala el complemento `windows-mcp` desde `/plugin`:

```shell
/plugin marketplace add CursorTouch/Windows-MCP
```

### Codex

```shell
codex plugin marketplace add CursorTouch/Windows-MCP
codex plugin add windows-mcp@windows-mcp
```

Cuando este repositorio es tu directorio de trabajo, Codex también descubre `.agents/plugins/marketplace.json` automáticamente.

---

## 🖥️ Ejecutar Windows-MCP

Windows-MCP se ejecuta directamente en tu equipo Windows y expone sus herramientas al cliente MCP conectado.

```shell
# Runs with stdio transport (default)
uvx windows-mcp serve

# Or with SSE/Streamable HTTP for network access
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

Puedes establecer variables de entorno opcionales para personalizar el comportamiento; consulta [Variables de entorno](#-environment-variables) más abajo.

### Seguridad para el acceso remoto

Para el acceso por red, habilita la autenticación y TLS:

```shell
windows-mcp serve --transport sse --host 0.0.0.0 \
  --auth-key "your_secret_token" \
  --ip-allowlist "203.0.113.0/24" \
  --ssl-certfile cert.pem --ssl-keyfile key.pem
```

Consulta [🔐 Seguridad y control de acceso](#-security--access-control) para ver todas las opciones.

### Opciones de transporte

| Transporte | Comando | Caso de uso |
|---|---|---|
| `stdio` (predeterminado) | `serve --transport stdio` | Conexión directa desde clientes MCP como Claude Desktop, Cursor, etc. |
| `sse` | `serve --transport sse --host HOST --port PORT` | Accesible por red mediante Server-Sent Events |
| `streamable-http` | `serve --transport streamable-http --host HOST --port PORT` | Accesible por red mediante streaming HTTP (recomendado para producción) |

---

<a name="-security--access-control"></a>

## 🔐 Seguridad y control de acceso

### Autenticación
```shell
windows-mcp serve --transport sse --host 0.0.0.0 --auth-key "your_token"
```
Exige el encabezado `Authorization: Bearer your_token` en todas las solicitudes.

### Lista de IP permitidas
```shell
windows-mcp serve --auth-key "token" --ip-allowlist "203.0.113.0/24,198.51.100.5"
```
Restringe las conexiones a los intervalos CIDR indicados. Bloquea de forma predeterminada las IP privadas y de bucle invertido.

### Orígenes CORS

De forma predeterminada, **no se emiten encabezados CORS**. Los exploradores bloquean las solicitudes entre orígenes mediante su propia directiva del mismo origen (Same-Origin Policy), por lo que ningún sitio web arbitrario puede llegar al plano de control de MCP aunque el servidor esté en `localhost`. La validación del encabezado Host (protección contra DNS rebinding) también se aplica automáticamente según la dirección de enlace.

Si necesitas que un cliente MCP basado en el explorador llegue al servidor, actívalo con una lista explícita de orígenes permitidos:

```shell
windows-mcp serve --cors-origins "https://my-client.example.com,https://other.example.com"
```

Solo los orígenes de la lista reciben encabezados `Access-Control-Allow-Origin`; el explorador rechaza el resto de las solicitudes entre orígenes. La variable de entorno equivalente es `WINDOWS_MCP_CORS_ORIGINS`.

### Selección de herramientas
Todas las herramientas están habilitadas de forma predeterminada. Usa `--tools` para permitir solo herramientas concretas o `--exclude-tools` para bloquear algunas.

```shell
windows-mcp serve --tools "Screenshot,Click,Snapshot"   # Enable only these tools
windows-mcp serve --exclude-tools "PowerShell,Registry" # Disable specific tools
```

Los nombres de herramientas no distinguen mayúsculas de minúsculas. Un nombre que no coincide con ninguna herramienta detiene el servidor con un error que enumera los nombres de las herramientas.

### TLS/HTTPS
```shell
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes

windows-mcp serve --ssl-certfile cert.pem --ssl-keyfile key.pem
```

### OAuth 2.0 + PKCE

Para clientes MCP que usan OAuth (por ejemplo, Claude Desktop) en lugar de una clave de API estática:

```shell
windows-mcp serve --transport streamable-http --host 0.0.0.0 \
  --ssl-certfile ~/.windows-mcp/cert.pem \
  --ssl-keyfile  ~/.windows-mcp/key.pem \
  --oauth-client-id my-client \
  --oauth-client-secret my-secret
```

**Configuración de Claude Desktop:**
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

El servidor OAuth expone:
- `GET /.well-known/oauth-authorization-server` — metadatos del servidor (RFC 8414)
- `GET /oauth/authorize` — Authorization Code + PKCE (se requiere `S256`)
- `POST /oauth/token` — intercambio de tokens (se requiere el secreto de cliente)
- `POST /oauth/register` — deshabilitado; los clientes deben aprovisionarse previamente

El registro dinámico de clientes está deshabilitado. Los URI de redirección deben ser únicamente `http(s)` de bucle invertido.
La clave de autenticación y OAuth pueden coexistir: ambos se aceptan como tokens Bearer válidos.

### Archivo de configuración (`~/.windows-mcp/config.toml`)

En lugar de pasar opciones cada vez, guarda tu configuración en `~/.windows-mcp/config.toml`. Las opciones de la CLI siempre prevalecen sobre los valores del archivo de configuración.

**Orden de búsqueda:**
1. `--config /path/to/config.toml`
2. `~/.windows-mcp/config.toml`

**stdio** — solo local, no requiere seguridad:
```toml
[server]
transport = "stdio"
```

**SSE** — acceso por red con autenticación y restricción de IP:
```toml
[server]
transport = "sse"
host      = "0.0.0.0"
port      = 8000
auth_key  = "your-secret-key"

[security]
ip_allowlist = ["192.168.1.0/24"]
```

**Streamable HTTP** — con autenticación, TLS y exclusión de herramientas:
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

Coloca los archivos del certificado y de la clave en el mismo directorio:

```
~/.windows-mcp/
├── config.toml
├── cert.pem
└── key.pem
```

Genera un certificado autofirmado directamente en ese directorio:

```shell
mkdir -p ~/.windows-mcp
openssl req -x509 -newkey rsa:4096 \
  -keyout ~/.windows-mcp/key.pem \
  -out ~/.windows-mcp/cert.pem \
  -days 365 -nodes
```

### Idioma de las descripciones de herramientas

Las instrucciones del servidor, las descripciones de las herramientas y los dos avisos en pantalla
(la notificación «La IA está controlando este equipo» y el cuadro de diálogo de confirmación del control)
están en inglés de forma predeterminada. Establece `language` en `auto` para seguir el idioma para mostrar
de Windows cuando Windows-MCP incluye una traducción para él, o en una etiqueta como `zh-CN`; lo que no esté
traducido se queda en inglés. Los títulos de ventana, los botones y el resto del texto en pantalla siempre los proporciona Windows en su propio idioma.

```toml
[server]
language = "auto"   # default is "en"; "auto" follows the Windows display language, or use a tag such as "zh-CN"
```

También está disponible como variable de entorno `WINDOWS_MCP_LANGUAGE`, como opción `--language`
y como opción "Tool Description Language" de la extensión de Claude Desktop. La opción de la CLI prevalece
sobre la variable, y la variable sobre `config.toml`; una variable vacía cuenta como no establecida.
El inglés sigue siendo el valor predeterminado hasta que hablantes nativos revisen las traducciones (por ahora solo se ha revisado el chino).

Las traducciones se encuentran en `src/windows_mcp/language/`, un archivo JSON por idioma, con el nombre
de la parte de idioma de la etiqueta (`en.json`, `zh.json`). Cada archivo enumera `variants`; una
variante indica las etiquetas de Windows a las que sirve y contiene `instructions` y `tools` (la
`description` de cada herramienta y `params` para las descripciones de los parámetros). `"*"` sirve a todas las etiquetas del
idioma que ninguna variante enumera, de modo que `en.json` cubre en-US, en-GB y el resto:

```json
{
  "language": "zh",
  "variants": [
    {"tags": ["zh-CN", "zh-SG"], "instructions": "…", "tools": {"Click": {"description": "…"}}},
    {"tags": ["zh-TW", "zh-HK", "zh-MO"], "instructions": "…", "tools": {"Click": {"description": "…"}}}
  ]
}
```

Una variante puede traducir solo una parte del texto: el resto procede de la variante `"*"`
del archivo y, después, de `en.json`. Un archivo sin `"*"` (el chino, cuyas variantes son
escrituras distintas) envía directamente al inglés las etiquetas que no enumera. `en.json` es el
inglés que registra el código, y una prueba falla si ambos difieren, así que actualízalo con cualquier
cambio en la descripción de una herramienta o en las instrucciones del servidor. Las traducciones no se comprueban
frente a cambios posteriores en inglés, así que actualízalas en el mismo cambio o indica en la solicitud
de incorporación de cambios (pull request) cuáles siguen describiendo el texto antiguo.

Se incluyen traducciones al chino (simplificado: zh-CN, zh-SG; tradicional: zh-TW, zh-HK,
zh-MO), japonés, coreano, español, portugués (de Brasil, que también se usa para pt-PT), alemán,
francés y ruso. Se redactaron sin revisión de hablantes nativos, así que las correcciones
son bienvenidas, sobre todo en los nombres de Windows que aparecen en pantalla, como el comando "Move to front"
del menú Inicio, que ninguna traducción pudo confirmar.

<a name="desktop-control"></a>

### Control del escritorio

El control del escritorio está habilitado de forma predeterminada con la directiva **relaxed**: las
acciones directas sobre el escritorio están controladas, mientras que las herramientas en segundo plano pueden ejecutarse mientras usas el equipo.
Configúralo en `~/.windows-mcp/config.toml` (o deshabilítalo por completo con `enabled = false`):

```toml
[control]
enabled = true
policy = "relaxed"
idle_timeout_seconds = 10.0
consent_countdown_seconds = 10
```

O invalídalo para un solo inicio del servidor MCP:

```shell
windows-mcp serve --no-control
windows-mcp serve --control --control-idle-timeout 3
windows-mcp serve --control-policy strict
```

En los argumentos de inicio de tu cliente MCP, coloca estas opciones después de `serve`.
La prioridad es CLI > variable de entorno > TOML > valor predeterminado. `--control` puede
invalidar explícitamente `enabled = false`. El tiempo de espera acepta segundos positivos finitos
(incluidas fracciones); cero no deshabilita el control. El valor predeterminado sigue siendo 10 segundos.

Reinicia el proceso del servidor Windows-MCP después de cambiar esta configuración. No hay
recarga en caliente ni herramienta de configuración para la IA. `ControlStatus` indica los valores efectivos de `enabled`,
`policy` e `idle_timeout_seconds`, con el estado `disabled` cuando el control está desactivado.

Deshabilitar el control desactiva la restricción por propiedad, la protección de la entrada física, la supervisión
de la recuperación del control y el indicador de control. Las herramientas siguen disponibles y serializadas, y se
mantiene la liberación de las teclas y botones inyectados. Las acciones de la IA en el escritorio pueden entonces interferir con tu
propia entrada; los scripts de PowerShell también pueden manejar la UI. La configuración independiente del destello de captura
de pantalla no cambia. Cuando el control está habilitado, el temporizador de inactividad se reinicia con la entrada
física, así que acortarlo no permite llamadas controladas mientras sigues usando el equipo.

Antes de que la IA inicie un nuevo periodo de control, los bordes de la pantalla se vuelven ámbar y un cuadro de diálogo
hace una cuenta atrás desde `consent_countdown_seconds`. **Allow now** inicia el control de inmediato,
y la entrada del primer segundo posterior (al apartar la mano del mouse) no recupera el
escritorio; la tecla de acceso rápido de recuperación sí lo hace. **Deny** (o cerrar el cuadro de diálogo) rechaza la llamada con `CONTROL_DENIED`, y una
cuenta atrás sin respuesta inicia el control, de modo que las ejecuciones desatendidas siguen funcionando. Si usas el
mouse o el teclado durante la cuenta atrás sin responder, conservas el control y la
llamada devuelve `USER_CONTROL`. El consentimiento dura hasta que recuperas el escritorio; las llamadas posteriores de la IA
no vuelven a preguntar, aunque el agente libere el control. El aviso también aparece mientras
usas el equipo, en lugar de un `USER_CONTROL` silencioso. Después de denegarlo, de ignorarlo
mientras trabajas o de recuperar el escritorio de la IA, las llamadas devuelven `USER_CONTROL` sin
preguntar hasta que hayas estado inactivo durante `idle_timeout_seconds`. Establece
`consent_countdown_seconds = 0` (0–60) para iniciar el control sin preguntar.

Durante el control de la IA, los movimientos pequeños del mouse siguen bloqueados sin pausar la
herramienta en curso. La recuperación con el mouse suma la longitud de cada movimiento relativo de entrada sin procesar (raw input),
incluido el movimiento de ida y vuelta, hasta que alcanza 500 unidades de dispositivo de forma predeterminada.
Una pausa de 0,5 segundos sin movimiento inicia un nuevo segmento; cambiar de dispositivo o
iniciar un nuevo periodo de control también pone a cero el total. Establece `control.mouse_takeover_units`
en el TOML para cambiar el umbral (40–2000) y luego reinicia el servidor. Son unidades de
dispositivo, no píxeles de pantalla. Los dispositivos que no proporcionan entrada sin procesar relativa
identificable, como algunos paneles táctiles y dispositivos de entrada remota, deben usar
`Ctrl+Alt+Shift+Backspace` para recuperar el control. La configuración heredada `mouse_takeover_pixels`
se sigue aceptando por compatibilidad, pero ya no afecta a la recuperación del control.

### Directivas de control del escritorio

| Directiva | Operaciones que requieren la propiedad del escritorio |
|---|---|
| `relaxed` (A, predeterminada) | Entrada directa: Click, Type, Scroll, Move, Shortcut, MultiSelect, MultiEdit; `switch` y `resize` de App. |
| `balanced` (B) | Todo lo de A, más PowerShell, Notification, `launch`/`launch_executable` de App, `kill` de Process y `set` de Clipboard. |
| `strict` (C) | Todas las herramientas excepto ControlStatus, igual que el comportamiento de control anterior. |

Las herramientas FileSystem, Registry, Snapshot, Screenshot, Scrape, Wait, WaitFor, DisplayInventory,
`list` de Process y `get` de Clipboard no requieren la propiedad en A ni en B. Esta clasificación
se refiere a la interferencia con el escritorio, no a los permisos ni a la seguridad de los datos. PowerShell puede seguir
manejando la UI, y las operaciones de archivos y del Registro pueden tener otros efectos secundarios.

Las llamadas no controladas no adquieren la concesión del escritorio, no activan su indicador
ni esperan su bloqueo de herramientas. Las restricciones de recursos existentes se siguen aplicando: las operaciones de UI Automation
comparten un proceso de trabajo dedicado, así que un WaitFor largo puede retrasar otras operaciones de UIA.
El destello de captura de pantalla independiente no cambia. `--no-control` mantiene la serialización existente
de todas las herramientas e invalida las comprobaciones de propiedad de la directiva.

En el modo relaxed, los agentes deben preferir el trabajo en segundo plano y coordinar con el usuario las
interferencias conocidas con el escritorio. Deben obtener permiso antes de interrumpir a sabiendas un
proceso del usuario o de tomar el foco, reutilizando la autorización existente. Son pautas de uso de las herramientas,
no una aprobación aplicada por el servidor ni un seguimiento de la propiedad de los procesos. Clipboard sigue
usando el Portapapeles real de Windows; no se introduce ningún Portapapeles virtual.

Para colaboradores: las categorías de herramientas y las pocas excepciones específicas de cada modo se encuentran en
`src/windows_mcp/tools/control_policy.py`. Actualiza esa tabla al agregar herramientas o modos;
las pruebas de cobertura del registro detectan las omisiones. Las extensiones desconocidas usan, de forma conservadora,
el control. Mantén las decisiones de directiva fuera de las implementaciones de cada herramienta.

### Errores al posicionar el cursor

Si Windows rechaza `SetCursorPos`, las herramientas de entrada devuelven un error en lugar de indicar
que se completaron correctamente o de continuar con un clic o una entrada de texto en la ubicación incorrecta. Comprueba que
el servidor puede acceder al escritorio de entrada activo y si la aplicación de destino
se ejecuta con privilegios más altos. El error incluye el código de error de Windows cuando
está disponible; algunos errores no proporcionan un código de error extendido. Estas comprobaciones son sugerencias
de diagnóstico, no una determinación de la causa. Windows-MCP no se eleva a sí mismo.

### Asistente `auth`

Genera una clave de autenticación y guarda una configuración funcional en `~/.windows-mcp/config.toml`:

```shell
windows-mcp auth
```

Genera la autenticación y además un certificado TLS autofirmado:

```shell
windows-mcp auth --transport streamable-http --host 0.0.0.0 --port 8000 --with-tls
```

Este comando escribe la clave de autenticación en el archivo de configuración, puede generar `cert.pem` y `key.pem`, e imprime un ejemplo de configuración del cliente MCP para el transporte seleccionado.

### Protección contra SSRF
La herramienta `Scrape` bloquea: IP privadas, de bucle invertido y de vínculo local, credenciales en las URL y esquemas que no sean HTTP.

---

<a name="-environment-variables"></a>

## ⚙️ Variables de entorno

Todas las variables son opcionales salvo que se indique lo contrario. Establécelas con la clave `env` de `claude_desktop_config.json` (o con la configuración equivalente de tu cliente MCP).

### Screenshot y Snapshot

| Variable | Valor predeterminado | Descripción |
|---|---|---|
| `WINDOWS_MCP_SCREENSHOT_SCALE` | `1.0` | Factor de escala que se aplica a las capturas de pantalla antes de codificarlas. Acepta un número de punto flotante en el intervalo `0.1`–`1.0`. Las imágenes también se limitan de forma predeterminada a 1920x1080 (consulta `WINDOWS_MCP_MAX_IMAGE_SIZE`), y se aplica el menor de los dos factores: una captura de pantalla completa de una pantalla de 3840x2160 se devuelve a 1920x1080 con cualquier valor de `0.5` a `1.0` (2560x1440: cualquier valor de `0.75` a `1.0`), así que solo los valores más bajos la reducen; por ejemplo, `0.25` da 960x540 en 4K. Una `region` de 1160x140 con `0.75` se devuelve a 870x105. Redúcelo si las capturas siguen superando el límite de 1 MB de Claude Desktop para los resultados de herramientas. Cuando el límite reduce un valor que estableciste, se registra una advertencia una vez. |
| `WINDOWS_MCP_MAX_IMAGE_SIZE` | `1920x1080` | Imagen más grande que devuelven Screenshot y Snapshot, como `WIDTHxHEIGHT` (por ejemplo, `3840x2160`). Una captura más grande se reduce para ajustarse, y se aplica el menor entre este factor y `WINDOWS_MCP_SCREENSHOT_SCALE`. Establece `none` (o `off`, `0`) para quitar el límite, de modo que una pantalla 4K pueda capturarse a 1:1 con `WINDOWS_MCP_SCREENSHOT_SCALE=1.0`. Un PNG 4K a tamaño completo puede superar el límite de 1 MB de Claude Desktop para los resultados de herramientas. Un valor no válido se registra y se usa el valor predeterminado. |
| `WINDOWS_MCP_SCREENSHOT_BACKEND` | `auto` | Back-end de captura de pantalla. Valores aceptados: `auto` (prueba dxcam → mss → pillow en ese orden), `dxcam`, `mss`, `pillow`. Usa `mss` o `pillow` si `dxcam` no está disponible o da problemas con tu GPU. |
| `WINDOWS_MCP_DXCAM_IDLE_SECONDS` | `30` | Segundos que el back-end `dxcam` conserva la cámara de captura de una pantalla y su último fotograma (de 6 a 25 MB por pantalla) después de la última captura en ella. Las capturas consecutivas dentro de este intervalo reutilizan la cámara; después, ambos se liberan y la siguiente captura paga una única preparación de ~0,1 s. Si no se establece o está en blanco, se usa el valor predeterminado sin avisar. Un valor no numérico, `nan`/`inf` o un valor `<= 0` registra una advertencia y usa el valor predeterminado. Un valor superior al máximo del temporizador de la plataforma (unos 49,7 días) se limita a ese máximo con una advertencia. Se lee una vez al iniciar. |
| `WINDOWS_MCP_PROFILE_SNAPSHOT` | _(disabled)_ | Establécelo en `1`, `true`, `yes` u `on` para emitir registros de tiempos por etapa en las llamadas a Screenshot/Snapshot. Útil para diagnosticar capturas lentas. |
| `WINDOWS_MCP_DISABLE_FLASH` | _(disabled)_ | Establécelo en `1`, `true`, `yes` u `on` para suprimir el borde brillante rojo anaranjado que resalta brevemente el área capturada después de cada captura de pantalla. El destello se dibuja en una ventana transparente siempre visible *después* de la captura, por lo que nunca aparece en la imagen capturada. |
| `WINDOWS_MCP_MERGE_WORD_NODES` | activo en Chromium/Electron | Combina en un solo nodo las hojas `Word` adyacentes de la misma línea de texto. Está activo de forma predeterminada en las ventanas de Chromium y Electron, reconocidas por un nombre de clase de nivel superior que empieza por `Chrome_WidgetWin` o es igual a `Chrome_RenderWidgetHostHWND` (Chrome, Edge, VS Code, Cursor, Slack, Discord y aplicaciones similares). Esas aplicaciones pueden informar una palabra por glifo (cada carácter CJK se convierte en su propio nodo), lo que puede dominar la salida de `Snapshot`; al combinarlas se mantiene un nodo en el que se puede hacer clic por cada tramo de texto. En el resto de aplicaciones, incluidas Firefox y el Bloc de notas, permanece desactivado para poder hacer clic en una palabra concreta. `1`, `true`, `yes` u `on` combina en todas las ventanas; `0`, `false`, `no` u `off` deja cada palabra separada. Un valor no definido, vacío o no reconocido conserva este valor predeterminado. |

### Excluir procesos del recorrido de UI Automation

| Variable | Valor predeterminado | Descripción |
|---|---|---|
| `WINDOWS_MCP_EXCLUDE_PROCESSES` | _(none)_ | Nombres base de procesos, separados por comas, cuyas ventanas se excluyen de los metadatos de ventanas y del recorrido del árbol de UI Automation; por ejemplo, `Code.exe,Cursor.exe`. La coincidencia no distingue mayúsculas de minúsculas y es exacta: sin caracteres comodín ni expresiones regulares. Si no se establece o está vacío, se conserva el comportamiento actual. |

Algunas aplicaciones exponen árboles de accesibilidad que pueden volverse lentos o dejar de responder durante el recorrido de UI Automation. `Snapshot` y `WaitFor` pueden recorrer la ventana activa y otros identificadores de nivel superior seleccionados para la captura del árbol, por lo que un solo proveedor de accesibilidad problemático puede bloquear la captura.

Establece:

```text
WINDOWS_MCP_EXCLUDE_PROCESSES=Code.exe,Cursor.exe
```

Los nombres de procesos son nombres base de ejecutables separados por comas. Se comparan sin distinguir mayúsculas de minúsculas después de quitar los espacios en blanco del principio y del final; las entradas vacías se ignoran y los duplicados no causan problemas.

Una ventana se excluye *antes* de hacer cualquier llamada de UI Automation sobre ella, por lo que nunca se entra en su proveedor de accesibilidad durante la recopilación de Snapshot. Las ventanas excluidas se omiten de la lista de ventanas y de los metadatos de la ventana activa, además del árbol de accesibilidad, y no se notifican como capturas fallidas. Si la ventana en primer plano pertenece a un proceso excluido, no se notifica ninguna ventana activa. Si no se puede determinar el proceso propietario de una ventana, la ventana se consulta y se recorre como de costumbre.

Es un mecanismo de exclusión: una mitigación, no una solución completa para todas las formas de [#383](https://github.com/CursorTouch/Windows-MCP/issues/383). Solo omite los procesos que indiques; una ventana problemática que no hayas incluido puede seguir bloqueando una captura.

### Tiempos de espera de UI Automation

| Variable | Valor predeterminado | Descripción |
|---|---|---|
| `WINDOWS_MCP_UIA_CONNECTION_TIMEOUT_MS` | `2000` | Milisegundos que UI Automation espera para conectarse al proveedor de accesibilidad de una ventana antes de dar esa ventana por fallida. Entero positivo; cualquier otro valor usa el predeterminado. |
| `WINDOWS_MCP_UIA_TRANSACTION_TIMEOUT_MS` | `5000` | Milisegundos que puede tardar una sola llamada de UI Automation a un proveedor antes de fallar. Entero positivo; cualquier otro valor usa el predeterminado. |

Cuando una ventana deja de responder a UI Automation (su subproceso de UI está ocupado, interbloqueado o todavía iniciándose), `Snapshot`, `WaitFor` y las demás herramientas del árbol de la UI ahora omiten esa ventana después de un tiempo de espera. La ventana se notifica como captura fallida y se devuelve el resto del escritorio. Antes, la llamada esperaba hasta que la ventana se recuperaba y todas las llamadas posteriores a herramientas se ponían en cola detrás de ella. Aumenta estos valores solo si una aplicación necesita legítimamente más tiempo para una sola llamada de accesibilidad. Para dejar de recorrer una aplicación por completo, usa `WINDOWS_MCP_EXCLUDE_PROCESSES`.

### Configuración del control del escritorio

Si se pierde un evento de liberación física de una tecla o un botón, el monitor de entrada comprueba las pulsaciones
residuales después de la espera de inactividad configurada. Cinco muestras consecutivas con todo liberado, separadas
al menos 100 ms, borran los registros obsoletos. Una nueva entrada física o una tecla o un botón que se notifique como
pulsado reinicia la confirmación. Funciona en la medida de lo posible: un resultado cero de `GetAsyncKeyState`
cuenta como liberado incluso cuando Windows no puede proporcionar el estado; el muestreo
repetido filtra las lecturas transitorias, pero no puede distinguir un error persistente de la consulta.

| Variable | Valor predeterminado | Descripción |
|---|---|---|
| `WINDOWS_MCP_CONTROL` | `true` | Habilita la coordinación del control del escritorio. Establécelo en `false` para deshabilitarla. Equivale a `--control/--no-control`; requiere reiniciar. |
| `WINDOWS_MCP_CONTROL_POLICY` | `relaxed` | Directiva de control: `relaxed`, `balanced` o `strict`. Equivale a `--control-policy`; requiere reiniciar. |
| `WINDOWS_MCP_CONTROL_IDLE_TIMEOUT` | `10.0` | Espera de inactividad finita y positiva, en segundos. Equivale a `--control-idle-timeout`; requiere reiniciar. |

### Seguridad

| Variable | Valor predeterminado | Descripción |
|---|---|---|
| `WINDOWS_MCP_AUTH_KEY` | _(none)_ | Token Bearer requerido en todas las solicitudes HTTP. Alternativa a la opción de la CLI `--auth-key`. |
| `WINDOWS_MCP_IP_ALLOWLIST` | _(none)_ | Lista separada por comas de IP de cliente o intervalos CIDR permitidos (por ejemplo, `203.0.113.0/24,198.51.100.5`). Alternativa a la opción de la CLI `--ip-allowlist`. |
| `WINDOWS_MCP_CORS_ORIGINS` | _(none)_ | Lista separada por comas de los orígenes que pueden hacer solicitudes entre orígenes desde el explorador (por ejemplo, `https://my-client.example.com`). Si no se establece, no se emiten encabezados CORS. Alternativa a la opción de la CLI `--cors-origins`. |
| `WINDOWS_MCP_TOOLS` | _(all enabled)_ | Lista explícita, separada por comas, de las herramientas que se habilitan (por ejemplo, `Screenshot,Click,Snapshot`). Alternativa a la opción de la CLI `--tools`. |
| `WINDOWS_MCP_EXCLUDE_TOOLS` | _(none)_ | Lista separada por comas de las herramientas que se deshabilitan (por ejemplo, `PowerShell,Registry`). Alternativa a la opción de la CLI `--exclude-tools`. |
| `WINDOWS_MCP_SSL_CERTFILE` | _(none)_ | Ruta del archivo de certificado TLS (.pem) para HTTPS. Debe indicarse junto con `WINDOWS_MCP_SSL_KEYFILE`. |
| `WINDOWS_MCP_SSL_KEYFILE` | _(none)_ | Ruta del archivo de clave privada TLS (.pem) para HTTPS. Debe indicarse junto con `WINDOWS_MCP_SSL_CERTFILE`. |
| `WINDOWS_MCP_OAUTH_CLIENT_ID` | _(none)_ | Id. de cliente OAuth para los transportes HTTP. Debe indicarse junto con `WINDOWS_MCP_OAUTH_CLIENT_SECRET`. |
| `WINDOWS_MCP_OAUTH_CLIENT_SECRET` | _(none)_ | Secreto de cliente OAuth para los transportes HTTP. Debe indicarse junto con `WINDOWS_MCP_OAUTH_CLIENT_ID`. |
| `WINDOWS_MCP_STATELESS_HTTP` | `false` | Establécelo en `1`, `true`, `yes` u `on` para ejecutar `streamable-http` sin el estado de conexión `Mcp-Session-Id`. Útil para reconectarse después de reinicios y para implementaciones con escalado horizontal. |

### Telemetría

| Variable | Valor predeterminado | Descripción |
|---|---|---|
| `ANONYMIZED_TELEMETRY` | `true` | Establécelo en `false` para deshabilitar la telemetría de uso anónima. Nunca se recopilan datos personales, argumentos de herramientas ni salidas, sea cual sea esta configuración. |
| `POSTHOG_API_KEY` | Project default | Reemplaza la clave de escritura del proyecto de PostHog que se usa para la telemetría anónima. Establécela en una cadena vacía para omitir la inicialización del cliente de PostHog. |
| `POSTHOG_HOST` | `https://us.i.posthog.com` | Reemplaza el host de PostHog para la telemetría anónima, por ejemplo, para una implementación de PostHog autohospedada. |

### Depuración

| Variable | Valor predeterminado | Descripción |
|---|---|---|
| `WINDOWS_MCP_DEBUG` | `false` | Establécelo en `1`, `true`, `yes` u `on` para habilitar el modo de depuración, que establece el nivel de registro en DEBUG para obtener una salida detallada. También está disponible como la opción de la CLI `--debug`. |

### Idioma

| Variable | Valor predeterminado | Descripción |
|---|---|---|
| `WINDOWS_MCP_LANGUAGE` | `en` | Idioma de las descripciones de herramientas, las instrucciones del servidor y los avisos en pantalla: `en` mantiene el inglés, `auto` sigue el idioma para mostrar de Windows; también acepta una etiqueta como `zh-CN`. Las traducciones que faltan recurren al inglés. Prevalece sobre `[server] language` de `config.toml`; `--language` prevalece sobre ella, y un valor vacío cuenta como no establecido. Requiere reiniciar. |

### WatchDog

| Variable | Valor predeterminado | Descripción |
|---|---|---|
| `WINDOWS_MCP_WATCHDOG` | `false` | Establécelo en `on`, `1`, `true`, `yes` o `enabled` (sin distinguir mayúsculas de minúsculas) para ejecutar el watchdog de foco de UIA. Está desactivado de forma predeterminada porque su único efecto restante es el registro de depuración de los cambios de foco, y cuesta un subproceso en segundo plano. Cuando está habilitado, sondea `IUIAutomation.GetFocusedElement()` cada 0,25 s en su propio subproceso STA y notifica al servicio Tree solo cuando cambia el RuntimeId del elemento con el foco. Tras 5 COMError consecutivos, vuelve a crear el cliente de UIA, con espera exponencial. `PumpEvents` solo se ejecuta mientras haya un controlador de estructura o de propiedades registrado; la ruta de foco de producción no lo hace. En cualquier caso, el árbol de accesibilidad se crea a petición en cada llamada a una herramienta, así que el comportamiento de las herramientas no se ve afectado. |

**Ejemplo de `claude_desktop_config.json`:**

Local (sin seguridad):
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

Remoto (con autenticación + lista de IP permitidas + TLS):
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

## 🔨Herramientas MCP

El cliente MCP puede usar las siguientes herramientas para interactuar con Windows:

- `Click`: Hace clic en la pantalla en las coordenadas indicadas.
- `Type`: Escribe texto en un elemento (opcionalmente borra el texto existente).
- `Scroll`: Desplaza vertical u horizontalmente en la ventana o en regiones concretas.
- `Move`: Mueve el puntero del mouse o arrastra (con drag=True) hasta unas coordenadas. Para un arrastre
  determinista, establece `from_loc=[x, y]` con `drag=True` para presionar en un punto de inicio explícito y
  soltar en `loc` en una sola llamada a la herramienta. El parámetro opcional `duration` agrega un movimiento
  intermedio acotado. El arrastre no se admite en las superficies XAML del shell, como los iconos del menú Inicio y
  los botones anclados de la barra de tareas: ignoran la entrada de mouse sintetizada, así que el arrastre no hace
  nada sin avisar aunque la llamada se complete correctamente. Usa en su lugar los comandos de su menú contextual (`Move to front`,
  `Move left`, `Move right` en los iconos del menú Inicio).
- `Shortcut`: Presiona métodos abreviados de teclado (`Ctrl+c`, `Alt+Tab`, etc.).
- `Wait`: Hace una pausa durante el tiempo indicado.
- `WaitFor`: Espera hasta que aparezca un texto, una ventana activa, un elemento o un elemento con el foco, sondeando el estado de la UI dentro de una sola llamada a la herramienta.
- `ControlStatus`: Lee el propietario del control del escritorio y la espera de inactividad del usuario restante; `release=true` termina el control de la IA. Sigue disponible cuando la recuperación del control por parte del usuario bloquea nuevas llamadas a herramientas. El control de la IA no tiene límite de tiempo: una vez que una llamada controlada toma el escritorio, este permanece con la IA entre llamadas hasta que el agente lo libera, el usuario lo recupera o el servidor se detiene. `idle_timeout_seconds` es otra configuración: después de que el usuario recupere el escritorio, la IA solo puede volver a tomarlo cuando el usuario haya estado inactivo ese tiempo, y `wait_seconds` es el tiempo restante. La configuración del control se lee al iniciar el servidor y no se puede cambiar en tiempo de ejecución; establécela como se describe en [Control del escritorio](#desktop-control) y luego reinicia el servidor. Durante el control de la IA, un borde visible y un resplandor del cursor con la etiqueta `AI` indican la propiedad, y cada clic de la IA muestra un breve anillo expansivo en el punto del clic; mover bastante el mouse físico o presionar `Ctrl+Alt+Shift+Backspace` devuelve el control al usuario hasta que pasen `idle_timeout_seconds` (10 de forma predeterminada) de inactividad. Durante la captura de pantalla, el indicador se oculta temporalmente y la entrada física se libera; cualquier entrada física durante ese intervalo se adelanta al control de la IA, aunque `ControlStatus` puede seguir indicando `ai` brevemente hasta que se procese ese evento. La entrada paso a paso en el escritorio se detiene en su siguiente punto de control, pero un comando externo que ya se esté ejecutando (por ejemplo, `PowerShell` o un inicio con `App`) puede continuar después de la recuperación; este control no cancela procesos ni deshace efectos secundarios ya completados. Cuando se detecta un error en el enlace (hook), las teclas y los botones del mouse inyectados se liberan de forma asíncrona, así que la entrada física puede coincidir brevemente con una tecla o un botón de la IA que sigue pulsado. Windows también puede quitar sin avisar un enlace de bajo nivel sin notificarlo a este proceso; la sustitución periódica del enlace reduce ese intervalo sin detección, pero no lo elimina. Por tanto, la recuperación del control por parte del usuario funciona en la medida de lo posible y no es un límite de seguridad ni una garantía de control exclusivo.
  Los clientes MCP 2026-07-28 sin sesión no pueden recibir registros no solicitados del estado del control; deben consultar `ControlStatus` cuando necesiten saber el propietario actual.
- `DisplayInventory`: Lee la distribución de las pantallas, las áreas de trabajo, el DPI efectivo y los metadatos de escala.
- `Screenshot`: Captura rápida del escritorio basada en captura de pantalla, con la posición del cursor, las ventanas activas y abiertas, y una imagen. Omite la extracción del árbol de la UI para ganar velocidad y debería ser la primera llamada predeterminada cuando sobre todo necesitas contexto visual. Admite `display=[0]` o `display=[0,1]` con índices de pantallas activas de Windows basados en cero, y `region=[left, top, right, bottom]` (coordenadas de píxeles del escritorio virtual) para capturar solo ese rectángulo en lugar de toda la pantalla, lo que ahorra tokens cuando ya sabes qué área importa. `region` tiene prioridad sobre `display` cuando se indican ambos; una región no válida o fuera de los límites genera un error. Después de la captura, se dibuja brevemente un borde brillante rojo anaranjado dentro del área capturada como confirmación visual (establece `WINDOWS_MCP_DISABLE_FLASH=1` para desactivarlo).
- `Snapshot`: Captura completa del estado del escritorio para los flujos de trabajo que necesitan ids de elementos interactivos, regiones desplazables o extracción del explorador con `use_dom=True`. Admite `use_vision=True` para incluir capturas de pantalla, `display=[0]` o `display=[0,1]` con índices de pantallas activas de Windows basados en cero, y `region=[left, top, right, bottom]` (coordenadas de píxeles del escritorio virtual) para inspeccionar solo ese rectángulo en lugar de toda la pantalla; `region` tiene prioridad sobre `display` cuando se indican ambos, y una región no válida o fuera de los límites genera un error.
- `App`: Inicia una aplicación por su nombre en el menú Inicio o estrictamente por la ruta del ejecutable, con argv separado y cwd opcional; cambia el tamaño de las ventanas, las mueve y cambia entre ellas.
- `PowerShell`: Ejecuta comandos de PowerShell.
- `FileSystem`: Lee, escribe, copia, mueve, elimina, enumera, busca e inspecciona archivos y directorios.
- `Scrape`: Extrae información de toda la página web.
  Una lectura devuelve como máximo `max_output` caracteres (40.000 por defecto; 0 desactiva el límite) e indica el offset de línea que la continúa; usa `offset`/`limit` para recorrer por páginas un archivo más grande.
- `MultiSelect`: Selecciona varios elementos (archivos, carpetas, casillas), con la tecla Ctrl opcionalmente. Resuelve en bloque los labels a coordenadas cuando se proporcionan labels.
- `MultiEdit`: Escribe texto en varios campos de entrada en las coordenadas indicadas. Resuelve en bloque los labels a coordenadas cuando se proporcionan labels.
- `Clipboard`: Lee o establece el contenido del Portapapeles de Windows.
- `Process`: Enumera los procesos en ejecución o los finaliza por PID o por nombre.
- `Notification`: Envía una notificación del sistema de Windows con `title` y `message`, y un `app_id` opcional (AppUserModelID de Windows) para atribuirla a otra aplicación. Consulta más abajo.
- `Registry`: Lee, escribe, elimina o enumera valores y claves del Registro de Windows.

### Notificaciones del sistema

`Notification` solo necesita `title` y `message`:

```json
{
  "name": "Notification",
  "arguments": {
    "title": "Windows-MCP",
    "message": "Task complete"
  }
}
```

Windows solo muestra una notificación del sistema de un programa de escritorio con un AppUserModelID registrado,
como el AppID de una aplicación del menú Inicio. Sin `app_id` (o con uno vacío), la notificación se envía como
Windows PowerShell, cuyo acceso directo del menú Inicio se incluye con Windows 10 y 11: `{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe`.
Windows PowerShell es también el programa que envía la notificación, y el servidor no registra
nada. Si las notificaciones de Windows PowerShell están desactivadas en Configuración de Windows,
pasa otro `app_id`.

Para atribuir la notificación a otra aplicación, pasa su AppUserModelID en `app_id`. Para encontrar
los identificadores en el equipo de destino, ejecuta esto en PowerShell (o mediante la herramienta `PowerShell`):

```powershell
Get-StartApps | Select-Object Name, AppID
```

Usa el valor de `AppID`, no el nombre para mostrar de la aplicación. Por ejemplo, si la lista incluye
`Microsoft.Windows.Explorer`, una llamada a la herramienta MCP es:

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


## 🤝 Conecta con nosotros
Mantente al día y únete a nuestra comunidad:

- 📢 Síguenos en [X](https://x.com/CursorTouch) para conocer las últimas noticias y novedades

- 💬 Únete a nuestra [comunidad de Discord](https://discord.com/invite/Aue9Yj2VzS)

## Historial de estrellas

[![Star History Chart](https://star-history.dera.page/svg?repos=CursorTouch/Windows-MCP&type=Date)](https://star-history.dera.page/#CursorTouch/Windows-MCP&Date)

## 🛠️ Mantenedores

- [@Jeomon](https://github.com/Jeomon) — creador
- [@tanishqbaweja](https://github.com/tanishqbaweja) — mantenedor
- [@CJstate](https://github.com/CJstate) — mantenedor
- [@thirawat27](https://github.com/thirawat27) — mantenedor

## 👥 Colaboradores

¡Gracias a todas las personas increíbles que han contribuido a Windows-MCP! 🎉

<a href="https://github.com/CursorTouch/Windows-MCP/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=CursorTouch/Windows-MCP" />
</a>

Agradecemos cada contribución, ya sea código, documentación, informes de errores o sugerencias de características. ¿Quieres contribuir? ¡Consulta nuestras [pautas de contribución](CONTRIBUTING.md)!

## 🔒 Seguridad

**Importante**: Windows-MCP funciona con acceso completo al sistema y puede realizar operaciones irreversibles. Revisa nuestras pautas de seguridad completas antes de implementarlo.

Para obtener información detallada sobre seguridad, que incluye:
- Evaluaciones de riesgos específicas de cada herramienta
- Recomendaciones de implementación
- Procedimientos para notificar vulnerabilidades
- Pautas de cumplimiento y auditoría

Lee nuestra [directiva de seguridad](SECURITY.md).

## 📊 Telemetría

Windows-MCP recopila datos de uso para ayudar a mejorar el servidor MCP. No se registra información personal, ni argumentos de herramientas, ni salidas.

Para deshabilitar la telemetría, establece `ANONYMIZED_TELEMETRY` en `false` en la configuración de tu cliente MCP:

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

Consulta la sección [Variables de entorno](#-environment-variables) para ver la lista completa de opciones configurables.

Para obtener información detallada sobre qué datos se recopilan y cómo se tratan, consulta la sección [Telemetry and Data Privacy](SECURITY.md#telemetry-and-data-privacy) de nuestra directiva de seguridad.

## 📝 Limitaciones

- Seleccionar partes concretas del texto de un párrafo, ya que el MCP depende del árbol de accesibilidad (a11y). (⌛ En ello.)
- `Type-Tool` está pensado para escribir texto, no para programar en un IDE, porque escribe el programa completo de una vez en un archivo. (⌛ En ello.)
- Este servidor MCP no se puede usar para jugar a videojuegos 🎮.

## 🪪 Licencia

Este proyecto está bajo la licencia MIT; consulta el archivo [LICENSE](LICENSE.md) para obtener más información.

## 🙏 Agradecimientos

Muchas gracias a los mantenedores y colaboradores de estas bibliotecas por su excelente trabajo y su espíritu de código abierto.

## 🤝Contribuir

¡Las contribuciones son bienvenidas! Consulta [CONTRIBUTING](CONTRIBUTING.md) para ver las instrucciones de configuración y las pautas de desarrollo.

Hecho con ❤️ por [CursorTouch](https://github.com/CursorTouch)

## Cita

```bibtex
@software{
  author       = {Jeomon George},
  title        = {Windows-MCP: Lightweight open-source project for integrating LLM agents with Windows},
  year         = {2024},
  publisher    = {GitHub},
  url={https://github.com/CursorTouch/Windows-MCP}
}
```
