<div align="center">
  <h1>🪟 Windows-MCP</h1>

  <p>
    <a href="README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.ja.md">日本語</a> | <a href="README.ko.md">한국어</a> | <a href="README.es.md">Español</a> | Português (Brasil) | <a href="README.de.md">Deutsch</a> | <a href="README.fr.md">Français</a> | <a href="README.ru.md">Русский</a> | <a href="README.ar.md">العربية</a> | <a href="README.th.md">ไทย</a>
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

> Esta é uma tradução do [README.md](README.md). Se houver diferenças, o README em inglês é a versão mais atualizada.

**Windows-MCP** é um projeto leve e de código aberto que integra agentes de IA ao sistema operacional Windows. Atuando como servidor MCP, ele conecta os LLMs ao sistema operacional Windows e permite que os agentes executem tarefas como **navegação em arquivos, controle de aplicativos, interação com a interface do usuário, testes de QA** e muito mais.

mcp-name: io.github.CursorTouch/Windows-MCP

## Novidades
- O Windows-MCP alcançou `2M+ Users` nas [Extensões do Claude Desktop](https://claude.ai/directory). 
- Experimente o [🪟Windows-Use](https://pypi.org/project/windows-use/), um agente criado com o Windows-MCP.
- O Windows-MCP já está disponível no [PyPI](https://pypi.org/project/windows-mcp/) (por isso aceita `uvx windows-mcp`)
- O Windows-MCP foi adicionado ao [MCP Registry](https://github.com/modelcontextprotocol/registry)

### Sistemas operacionais compatíveis

- Windows 10
- Windows 11

O pacote atual requer Python 3.14+, que [é compatível com o Windows 10 e versões mais recentes](https://docs.python.org/3.14/using/windows.html#supported-versions). Versões anteriores do Windows não são compatíveis com a instalação atual.

## 🎥 Demonstrações

<https://github.com/user-attachments/assets/d0e7ed1d-6189-4de6-838a-5ef8e1cad54e>

<https://github.com/user-attachments/assets/d2b372dc-8d00-4d71-9677-4c64f5987485>

## ✨ Principais recursos

- **Integração nativa com o Windows**  
  Interage de forma nativa com os elementos da interface do Windows, abre aplicativos, controla janelas, simula a entrada do usuário e muito mais.

- **Use qualquer LLM (visão opcional)**
   Ao contrário de muitas ferramentas de automação, o Windows-MCP não depende de técnicas tradicionais de visão computacional nem de modelos com ajuste fino específico; ele funciona com qualquer LLM, o que reduz a complexidade e o tempo de configuração.

- **Conjunto completo de ferramentas para automação da interface**  
  Inclui ferramentas para operações básicas de teclado e mouse e para capturar o estado das janelas e da interface.

- **Leve e de código aberto**  
  Poucas dependências e configuração simples, com todo o código-fonte disponível sob a licença MIT.

- **Personalizável e extensível**  
  Adapte ou estenda as ferramentas com facilidade para atender às suas necessidades específicas de automação ou de integração com IA.

- **Interação em tempo real**  
  A latência típica entre ações (por exemplo, de um clique do mouse ao seguinte) fica entre **0,2 e 0,5 s** e pode variar um pouco conforme o número de aplicativos ativos, a carga do sistema e a velocidade de inferência do LLM.

- **Modo DOM para automação do navegador**  
  O modo especial `use_dom=True` da State-Tool se concentra exclusivamente no conteúdo da página da Web, filtrando os elementos da interface do navegador para uma automação da Web mais limpa e eficiente. Compatível com Chrome, Edge e Firefox (o Firefox usa um fallback via IAccessible2, pois não expõe `RootWebArea` por meio da UIA).

## 🛠️Instalação

**Observação:** na primeira instalação deste servidor MCP, o processo pode levar um ou dois minutos por causa da instalação das dependências de `pyproject.toml`. Na primeira execução, o servidor pode atingir o tempo limite; ignore isso e reinicie-o.

### Pré-requisitos

- Python 3.14+
- UV (gerenciador de pacotes) da Astral, instalado com `pip install uv` ou `curl -LsSf https://astral.sh/uv/install.sh | sh`
- A ferramenta `App` reconhece os nomes de exibição localizados do menu Iniciar e também os nomes internos dos aplicativos; não é necessário usar o Windows com o idioma de exibição em inglês.

### Executar ao entrar

Execute o servidor diretamente quando precisar:

```shell
uvx windows-mcp serve
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

Instale-o como uma tarefa em segundo plano que começa agora e a cada entrada no Windows:

```shell
windows-mcp install

# Or choose the HTTP transport and bind address explicitly
windows-mcp install --transport sse --host 127.0.0.1 --port 8000
```

Isso cria uma Tarefa Agendada por usuário chamada `windows-mcp-server` e um script wrapper em
`~/.windows-mcp/start-server.cmd`. Use `windows-mcp uninstall` para removê-la. Os logs são gravados
em `~/.windows-mcp/server.log` e `~/.windows-mcp/server.error.log`.

<details>
  <summary>Instalar no Claude Desktop</summary>

  1. Instale o [Claude Desktop](https://claude.ai/download).

```shell
npm install -g @anthropic-ai/mcpb
```

  2. Configure o servidor MCP.

  **Opção A: instalar a partir do PyPI (recomendado)**
  
  Use `uvx` para executar a versão mais recente diretamente do PyPI.

  Adicione isto ao seu `claude_desktop_config.json`:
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

  **Opção B: instalar a partir do código-fonte**

  1. Clone o repositório:
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. Adicione isto ao seu `claude_desktop_config.json`:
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
  3. Reinicie completamente o Claude Desktop e verifique se o servidor aparece na lista de ferramentas MCP.

  **Claude Desktop MSIX (Windows Store)**

  O Claude Desktop empacotado em MSIX (versão da Microsoft Store) virtualiza `%APPDATA%`. Isso causa dois problemas principais:
  1. O arquivo de configuração fica em: `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json` (e não em `%APPDATA%\Claude\`).
  2. A instalação automática pelo "Claude Directory" falha porque a variável `${__dirname}` é resolvida para o caminho incorreto (não virtualizado).

  **Para configurar o Windows-MCP na versão do Claude da Windows Store:**
  
  É preciso editar o arquivo de configuração manualmente. Os aplicativos Electron na área restrita do MSIX não herdam o `PATH` do sistema, por isso você deve usar o **caminho absoluto completo** para `uvx.exe` (ou `uv.exe`).

  **Opção A: usar um executável pré-instalado**

  1. Em um terminal, execute `uv tool install windows-mcp`.
  2. Use o executável gerado na sua configuração:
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

  **Opção B: usar o uvx**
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

  **Opção C: instalar a partir do código-fonte**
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

  Substitua `<user>` pelo seu nome de usuário do Windows. Para encontrar os caminhos corretos, execute `where uvx`, `where windows-mcp` ou `where uv`. Saia completamente do Claude Desktop (bandeja do sistema → Sair) e abra-o novamente depois de salvar a configuração.

  Para mais informações sobre a solução de problemas de integração do Claude Desktop, consulte a [documentação do MCP](https://modelcontextprotocol.io/quickstart/server#claude-for-desktop-integration-issues).
</details>

<details>
  <summary>Instalar no Perplexity Desktop</summary>

  1. Instale o [Perplexity Desktop](https://apps.microsoft.com/detail/xp8jnqfbqh6pvf).
  2. Abra o Perplexity Desktop e acesse `Settings -> Connectors -> Add Connector -> Advanced`.
  3. Informe o nome `Windows-MCP` e cole uma das configurações a seguir.


  **Opção A: instalar a partir do PyPI (recomendado)**

  ```json
  {
    "command": "uvx",
    "args": [
      "windows-mcp",
      "serve"
    ]
  }
  ```

  **Opção B: instalar a partir do código-fonte**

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

  4. Clique em `Save` e, se necessário, reinicie o Perplexity Desktop.

Para mais informações sobre a solução de problemas de integração do Perplexity Desktop, consulte o [suporte a MCP do Perplexity](https://www.perplexity.ai/help-center/en/articles/11502712-local-and-remote-mcps-for-perplexity). A documentação traz dicas úteis para verificar os logs e resolver problemas comuns.
</details>

<details>
  <summary> Instalar no Gemini CLI</summary>

  1. Instale o Gemini CLI.

```shell
npm install -g @google/gemini-cli
```

  2. Abra `%USERPROFILE%/.gemini/settings.json`.
  3. Adicione a configuração `windows-mcp` e salve o arquivo.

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
*Observação: para executar a partir do código-fonte, substitua o comando por `uv` e os argumentos por `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

  4. Reinicie o Gemini CLI.
</details>

<details>
  <summary>Instalar no Qwen Code</summary>
  1. Instale o Qwen Code.

```shell
npm install -g @qwen-code/qwen-code@latest
```
  2. Abra `%USERPROFILE%/.qwen/settings.json`.
  3. Adicione a configuração `windows-mcp` e salve o arquivo.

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
*Observação: para executar a partir do código-fonte, substitua o comando por `uv` e os argumentos por `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

  4. Reinicie o Qwen Code.
</details>

<details>
  <summary>Instalar no Codex (CLI e aplicativo de desktop)</summary>
  1. Instale o Codex CLI, ou pule esta etapa se você usa o aplicativo de desktop do Codex.

```shell
npm install -g @openai/codex
```
  2. Abra `%USERPROFILE%/.codex/config.toml`.
  3. Adicione a configuração `windows-mcp` e salve o arquivo.

```toml
[mcp_servers.windows-mcp]
command="uvx"
args=[
  "windows-mcp",
  "serve"
]
startup_timeout_sec=60
```
*Observação: para executar a partir do código-fonte, substitua o comando por `uv` e os argumentos por `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

*Observação: o Codex CLI, o aplicativo de desktop e a extensão de IDE compartilham esta configuração, então basta configurá-la uma vez. Por padrão, o Codex espera apenas 10 segundos para um servidor iniciar, e a primeira inicialização com `uvx` baixa dependências, por isso mantenha `startup_timeout_sec`.*

  4. Reinicie o Codex CLI ou o aplicativo de desktop.
</details>

<details>
  <summary>Instalar no Autohand Code</summary>

  Adicione o servidor stdio publicado a partir de um terminal do Windows:

  ```shell
  autohand mcp add windows-mcp uvx windows-mcp serve
  ```

  Adicione `--scope project` depois de `add` para manter a configuração do servidor no projeto atual. Consulte o [Autohand Code](https://github.com/autohandai/code-cli/) para ver os detalhes atuais de instalação e da CLI.
</details>

<details>
  <summary>Instalar no Claude Code</summary>

  1. Instale o [Claude Code](https://code.claude.com/docs/en/setup):

```shell
npm install -g @anthropic-ai/claude-code
```

  2. Configure o servidor:

  **Opção A: instalar a partir do PyPI (recomendado)**

  Use `uvx` para executar a versão mais recente diretamente do PyPI.

  ```shell
  claude mcp add --transport stdio windows-mcp -- uvx windows-mcp serve
  ```

  **Opção B: instalar a partir do código-fonte**

  1. Clone o repositório:
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. Execute o seguinte comando no terminal:
  ```shell
  claude mcp add --transport stdio windows-mcp -- uv --directory "<path>" run windows-mcp serve
  ```

  *Observação: para disponibilizar o servidor em todos os projetos, adicione `--scope user` ao comando.*

  3. Execute o Claude Code novamente no terminal. Divirta-se 🥳

  **Observação:** no Windows, se ocorrerem erros "Connection closed", use o caminho completo para `uvx.exe`:

  ```shell
  claude mcp add --transport stdio windows-mcp -- C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve
  ```

  Para verificar se o servidor está registrado, execute `claude mcp list`. Dentro do Claude Code, use `/mcp` para verificar o status do servidor.

  **Tempo limite de inicialização.** O Claude Code aguarda 30 segundos para que um servidor MCP inicie (`MCP_TIMEOUT`). A primeira execução com `uvx` baixa e instala as dependências e, em uma máquina ocupada ou verificada por antivírus, até uma inicialização a quente pode levar de 15 a 30 segundos; por isso, o servidor pode aparecer como com falha em `/mcp`. Instale-o previamente com `uv tool install windows-mcp` e registre `windows-mcp.exe serve`, ou aumente o tempo limite antes de iniciar o Claude Code:

  ```powershell
  $env:MCP_TIMEOUT = "120000"; claude
  ```

  **Variáveis de ambiente.** Passe configurações com `--env`, por exemplo, para desativar a telemetria:

  ```shell
  claude mcp add --transport stdio --env ANONYMIZED_TELEMETRY=false windows-mcp -- uvx windows-mcp serve
  ```

  **Resultados grandes.** O Claude Code exibe um aviso quando o resultado de uma ferramenta ultrapassa 10.000 tokens e o limita a 25.000 (`MAX_MCP_OUTPUT_TOKENS`); textos com mais de 50.000 caracteres são salvos em um arquivo, exceto no caso de `Snapshot`, que permite até 100.000 caracteres embutidos. Prefira `Screenshot` a `Snapshot` quando só precisar ver a tela, passe `region` ou `display` para capturar menos e reduza `WINDOWS_MCP_MAX_TREE_ELEMENTS` se as árvores de UI forem grandes demais.

  **WSL (Subsistema do Windows para Linux)**

  Se você executar o Claude Code a partir do WSL, o servidor MCP ainda precisa ser executado no lado do Windows (ele precisa das APIs do Windows para a automação da interface). Use `powershell.exe` como comando para fazer a ponte entre o WSL e o Windows:

  1. Instale o `uv` no **Windows** (a partir de um terminal do PowerShell):
  ```powershell
  irm https://astral.sh/uv/install.ps1 | iex
  ```

  2. No seu **terminal do WSL**, registre o servidor:
  ```shell
  claude mcp add windows-mcp --transport stdio -s user -- powershell.exe -Command "C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve"
  ```

  Substitua `<user>` pelo seu nome de usuário do Windows. A opção `-s user` disponibiliza o servidor em todos os projetos.

  3. Reinicie o Claude Code e verifique com `/mcp`.
</details>

## Agent Skills / Plugin Marketplace

Este repositório inclui um plugin de skills agnóstico em relação ao agente chamado `windows-mcp` em `plugins/windows-mcp`, listado no marketplace genérico em `.agents/plugins/marketplace.json`. Claude Code e Codex são exemplos suportados; qualquer agente que entenda esse layout de marketplace pode instalar o mesmo plugin.

### Claude Code

No Claude Code, adicione este repositório como marketplace de plugins e depois instale o plugin `windows-mcp` em `/plugin`:

```shell
/plugin marketplace add CursorTouch/Windows-MCP
```

### Codex

```shell
codex plugin marketplace add CursorTouch/Windows-MCP
codex plugin add windows-mcp@windows-mcp
```

Quando este repositório for o seu diretório de trabalho, o Codex também descobre `.agents/plugins/marketplace.json` automaticamente.

---

## 🖥️ Executando o Windows-MCP

O Windows-MCP é executado diretamente na sua máquina Windows e expõe as ferramentas dele ao cliente MCP conectado.

```shell
# Runs with stdio transport (default)
uvx windows-mcp serve

# Or with SSE/Streamable HTTP for network access
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

Variáveis de ambiente opcionais podem ser definidas para personalizar o comportamento; consulte [Variáveis de ambiente](#-environment-variables) abaixo.

### Segurança para acesso remoto

Para acesso pela rede, ative a autenticação e o TLS:

```shell
windows-mcp serve --transport sse --host 0.0.0.0 \
  --auth-key "your_secret_token" \
  --ip-allowlist "203.0.113.0/24" \
  --ssl-certfile cert.pem --ssl-keyfile key.pem
```

Consulte [🔐 Segurança e controle de acesso](#-security--access-control) para ver todas as opções.

### Opções de transporte

| Transporte | Comando | Caso de uso |
|---|---|---|
| `stdio` (padrão) | `serve --transport stdio` | Conexão direta a partir de clientes MCP como Claude Desktop, Cursor etc. |
| `sse` | `serve --transport sse --host HOST --port PORT` | Acessível pela rede via Server-Sent Events |
| `streamable-http` | `serve --transport streamable-http --host HOST --port PORT` | Acessível pela rede via streaming HTTP (recomendado para produção) |

---

<a name="-security--access-control"></a>

## 🔐 Segurança e controle de acesso

### Autenticação
```shell
windows-mcp serve --transport sse --host 0.0.0.0 --auth-key "your_token"
```
Exige o cabeçalho `Authorization: Bearer your_token` em todas as solicitações.

### Lista de IPs permitidos
```shell
windows-mcp serve --auth-key "token" --ip-allowlist "203.0.113.0/24,198.51.100.5"
```
Restringe as conexões aos intervalos CIDR especificados. Por padrão, bloqueia IPs privados e de loopback.

### Origens CORS

Por padrão, **nenhum cabeçalho CORS é emitido**. Os navegadores bloqueiam solicitações entre origens com a própria política de mesma origem (Same-Origin Policy), o que significa que sites arbitrários não conseguem alcançar o plano de controle do MCP, mesmo que o servidor esteja em `localhost`. A validação do cabeçalho Host (proteção contra DNS rebinding) também é aplicada automaticamente com base no endereço de vinculação.

Se você precisar que um cliente MCP baseado em navegador alcance o servidor, habilite isso com uma lista explícita de origens permitidas:

```shell
windows-mcp serve --cors-origins "https://my-client.example.com,https://other.example.com"
```

Somente as origens listadas recebem cabeçalhos `Access-Control-Allow-Origin`; todas as outras solicitações entre origens são rejeitadas pelo navegador. A variável de ambiente equivalente é `WINDOWS_MCP_CORS_ORIGINS`.

### Seleção de ferramentas
Todas as ferramentas vêm habilitadas por padrão. Use `--tools` para permitir somente ferramentas específicas ou `--exclude-tools` para bloquear determinadas ferramentas.

```shell
windows-mcp serve --tools "Screenshot,Click,Snapshot"   # Enable only these tools
windows-mcp serve --exclude-tools "PowerShell,Registry" # Disable specific tools
```

Os nomes das ferramentas não diferenciam maiúsculas de minúsculas. Um nome que não corresponde a nenhuma ferramenta interrompe o servidor com um erro que lista os nomes das ferramentas.

### TLS/HTTPS
```shell
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes

windows-mcp serve --ssl-certfile cert.pem --ssl-keyfile key.pem
```

### OAuth 2.0 + PKCE

Para clientes MCP que usam OAuth (por exemplo, o Claude Desktop) em vez de uma chave de API estática:

```shell
windows-mcp serve --transport streamable-http --host 0.0.0.0 \
  --ssl-certfile ~/.windows-mcp/cert.pem \
  --ssl-keyfile  ~/.windows-mcp/key.pem \
  --oauth-client-id my-client \
  --oauth-client-secret my-secret
```

**Configuração do Claude Desktop:**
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

O servidor OAuth expõe:
- `GET /.well-known/oauth-authorization-server` — metadados do servidor (RFC 8414)
- `GET /oauth/authorize` — Authorization Code + PKCE (`S256` obrigatório)
- `POST /oauth/token` — troca de tokens (segredo do cliente obrigatório)
- `POST /oauth/register` — desativado; os clientes precisam ser provisionados previamente

O registro dinâmico de clientes está desativado. Os URIs de redirecionamento precisam ser somente `http(s)` de loopback.
A chave de autenticação e o OAuth podem coexistir — ambos são aceitos como tokens Bearer válidos.

### Arquivo de configuração (`~/.windows-mcp/config.toml`)

Em vez de passar as opções toda vez, armazene sua configuração em `~/.windows-mcp/config.toml`. As opções da CLI sempre substituem os valores do arquivo de configuração.

**Ordem de pesquisa:**
1. `--config /path/to/config.toml`
2. `~/.windows-mcp/config.toml`

**stdio** — somente local, sem necessidade de segurança:
```toml
[server]
transport = "stdio"
```

**SSE** — acesso pela rede com autenticação e restrição de IP:
```toml
[server]
transport = "sse"
host      = "0.0.0.0"
port      = 8000
auth_key  = "your-secret-key"

[security]
ip_allowlist = ["192.168.1.0/24"]
```

**Streamable HTTP** — com autenticação, TLS e exclusão de ferramentas:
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

Coloque os arquivos de certificado e de chave no mesmo diretório:

```
~/.windows-mcp/
├── config.toml
├── cert.pem
└── key.pem
```

Gere um certificado autoassinado diretamente nesse diretório:

```shell
mkdir -p ~/.windows-mcp
openssl req -x509 -newkey rsa:4096 \
  -keyout ~/.windows-mcp/key.pem \
  -out ~/.windows-mcp/cert.pem \
  -days 365 -nodes
```

### Idioma das descrições das ferramentas

As instruções do servidor, as descrições das ferramentas e os dois avisos na tela (a notificação
"A IA está controlando este computador" e a caixa de diálogo de confirmação do controle) ficam em inglês
por padrão. Defina `language` como `auto` para seguir o idioma de exibição do Windows quando o Windows-MCP
inclui uma tradução para ele, ou como uma marca como `zh-CN`; o que não estiver traduzido permanece em inglês.
Os títulos de janelas, os botões e outros textos da tela sempre vêm do Windows, no idioma dele.

```toml
[server]
language = "auto"   # default is "en"; "auto" follows the Windows display language, or use a tag such as "zh-CN"
```

Também disponível como a variável de ambiente `WINDOWS_MCP_LANGUAGE`, a opção `--language`
e a configuração "Tool Description Language" da extensão do Claude Desktop. A opção prevalece
sobre a variável, e a variável sobre `config.toml`; uma variável vazia conta como não definida.
O inglês continua sendo o padrão até que falantes nativos revisem as traduções (por enquanto, apenas o chinês foi revisado).

As traduções ficam em `src/windows_mcp/language/`, um arquivo JSON por idioma, nomeado com
a parte de idioma da marca (`en.json`, `zh.json`). Cada arquivo lista `variants`; uma
variante indica as marcas do Windows que atende e contém `instructions` e `tools` (a
`description` de uma ferramenta e `params` para as descrições dos parâmetros). `"*"` atende todas as marcas do
idioma que nenhuma variante lista; assim, `en.json` abrange en-US, en-GB e as demais:

```json
{
  "language": "zh",
  "variants": [
    {"tags": ["zh-CN", "zh-SG"], "instructions": "…", "tools": {"Click": {"description": "…"}}},
    {"tags": ["zh-TW", "zh-HK", "zh-MO"], "instructions": "…", "tools": {"Click": {"description": "…"}}}
  ]
}
```

Uma variante pode traduzir apenas parte do texto: o restante vem da variante `"*"` do
arquivo e, depois, de `en.json`. Um arquivo sem `"*"` (o chinês, cujas variantes são
escritas diferentes) envia diretamente para o inglês as marcas que não lista. `en.json` é o
inglês que o código registra, e um teste falha se os dois forem diferentes; por isso, atualize-o a cada
alteração na descrição de uma ferramenta ou nas instruções do servidor. As traduções não são verificadas
em relação a alterações posteriores no inglês; portanto, atualize-as na mesma alteração ou indique na pull
request quais ainda descrevem o texto antigo.

Há traduções para chinês (simplificado: zh-CN, zh-SG; tradicional: zh-TW, zh-HK,
zh-MO), japonês, coreano, espanhol, português (brasileiro, também usado para pt-PT), alemão,
francês e russo. Elas foram redigidas sem revisão de falantes nativos, por isso correções
são bem-vindas, principalmente em nomes do Windows exibidos na tela, como o comando "Mover para a frente" (Move to front) do menu Iniciar,
que nenhuma tradução conseguiu confirmar.

<a name="desktop-control"></a>

### Controle da área de trabalho

O controle da área de trabalho vem habilitado por padrão com a política **relaxed**: as ações diretas
na área de trabalho passam pelo controle de acesso, enquanto as ferramentas em segundo plano podem ser executadas enquanto você usa o computador.
Configure-o em `~/.windows-mcp/config.toml` (ou desative-o completamente com `enabled = false`):

```toml
[control]
enabled = true
policy = "relaxed"
idle_timeout_seconds = 10.0
consent_countdown_seconds = 10
```

Ou substitua a configuração para uma única inicialização do servidor MCP:

```shell
windows-mcp serve --no-control
windows-mcp serve --control --control-idle-timeout 3
windows-mcp serve --control-policy strict
```

Nos argumentos de inicialização do seu cliente MCP, coloque essas opções depois de `serve`.
A prioridade é CLI > variável de ambiente > TOML > padrão. `--control` pode
substituir explicitamente `enabled = false`. O tempo limite aceita segundos positivos finitos
(inclusive frações); zero não desativa o controle. O padrão continua sendo 10 segundos.

Reinicie o processo do servidor Windows-MCP depois de alterar essas configurações. Não há
recarga a quente nem ferramenta de configuração pela IA. `ControlStatus` informa os valores efetivos de `enabled`,
`policy` e `idle_timeout_seconds`, com o estado `disabled` quando o controle está desativado.

Desativar o controle desliga o controle de posse, a proteção da entrada física, o monitoramento
de retomada e o indicador de controle. As ferramentas continuam disponíveis e serializadas, e a
liberação das teclas e botões injetados é mantida. As ações da IA na área de trabalho podem então interferir na sua
própria entrada; scripts do PowerShell também podem operar a interface. A configuração separada do flash
da captura de tela não muda. Quando o controle está habilitado, o temporizador de ociosidade reinicia com a entrada
física; por isso, encurtá-lo não permite chamadas controladas enquanto você continua usando o computador.

Antes de a IA iniciar um novo período de controle, as bordas da tela ficam âmbar e uma caixa de diálogo
faz uma contagem regressiva a partir de `consent_countdown_seconds`. **Permitir agora** inicia o controle imediatamente,
e a entrada no primeiro segundo depois disso (sua mão saindo do mouse) não retoma a
área de trabalho; a tecla de atalho de retomada continua funcionando. **Negar** (ou fechar a caixa de diálogo) rejeita a chamada com `CONTROL_DENIED`, e uma
contagem regressiva sem resposta inicia o controle, para que as execuções sem supervisão continuem funcionando. Se você usar o
mouse ou o teclado durante a contagem regressiva sem responder, você continua no controle e a
chamada retorna `USER_CONTROL`. O consentimento dura até você retomar a área de trabalho; as chamadas posteriores da IA
não perguntam de novo, mesmo depois que o agente libera o controle. A solicitação também aparece enquanto você
está usando o computador, em vez de um `USER_CONTROL` silencioso. Depois que você nega, ignora a solicitação
enquanto trabalha ou retoma a área de trabalho da IA, as chamadas retornam `USER_CONTROL` sem
perguntar até que você fique ocioso por `idle_timeout_seconds`. Defina
`consent_countdown_seconds = 0` (0–60) para iniciar o controle sem perguntar.

Durante o controle da IA, pequenos movimentos do mouse continuam bloqueados sem pausar a
ferramenta atual. A retomada pelo mouse soma o comprimento de cada movimento relativo de entrada bruta,
incluindo os movimentos de vaivém, até atingir 500 unidades do dispositivo por padrão.
Um intervalo de 0,5 segundo sem movimento inicia um novo segmento; trocar de dispositivo ou
iniciar um novo período de controle também zera o total. Defina `control.mouse_takeover_units`
no TOML para alterar o limite (40–2000) e reinicie o servidor. Essas são unidades do
dispositivo, não pixels da tela. Dispositivos que não fornecem entrada bruta relativa
identificável, incluindo alguns touchpads e dispositivos de entrada remota, precisam usar
`Ctrl+Alt+Shift+Backspace` para retomar o controle. A configuração antiga `mouse_takeover_pixels`
ainda é aceita por compatibilidade, mas não afeta mais a retomada.

### Políticas de controle da área de trabalho

| Política | Operações que exigem a posse da área de trabalho |
|---|---|
| `relaxed` (A, padrão) | Entrada direta: Click, Type, Scroll, Move, Shortcut, MultiSelect, MultiEdit; App `switch` e `resize`. |
| `balanced` (B) | Tudo o que está em A, mais PowerShell, Notification, App `launch`/`launch_executable`, Process `kill` e Clipboard `set`. |
| `strict` (C) | Todas as ferramentas, exceto ControlStatus, com o mesmo comportamento de controle anterior. |

As ferramentas FileSystem, Registry, Snapshot, Screenshot, Scrape, Wait, WaitFor, DisplayInventory,
Process `list` e Clipboard `get` dispensam a posse em A e B. Essa classificação
diz respeito à interferência na área de trabalho, não a permissões nem à segurança dos dados. O PowerShell ainda pode
operar a interface, e as operações de arquivos e do Registro podem ter outros efeitos colaterais.

As chamadas não controladas não adquirem a concessão da área de trabalho, não ativam o indicador dela
nem aguardam o bloqueio de ferramentas. As restrições de recursos existentes continuam valendo: as operações de UI Automation
compartilham um worker dedicado, então um WaitFor longo pode atrasar outros trabalhos de UIA.
O flash separado da captura de tela não muda. `--no-control` mantém a serialização
existente de todas as ferramentas e substitui as verificações de posse da política.

No modo relaxed, os agentes devem preferir o trabalho em segundo plano e combinar com o usuário as interferências
conhecidas na área de trabalho. Obtenha permissão antes de interromper conscientemente um processo do usuário
ou tomar o foco, reaproveitando uma autorização já existente. Essas são diretrizes de uso das ferramentas,
não uma aprovação imposta pelo servidor nem um rastreamento da posse de processos. O Clipboard continua
usando a Área de Transferência real do Windows; nenhuma Área de Transferência virtual é introduzida.

Para colaboradores: as categorias das ferramentas e as poucas exceções específicas de modo ficam em
`src/windows_mcp/tools/control_policy.py`. Atualize essa tabela ao adicionar ferramentas ou modos;
os testes de cobertura do registro detectam omissões. Extensões desconhecidas usam o controle
por precaução. Mantenha as decisões de política fora das implementações de cada ferramenta.

### Falhas no posicionamento do cursor

Se o Windows rejeitar `SetCursorPos`, as ferramentas de entrada retornam um erro em vez de informar
sucesso ou de continuar com um clique ou com a digitação de texto no local errado. Verifique se
o servidor tem acesso à área de trabalho de entrada ativa e se o aplicativo de destino
está sendo executado com privilégios mais altos. O erro inclui o código de erro do Windows quando
disponível; algumas falhas não fornecem um código de erro estendido. Essas verificações são sugestões
de diagnóstico, não uma determinação da causa. O Windows-MCP não eleva os próprios privilégios.

### Auxiliar `auth`

Gere uma chave de autenticação e salve uma configuração funcional em `~/.windows-mcp/config.toml`:

```shell
windows-mcp auth
```

Gere a autenticação e também um certificado TLS autoassinado:

```shell
windows-mcp auth --transport streamable-http --host 0.0.0.0 --port 8000 --with-tls
```

Esse comando grava a chave de autenticação no arquivo de configuração, pode gerar `cert.pem` e `key.pem` e exibe um exemplo de configuração do cliente MCP para o transporte selecionado.

### Proteção contra SSRF
A ferramenta `Scrape` bloqueia: IPs privados, loopback, link-local, credenciais em URLs e esquemas que não sejam HTTP.

---

<a name="-environment-variables"></a>

## ⚙️ Variáveis de ambiente

Todas as variáveis são opcionais, salvo indicação em contrário. Defina-as pela chave `env` em `claude_desktop_config.json` (ou na configuração equivalente do seu cliente MCP).

### Screenshot e Snapshot

| Variável | Padrão | Descrição |
|---|---|---|
| `WINDOWS_MCP_SCREENSHOT_SCALE` | `1.0` | Fator de escala aplicado às capturas de tela antes da codificação. Aceita um número de ponto flutuante no intervalo `0.1`–`1.0`. Por padrão, as imagens também são limitadas a 1920x1080 (consulte `WINDOWS_MCP_MAX_IMAGE_SIZE`), e vale o menor dos dois fatores: uma captura de tela inteira de uma tela de 3840x2160 volta em 1920x1080 para qualquer valor de `0.5` a `1.0` (2560x1440: qualquer valor de `0.75` a `1.0`); por isso, somente valores menores a reduzem, por exemplo, `0.25` gera 960x540 em 4K. Uma `region` de 1160x140 com `0.75` volta em 870x105. Reduza o valor se as capturas de tela ainda ultrapassarem o limite de 1 MB para resultados de ferramentas do Claude Desktop. Quando o limite reduz um valor definido por você, um aviso é registrado uma vez. |
| `WINDOWS_MCP_MAX_IMAGE_SIZE` | `1920x1080` | Maior imagem que Screenshot e Snapshot retornam, no formato `WIDTHxHEIGHT` (por exemplo, `3840x2160`). Uma captura maior é reduzida para caber, e vale o menor entre esse fator e `WINDOWS_MCP_SCREENSHOT_SCALE`. Defina `none` (ou `off`, `0`) para remover o limite, de modo que uma tela 4K possa ser capturada em 1:1 com `WINDOWS_MCP_SCREENSHOT_SCALE=1.0`. Um PNG 4K em tamanho real pode ultrapassar o limite de 1 MB para resultados de ferramentas do Claude Desktop. Um valor inválido é registrado no log e o padrão é usado. |
| `WINDOWS_MCP_SCREENSHOT_BACKEND` | `auto` | Back-end de captura de tela. Valores aceitos: `auto` (tenta dxcam → mss → pillow, nessa ordem), `dxcam`, `mss`, `pillow`. Use `mss` ou `pillow` se o `dxcam` não estiver disponível ou causar problemas na sua GPU. |
| `WINDOWS_MCP_DXCAM_IDLE_SECONDS` | `30` | Segundos durante os quais o back-end `dxcam` mantém a câmera de captura de uma tela e o último quadro dela (6–25 MB por tela) após a captura de tela mais recente nela. Capturas de tela consecutivas dentro desse intervalo reutilizam a câmera; depois dele, ambos são liberados e a próxima captura tem um custo único de configuração de ~0,1 s. Sem definição ou em branco, o padrão é usado sem aviso. Um valor não numérico, `nan`/`inf` ou um valor `<= 0` registra um aviso e usa o padrão. Um valor acima do máximo do temporizador da plataforma (cerca de 49,7 dias) é limitado a ele, com um aviso. Lido uma vez na inicialização. |
| `WINDOWS_MCP_PROFILE_SNAPSHOT` | _(disabled)_ | Defina como `1`, `true`, `yes` ou `on` para emitir logs de tempo por etapa nas chamadas de Screenshot/Snapshot. Útil para diagnosticar capturas lentas. |
| `WINDOWS_MCP_DISABLE_FLASH` | _(disabled)_ | Defina como `1`, `true`, `yes` ou `on` para suprimir a borda brilhante laranja-avermelhada que destaca rapidamente a área capturada após cada captura de tela. O flash é desenhado em uma janela transparente sempre visível *depois* da captura, por isso nunca aparece na imagem capturada. |
| `WINDOWS_MCP_MERGE_WORD_NODES` | ativo no Chromium/Electron | Mescla folhas `Word` adjacentes na mesma linha de texto em um único nó. Fica ativo por padrão nas janelas Chromium e Electron, reconhecidas por um nome de classe de nível superior que começa com `Chrome_WidgetWin` ou é igual a `Chrome_RenderWidgetHostHWND` (Chrome, Edge, VS Code, Cursor, Slack, Discord e aplicativos semelhantes). Esses aplicativos podem informar uma palavra por glifo (cada caractere CJK vira um nó próprio), o que pode dominar a saída de `Snapshot`; a mesclagem mantém um nó clicável por trecho de texto. Os demais aplicativos, inclusive Firefox e o Bloco de Notas, permanecem desativados para que uma palavra individual continue clicável. `1`, `true`, `yes` ou `on` mescla em todas as janelas; `0`, `false`, `no` ou `off` mantém cada palavra separada. Um valor ausente, vazio ou não reconhecido conserva esse padrão. |

### Excluir processos da varredura de UI Automation

| Variável | Padrão | Descrição |
|---|---|---|
| `WINDOWS_MCP_EXCLUDE_PROCESSES` | _(none)_ | Nomes base de processos, separados por vírgula, cujas janelas são excluídas dos metadados de janelas e da varredura da árvore de UI Automation, por exemplo, `Code.exe,Cursor.exe`. A correspondência não diferencia maiúsculas de minúsculas e é exata — sem curingas nem expressões regulares. Sem definição ou vazio, o comportamento atual é mantido. |

Alguns aplicativos expõem árvores de acessibilidade que podem ficar lentas ou sem resposta durante a varredura de UI Automation. `Snapshot` e `WaitFor` podem percorrer a janela ativa e outros identificadores de nível superior selecionados para a captura da árvore; assim, um único provedor de acessibilidade problemático pode travar a captura.

Defina:

```text
WINDOWS_MCP_EXCLUDE_PROCESSES=Code.exe,Cursor.exe
```

Os nomes de processos são nomes base de executáveis separados por vírgula. A correspondência não diferencia maiúsculas de minúsculas e é feita depois que os espaços nas extremidades são removidos; entradas vazias são ignoradas e duplicatas não causam problemas.

Uma janela é excluída *antes* que qualquer chamada de UI Automation seja feita para ela, por isso o provedor de acessibilidade dela nunca é acessado durante a coleta do Snapshot. As janelas excluídas são omitidas da lista de janelas e dos metadados da janela ativa, bem como da árvore de acessibilidade, e não são informadas como capturas com falha. Se a janela em primeiro plano pertencer a um processo excluído, nenhuma janela ativa é informada. Se não for possível determinar o processo proprietário de uma janela, ela é consultada e percorrida normalmente.

Este é um mecanismo de exclusão — uma mitigação, não uma correção completa para todas as formas do [#383](https://github.com/CursorTouch/Windows-MCP/issues/383). Ele só ignora os processos que você indicar; uma janela problemática que você não listou ainda pode travar uma captura.

### Tempos limite de UI Automation

| Variável | Padrão | Descrição |
|---|---|---|
| `WINDOWS_MCP_UIA_CONNECTION_TIMEOUT_MS` | `2000` | Milissegundos que a UI Automation aguarda para se conectar ao provedor de acessibilidade de uma janela antes de considerar essa janela com falha. Número inteiro positivo; qualquer outro valor usa o padrão. |
| `WINDOWS_MCP_UIA_TRANSACTION_TIMEOUT_MS` | `5000` | Milissegundos que uma única chamada de UI Automation a um provedor pode levar antes de falhar. Número inteiro positivo; qualquer outro valor usa o padrão. |

Quando uma janela para de responder à UI Automation (o thread de interface dela está ocupado, em deadlock ou ainda inicializando), `Snapshot`, `WaitFor` e outras ferramentas da árvore de UI agora ignoram essa janela após um tempo limite. A janela é informada como uma captura com falha, e o restante da área de trabalho ainda é retornado. Antes, a chamada aguardava até que a janela se recuperasse, e todas as chamadas de ferramentas seguintes ficavam na fila atrás dela. Aumente esses valores somente se um aplicativo realmente precisar de mais tempo para uma única chamada de acessibilidade. Para deixar de percorrer um aplicativo por completo, use `WINDOWS_MCP_EXCLUDE_PROCESSES`.

### Configurações do controle da área de trabalho

Se um evento físico de liberação de tecla ou botão for perdido, o monitor de entrada verifica as retenções
residuais após o tempo de ociosidade configurado. Cinco amostras consecutivas com tudo liberado, com
pelo menos 100 ms de intervalo, apagam os registros obsoletos. Uma nova entrada física ou uma tecla ou botão
informado como pressionado reinicia a confirmação. Isso é feito na base do melhor esforço: um resultado zero de `GetAsyncKeyState`
conta como liberado mesmo quando o Windows não consegue fornecer o estado; a amostragem repetida
filtra leituras transitórias, mas não consegue distinguir uma falha persistente na consulta.

| Variável | Padrão | Descrição |
|---|---|---|
| `WINDOWS_MCP_CONTROL` | `true` | Habilita a coordenação do controle da área de trabalho. Defina como `false` para desativar. Equivale a `--control/--no-control`; requer reinicialização. |
| `WINDOWS_MCP_CONTROL_POLICY` | `relaxed` | Política de controle: `relaxed`, `balanced` ou `strict`. Equivale a `--control-policy`; requer reinicialização. |
| `WINDOWS_MCP_CONTROL_IDLE_TIMEOUT` | `10.0` | Tempo de ociosidade positivo e finito, em segundos. Equivale a `--control-idle-timeout`; requer reinicialização. |

### Segurança

| Variável | Padrão | Descrição |
|---|---|---|
| `WINDOWS_MCP_AUTH_KEY` | _(none)_ | Token Bearer exigido em todas as solicitações HTTP. Alternativa à opção de CLI `--auth-key`. |
| `WINDOWS_MCP_IP_ALLOWLIST` | _(none)_ | Lista separada por vírgula de IPs de clientes ou intervalos CIDR permitidos (por exemplo, `203.0.113.0/24,198.51.100.5`). Alternativa à opção de CLI `--ip-allowlist`. |
| `WINDOWS_MCP_CORS_ORIGINS` | _(none)_ | Lista separada por vírgula de origens autorizadas a fazer solicitações de navegador entre origens (por exemplo, `https://my-client.example.com`). Nenhum cabeçalho CORS é emitido quando não está definida. Alternativa à opção de CLI `--cors-origins`. |
| `WINDOWS_MCP_TOOLS` | _(all enabled)_ | Lista explícita, separada por vírgula, de ferramentas a habilitar (por exemplo, `Screenshot,Click,Snapshot`). Alternativa à opção de CLI `--tools`. |
| `WINDOWS_MCP_EXCLUDE_TOOLS` | _(none)_ | Lista separada por vírgula de ferramentas a desativar (por exemplo, `PowerShell,Registry`). Alternativa à opção de CLI `--exclude-tools`. |
| `WINDOWS_MCP_SSL_CERTFILE` | _(none)_ | Caminho do arquivo de certificado TLS (.pem) para HTTPS. Deve ser fornecido com `WINDOWS_MCP_SSL_KEYFILE`. |
| `WINDOWS_MCP_SSL_KEYFILE` | _(none)_ | Caminho do arquivo de chave privada TLS (.pem) para HTTPS. Deve ser fornecido com `WINDOWS_MCP_SSL_CERTFILE`. |
| `WINDOWS_MCP_OAUTH_CLIENT_ID` | _(none)_ | ID do cliente OAuth para os transportes HTTP. Deve ser fornecido com `WINDOWS_MCP_OAUTH_CLIENT_SECRET`. |
| `WINDOWS_MCP_OAUTH_CLIENT_SECRET` | _(none)_ | Segredo do cliente OAuth para os transportes HTTP. Deve ser fornecido com `WINDOWS_MCP_OAUTH_CLIENT_ID`. |
| `WINDOWS_MCP_STATELESS_HTTP` | `false` | Defina como `1`, `true`, `yes` ou `on` para executar `streamable-http` sem o estado de conexão `Mcp-Session-Id`. Útil para reconexões após reinicializações e para implantações com escalonamento horizontal. |

### Telemetria

| Variável | Padrão | Descrição |
|---|---|---|
| `ANONYMIZED_TELEMETRY` | `true` | Defina como `false` para desativar a telemetria anônima de uso. Nenhum dado pessoal, argumento de ferramenta ou saída é coletado, independentemente desta configuração. |
| `POSTHOG_API_KEY` | Project default | Substitui a chave de gravação do projeto PostHog usada para a telemetria anônima. Defina como uma cadeia de caracteres vazia para pular a inicialização do cliente PostHog. |
| `POSTHOG_HOST` | `https://us.i.posthog.com` | Substitui o host do PostHog usado para a telemetria anônima, por exemplo, em uma implantação auto-hospedada do PostHog. |

### Depuração

| Variável | Padrão | Descrição |
|---|---|---|
| `WINDOWS_MCP_DEBUG` | `false` | Defina como `1`, `true`, `yes` ou `on` para ativar o modo de depuração, que define o nível de log como DEBUG para uma saída detalhada. Também disponível como a opção de CLI `--debug`. |

### Idioma

| Variável | Padrão | Descrição |
|---|---|---|
| `WINDOWS_MCP_LANGUAGE` | `en` | Idioma das descrições das ferramentas, das instruções do servidor e dos avisos na tela: `en` mantém o inglês, `auto` segue o idioma de exibição do Windows; também aceita uma marca como `zh-CN`. Traduções ausentes recorrem ao inglês. Substitui `[server] language` em `config.toml`; `--language` a substitui, e um valor vazio conta como não definido. Requer reinicialização. |

### WatchDog

| Variável | Padrão | Descrição |
|---|---|---|
| `WINDOWS_MCP_WATCHDOG` | `false` | Defina como `on`, `1`, `true`, `yes` ou `enabled` (sem diferenciar maiúsculas de minúsculas) para executar o watchdog de foco da UIA. Ele fica desativado por padrão porque seu único efeito restante é o registro em log de depuração das mudanças de foco, ao custo de um thread em segundo plano. Quando habilitado, ele consulta `IUIAutomation.GetFocusedElement()` a cada 0,25 s no próprio thread STA e notifica o serviço Tree somente quando o RuntimeId do elemento em foco muda. Após 5 COMErrors consecutivos, ele recria o cliente UIA, com recuo exponencial. `PumpEvents` só é executado enquanto há um manipulador de estrutura ou de propriedade registrado; o caminho de foco de produção não registra nenhum. A árvore de acessibilidade é criada sob demanda a cada chamada de ferramenta de qualquer forma, por isso o comportamento das ferramentas não é afetado. |

**Exemplo de `claude_desktop_config.json`:**

Local (sem segurança):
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

Remoto (com autenticação + lista de IPs permitidos + TLS):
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

## 🔨Ferramentas MCP

O cliente MCP pode acessar as seguintes ferramentas para interagir com o Windows:

- `Click`: clica na tela nas coordenadas fornecidas.
- `Type`: digita texto em um elemento (opcionalmente apaga o texto existente).
- `Scroll`: rola verticalmente ou horizontalmente na janela ou em regiões específicas.
- `Move`: move o ponteiro do mouse ou arrasta (defina drag=True) até as coordenadas. Para um arrasto
  determinístico, defina `from_loc=[x, y]` com `drag=True` para pressionar em um ponto inicial explícito e
  soltar em `loc` em uma única chamada de ferramenta. O parâmetro opcional `duration` adiciona um movimento
  intermediário limitado. O arrasto não é compatível com superfícies XAML do shell, como os blocos do menu Iniciar e
  os botões fixados na barra de tarefas: elas ignoram a entrada de mouse sintetizada, então o arrasto não faz
  nada, sem aviso, embora a chamada seja bem-sucedida. Use os comandos do menu de contexto delas (no Windows em inglês, `Move to front`,
  `Move left`, `Move right` nos blocos do menu Iniciar).
- `Shortcut`: pressiona atalhos de teclado (`Ctrl+c`, `Alt+Tab` etc.).
- `Wait`: pausa por um tempo definido.
- `WaitFor`: aguarda até que um texto, uma janela ativa, um elemento ou um elemento em foco apareça, consultando o estado da interface dentro de uma única chamada de ferramenta.
- `ControlStatus`: lê o dono do controle da área de trabalho e o tempo de ociosidade do usuário restante; `release=true` encerra o controle da IA. Continua disponível quando a retomada pelo usuário bloqueia novas chamadas de ferramentas. O controle da IA não tem limite de tempo: depois que uma chamada controlada assume a área de trabalho, ela permanece com a IA entre as chamadas até que o agente a libere, o usuário a retome ou o servidor pare. `idle_timeout_seconds` é outra configuração: depois que o usuário retoma a área de trabalho, a IA só pode assumi-la de novo quando o usuário tiver ficado ocioso por esse tempo, e `wait_seconds` é o tempo restante. As configurações de controle são lidas quando o servidor inicia e não podem ser alteradas em tempo de execução; defina-as conforme descrito em [Controle da área de trabalho](#desktop-control) e reinicie o servidor. Durante o controle da IA, uma borda visível e um brilho no cursor com a marca `AI` indicam a posse, e cada clique da IA mostra um breve anel que se expande no ponto do clique; mover bastante o mouse físico ou pressionar `Ctrl+Alt+Shift+Backspace` devolve o controle ao usuário até `idle_timeout_seconds` (10 por padrão) de inatividade. Durante a captura de tela, o indicador fica temporariamente oculto e a entrada física é liberada; qualquer entrada física nesse intervalo antecipa-se ao controle da IA, embora `ControlStatus` possa ainda informar `ai` brevemente até que esse evento seja processado. A entrada gradual na área de trabalho para no próximo ponto de verificação, mas um comando externo já em execução (por exemplo, `PowerShell` ou uma inicialização via `App`) pode continuar após a retomada; esse controle de acesso não cancela processos nem desfaz efeitos colaterais já concluídos. Quando uma falha no hook é detectada, as teclas e os botões do mouse injetados são liberados de forma assíncrona, então a entrada física pode se sobrepor brevemente a uma tecla ou um botão da IA ainda pressionado. O Windows também pode remover um hook de baixo nível silenciosamente, sem notificar este processo; a substituição periódica do hook reduz esse intervalo não detectado, mas não o elimina. Por isso, a retomada pelo usuário é feita na base do melhor esforço e não é uma barreira de segurança nem uma garantia de controle exclusivo.
  Clientes MCP 2026-07-28 sem sessão não podem receber logs de estado do controle não solicitados; eles devem consultar `ControlStatus` quando precisarem saber o dono atual.
- `DisplayInventory`: lê o layout das telas, as áreas úteis, o DPI efetivo e os metadados de escala.
- `Screenshot`: captura rápida da área de trabalho centrada na imagem, com a posição do cursor, as janelas ativas e abertas e uma imagem. Ignora a extração da árvore de UI para ganhar velocidade e deve ser a primeira chamada padrão quando você precisa principalmente de contexto visual. Aceita `display=[0]` ou `display=[0,1]`, usando índices baseados em zero das telas ativas do Windows, e `region=[left, top, right, bottom]` (coordenadas em pixels da área de trabalho virtual) para capturar apenas esse retângulo em vez da tela inteira — consome menos tokens quando você já sabe qual área importa. `region` tem precedência sobre `display` quando ambos são informados; uma região inválida ou fora dos limites gera um erro. Após a captura, uma breve borda brilhante laranja-avermelhada é desenhada dentro da área capturada como confirmação visual (defina `WINDOWS_MCP_DISABLE_FLASH=1` para desativar).
- `Snapshot`: captura completa do estado da área de trabalho para fluxos de trabalho que precisam de ids de elementos interativos, regiões roláveis ou da extração do navegador com `use_dom=True`. Aceita `use_vision=True` para incluir capturas de tela, `display=[0]` ou `display=[0,1]`, usando índices baseados em zero das telas ativas do Windows, e `region=[left, top, right, bottom]` (coordenadas em pixels da área de trabalho virtual) para inspecionar apenas esse retângulo em vez da tela inteira; `region` tem precedência sobre `display` quando ambos são informados, e uma região inválida ou fora dos limites gera um erro.
- `App`: inicia um aplicativo pelo nome no menu Iniciar ou estritamente pelo caminho do executável, com argv separado e cwd opcional; redimensiona, move e alterna entre janelas.
- `PowerShell`: executa comandos do PowerShell.
- `FileSystem`: lê, grava, copia, move, exclui, lista, pesquisa e inspeciona arquivos e diretórios.
- `Scrape`: extrai informações de uma página da Web inteira.
  Uma leitura retorna no máximo `max_output` caracteres (40.000 por padrão; 0 desativa o limite) e informa o offset de linha que a continua; use `offset`/`limit` para percorrer um arquivo maior em páginas.
- `MultiSelect`: seleciona vários itens (arquivos, pastas, caixas de seleção), opcionalmente com a tecla Ctrl. Usa a resolução em lote de labels para coordenadas quando labels são fornecidos.
- `MultiEdit`: insere texto em vários campos de entrada nas coordenadas especificadas. Usa a resolução em lote de labels para coordenadas quando labels são fornecidos.
- `Clipboard`: lê ou define o conteúdo da Área de Transferência do Windows.
- `Process`: lista os processos em execução ou os encerra pelo PID ou pelo nome.
- `Notification`: envia uma notificação do sistema do Windows com `title` e `message` e um `app_id` opcional (AppUserModelID do Windows) para atribuí-la a outro aplicativo. Veja abaixo.
- `Registry`: lê, grava, exclui ou lista valores e chaves do Registro do Windows.

### Notificações do sistema

`Notification` precisa apenas de `title` e `message`:

```json
{
  "name": "Notification",
  "arguments": {
    "title": "Windows-MCP",
    "message": "Task complete"
  }
}
```

O Windows só exibe uma notificação do sistema de um programa da área de trabalho sob um AppUserModelID registrado,
como o AppID de um aplicativo do menu Iniciar. Sem `app_id` (ou com um vazio), a notificação é enviada como
Windows PowerShell, cujo atalho no menu Iniciar acompanha o Windows 10 e 11: `{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe`.
O Windows PowerShell também é o programa que envia a notificação, e o servidor não registra
nada. Se as notificações do Windows PowerShell estiverem desativadas nas Configurações do Windows,
passe outro `app_id`.

Para atribuir a notificação a outro aplicativo, passe o AppUserModelID dele em `app_id`. Para encontrar
os IDs na máquina de destino, execute isto no PowerShell (ou pela ferramenta `PowerShell`):

```powershell
Get-StartApps | Select-Object Name, AppID
```

Use o valor de `AppID`, não o nome de exibição do aplicativo. Por exemplo, se a lista incluir
`Microsoft.Windows.Explorer`, uma chamada de ferramenta MCP fica assim:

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


## 🤝 Fale conosco
Fique por dentro das novidades e participe da nossa comunidade:

- 📢 Siga-nos no [X](https://x.com/CursorTouch) para acompanhar as últimas notícias e atualizações

- 💬 Participe da nossa [comunidade no Discord](https://discord.com/invite/Aue9Yj2VzS)

## Histórico de estrelas

[![Star History Chart](https://star-history.dera.page/svg?repos=CursorTouch/Windows-MCP&type=Date)](https://star-history.dera.page/#CursorTouch/Windows-MCP&Date)

## 🛠️ Mantenedores

- [@Jeomon](https://github.com/Jeomon) — criador
- [@tanishqbaweja](https://github.com/tanishqbaweja) — mantenedor
- [@CJstate](https://github.com/CJstate) — mantenedor
- [@thirawat27](https://github.com/thirawat27) — mantenedor

## 👥 Colaboradores

Obrigado a todas as pessoas incríveis que contribuíram com o Windows-MCP! 🎉

<a href="https://github.com/CursorTouch/Windows-MCP/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=CursorTouch/Windows-MCP" />
</a>

Valorizamos toda contribuição, seja código, documentação, relatórios de bugs ou sugestões de recursos. Quer contribuir? Confira nossas [diretrizes de contribuição](CONTRIBUTING.md)!

## 🔒 Segurança

**Importante**: o Windows-MCP opera com acesso total ao sistema e pode executar operações irreversíveis. Leia nossas diretrizes de segurança completas antes da implantação.

Para obter informações detalhadas de segurança, incluindo:
- Avaliações de risco por ferramenta
- Recomendações de implantação
- Procedimentos para relatar vulnerabilidades
- Diretrizes de conformidade e auditoria

Leia nossa [Política de Segurança](SECURITY.md).

## 📊 Telemetria

O Windows-MCP coleta dados de uso para ajudar a melhorar o servidor MCP. Nenhuma informação pessoal, nenhum argumento de ferramenta e nenhuma saída são rastreados.

Para desativar a telemetria, defina `ANONYMIZED_TELEMETRY` como `false` na configuração do seu cliente MCP:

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

Consulte a seção [Variáveis de ambiente](#-environment-variables) para ver a lista completa de opções configuráveis.

Para obter informações detalhadas sobre quais dados são coletados e como são tratados, consulte a seção [Telemetria e privacidade de dados](SECURITY.md#telemetry-and-data-privacy) da nossa Política de Segurança.

## 📝 Limitações

- Selecionar trechos específicos do texto de um parágrafo, pois o MCP depende da árvore de acessibilidade (a11y). (⌛ Em andamento.)
- `Type-Tool` foi feita para digitar texto, não para programar em um IDE, porque digita o programa inteiro de uma vez em um arquivo. (⌛ Em andamento.)
- Este servidor MCP não pode ser usado para jogar videogames 🎮.

## 🪪 Licença

Este projeto está licenciado sob a Licença MIT — consulte o arquivo [LICENSE](LICENSE.md) para obter detalhes.

## 🙏 Agradecimentos

Muito obrigado aos mantenedores e colaboradores destas bibliotecas pelo trabalho excepcional e pelo espírito de código aberto.

## 🤝Como contribuir

Contribuições são bem-vindas! Consulte o [CONTRIBUTING](CONTRIBUTING.md) para ver as instruções de configuração e as diretrizes de desenvolvimento.

Feito com ❤️ por [CursorTouch](https://github.com/CursorTouch)

## Citação

```bibtex
@software{
  author       = {Jeomon George},
  title        = {Windows-MCP: Lightweight open-source project for integrating LLM agents with Windows},
  year         = {2024},
  publisher    = {GitHub},
  url={https://github.com/CursorTouch/Windows-MCP}
}
```
