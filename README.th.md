<div align="center">
  <h1>🪟 Windows-MCP</h1>

  <p>
    <a href="README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.ja.md">日本語</a> | <a href="README.ko.md">한국어</a> | <a href="README.es.md">Español</a> | <a href="README.pt-BR.md">Português (Brasil)</a> | <a href="README.de.md">Deutsch</a> | <a href="README.fr.md">Français</a> | <a href="README.ru.md">Русский</a> | <a href="README.ar.md">العربية</a> | ไทย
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

> หน้านี้เป็นฉบับแปลของ [README.md](README.md) หากเนื้อหาไม่ตรงกัน ให้ยึด README ภาษาอังกฤษซึ่งเป็นฉบับล่าสุด

**Windows-MCP** เป็นโปรเจกต์โอเพนซอร์สขนาดเบาที่เชื่อมเอเจนต์ AI เข้ากับระบบปฏิบัติการ Windows ได้อย่างราบรื่น โดยทำหน้าที่เป็นเซิร์ฟเวอร์ MCP ซึ่งเป็นสะพานระหว่าง LLM กับ Windows ทำให้เอเจนต์ทำงานต่าง ๆ ได้ เช่น **จัดการไฟล์ ควบคุมแอปพลิเคชัน โต้ตอบกับ UI และทดสอบ QA** เป็นต้น

mcp-name: io.github.CursorTouch/Windows-MCP

## ข่าวอัปเดต
- Windows-MCP ทำยอดถึง `2M+ Users` แล้วใน [Claude Desktop Extensions](https://claude.ai/directory)
- ลองใช้ [🪟Windows-Use](https://pypi.org/project/windows-use/) เอเจนต์ที่สร้างขึ้นด้วย Windows-MCP
- Windows-MCP พร้อมให้ติดตั้งจาก [PyPI](https://pypi.org/project/windows-mcp/) แล้ว (จึงใช้ `uvx windows-mcp` ได้)
- Windows-MCP อยู่ใน [MCP Registry](https://github.com/modelcontextprotocol/registry) แล้ว

### ระบบปฏิบัติการที่รองรับ

- Windows 10
- Windows 11

แพ็กเกจปัจจุบันต้องใช้ Python 3.14+ ซึ่ง [รองรับ Windows 10 ขึ้นไป](https://docs.python.org/3.14/using/windows.html#supported-versions) การติดตั้งแบบปัจจุบันไม่รองรับ Windows รุ่นก่อนหน้านั้น

## 🎥 วิดีโอสาธิต

<https://github.com/user-attachments/assets/d0e7ed1d-6189-4de6-838a-5ef8e1cad54e>

<https://github.com/user-attachments/assets/d2b372dc-8d00-4d71-9677-4c64f5987485>

## ✨ คุณสมบัติเด่น

- **ทำงานร่วมกับ Windows ได้อย่างราบรื่น**  
  โต้ตอบกับองค์ประกอบ UI ของ Windows โดยตรง เปิดแอป ควบคุมหน้าต่าง จำลองการป้อนข้อมูลของผู้ใช้ และอื่น ๆ

- **ใช้กับ LLM ใดก็ได้ (ไม่จำเป็นต้องรองรับภาพ)**
   ต่างจากเครื่องมืออัตโนมัติจำนวนมาก Windows-MCP ไม่ต้องพึ่งเทคนิคคอมพิวเตอร์วิทัศน์แบบดั้งเดิมหรือโมเดลที่ปรับจูนมาเฉพาะ จึงใช้ได้กับ LLM ทุกตัว ช่วยลดความซับซ้อนและเวลาในการตั้งค่า

- **ชุดเครื่องมือครบครันสำหรับทำงานกับ UI แบบอัตโนมัติ**  
  มีเครื่องมือสำหรับใช้งานคีย์บอร์ดและเมาส์ขั้นพื้นฐาน รวมถึงการเก็บสถานะของหน้าต่างและ UI

- **ขนาดเบาและเป็นโอเพนซอร์ส**  
  มี dependency น้อย ตั้งค่าง่าย และเปิดเผยซอร์สโค้ดทั้งหมดภายใต้สัญญาอนุญาต MIT

- **ปรับแต่งและต่อยอดได้**  
  ปรับหรือเพิ่มเครื่องมือได้ง่าย ให้เข้ากับงานอัตโนมัติหรือการเชื่อมต่อ AI ในแบบของคุณ

- **โต้ตอบแบบเรียลไทม์**  
  โดยทั่วไปเวลาหน่วงระหว่างการกระทำ (เช่น จากการคลิกเมาส์ครั้งหนึ่งไปยังครั้งถัดไป) อยู่ที่ **0.2 ถึง 0.5 วินาที** และอาจต่างไปเล็กน้อยตามจำนวนแอปที่เปิดอยู่ ภาระของระบบ และความเร็วในการประมวลผลของ LLM

- **โหมด DOM สำหรับควบคุมเบราว์เซอร์แบบอัตโนมัติ**  
  State-Tool มีโหมดพิเศษ `use_dom=True` ที่เก็บเฉพาะเนื้อหาในหน้าเว็บ และกรององค์ประกอบ UI ของตัวเบราว์เซอร์ออก ทำให้ทำงานอัตโนมัติบนเว็บได้เป็นระเบียบและมีประสิทธิภาพขึ้น รองรับ Chrome, Edge, Firefox, Brave, Comet, Opera และ Vivaldi (Firefox ใช้ IAccessible2 เป็นทางเลือกสำรอง เพราะไม่ได้เปิดเผย `RootWebArea` ผ่าน UIA)

## 🛠️การติดตั้ง

**หมายเหตุ:** การติดตั้งเซิร์ฟเวอร์ MCP นี้ครั้งแรกอาจใช้เวลาหนึ่งถึงสองนาที เพราะต้องติดตั้ง dependency ตามที่ระบุใน `pyproject.toml` การรันครั้งแรกจึงอาจขึ้นว่าหมดเวลารอ ไม่ต้องสนใจ ให้เริ่มเซิร์ฟเวอร์ใหม่ได้เลย

### สิ่งที่ต้องมีก่อน

- Python 3.14+
- UV (ตัวจัดการแพ็กเกจ) จาก Astral ติดตั้งด้วย `pip install uv` หรือ `curl -LsSf https://astral.sh/uv/install.sh | sh`
- เครื่องมือ `App` ค้นหาได้ทั้งชื่อที่แสดงในเมนู Start ตามภาษาของเครื่องและชื่อภายในของแอป จึงไม่จำเป็นต้องตั้งภาษาที่ใช้แสดงผลของ Windows เป็นภาษาอังกฤษ

### รันเมื่อเข้าสู่ระบบ

รันเซิร์ฟเวอร์โดยตรงเมื่อต้องการใช้:

```shell
uvx windows-mcp serve
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

ติดตั้งเป็นงานเบื้องหลังที่เริ่มทำงานทันทีและทุกครั้งที่เข้าสู่ระบบ:

```shell
windows-mcp install

# Or choose the HTTP transport and bind address explicitly
windows-mcp install --transport sse --host 127.0.0.1 --port 8000
```

คำสั่งนี้จะสร้าง Scheduled Task ของผู้ใช้ปัจจุบันชื่อ `windows-mcp-server` และสคริปต์ตัวเรียกที่ `~/.windows-mcp/start-server.cmd` หากต้องการลบออกให้ใช้ `windows-mcp uninstall` ส่วน log จะเขียนไว้ที่ `~/.windows-mcp/server.log` และ `~/.windows-mcp/server.error.log`

<details>
  <summary>ติดตั้งใน Claude Desktop</summary>

  1. ติดตั้ง [Claude Desktop](https://claude.ai/download)

```shell
npm install -g @anthropic-ai/mcpb
```

  2. ตั้งค่าเซิร์ฟเวอร์ MCP

  **ตัวเลือก A: ติดตั้งจาก PyPI (แนะนำ)**

  ใช้ `uvx` เพื่อรันเวอร์ชันล่าสุดจาก PyPI โดยตรง

  เพิ่มส่วนนี้ลงใน `claude_desktop_config.json`:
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

  **ตัวเลือก B: ติดตั้งจากซอร์สโค้ด**

  1. โคลน repository:
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. เพิ่มส่วนนี้ลงใน `claude_desktop_config.json`:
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
  3. ปิด Claude Desktop ให้สนิทแล้วเปิดใหม่ จากนั้นตรวจว่าเซิร์ฟเวอร์ปรากฏในรายการเครื่องมือ MCP

  **Claude Desktop แบบ MSIX (Windows Store)**

  Claude Desktop ที่มาในแพ็กเกจ MSIX (เวอร์ชันจาก Microsoft Store) จะจำลอง `%APPDATA%` แยกเป็นของตัวเอง ทำให้เกิดปัญหาหลักสองข้อ:
  1. ไฟล์ตั้งค่าอยู่ที่ `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json` (ไม่ใช่ `%APPDATA%\Claude\`)
  2. การติดตั้งอัตโนมัติจาก "Claude Directory" จะล้มเหลว เพราะตัวแปร `${__dirname}` ชี้ไปยังพาธที่ไม่ถูกต้อง (พาธที่ไม่ได้ผ่านการจำลอง)

  **วิธีตั้งค่า Windows-MCP บน Claude เวอร์ชัน Windows Store:**

  คุณต้องแก้ไฟล์ตั้งค่าเอง โปรดทราบว่าแอป Electron ใน sandbox ของ MSIX ไม่ได้รับค่า `PATH` ของระบบมาด้วย จึงต้องระบุ **พาธเต็มแบบสัมบูรณ์** ของ `uvx.exe` (หรือ `uv.exe`)

  **ตัวเลือก A: ใช้ไฟล์โปรแกรมที่ติดตั้งไว้ล่วงหน้า**

  1. รัน `uv tool install windows-mcp` ในเทอร์มินัล
  2. ใช้ไฟล์โปรแกรมที่ได้ในการตั้งค่า:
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

  **ตัวเลือก B: ใช้ uvx**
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

  **ตัวเลือก C: ติดตั้งจากซอร์สโค้ด**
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

  แทนที่ `<user>` ด้วยชื่อผู้ใช้ Windows ของคุณ หากต้องการหาพาธที่ถูกต้อง ให้รัน `where uvx`, `where windows-mcp` หรือ `where uv` เมื่อบันทึกการตั้งค่าแล้ว ให้ปิด Claude Desktop ให้สนิท (Tray → Quit) แล้วเปิดใหม่

  หากพบปัญหาอื่นในการเชื่อมต่อกับ Claude Desktop ดูวิธีแก้ได้ที่ [เอกสารของ MCP](https://modelcontextprotocol.io/quickstart/server#claude-for-desktop-integration-issues)
</details>

<details>
  <summary>ติดตั้งใน Perplexity Desktop</summary>

  1. ติดตั้ง [Perplexity Desktop](https://apps.microsoft.com/detail/xp8jnqfbqh6pvf)
  2. เปิด Perplexity Desktop แล้วไปที่ `Settings -> Connectors -> Add Connector -> Advanced`
  3. ใส่ชื่อเป็น `Windows-MCP` แล้ววางการตั้งค่าแบบใดแบบหนึ่งต่อไปนี้


  **ตัวเลือก A: ติดตั้งจาก PyPI (แนะนำ)**

  ```json
  {
    "command": "uvx",
    "args": [
      "windows-mcp",
      "serve"
    ]
  }
  ```

  **ตัวเลือก B: ติดตั้งจากซอร์สโค้ด**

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

  4. คลิก `Save` แล้วเปิด Perplexity Desktop ใหม่หากจำเป็น

หากพบปัญหาอื่นในการเชื่อมต่อกับ Perplexity Desktop ดูได้ที่ [หน้าช่วยเหลือเรื่อง MCP ของ Perplexity](https://www.perplexity.ai/help-center/en/articles/11502712-local-and-remote-mcps-for-perplexity) ซึ่งมีคำแนะนำที่เป็นประโยชน์ในการตรวจ log และแก้ปัญหาที่พบบ่อย
</details>

<details>
  <summary> ติดตั้งใน Gemini CLI</summary>

  1. ติดตั้ง Gemini CLI

```shell
npm install -g @google/gemini-cli
```

  2. เปิดไฟล์ `%USERPROFILE%/.gemini/settings.json`
  3. เพิ่มการตั้งค่า `windows-mcp` แล้วบันทึก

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
*หมายเหตุ: หากต้องการรันจากซอร์สโค้ด ให้เปลี่ยน command เป็น `uv` และ args เป็น `["--directory", "<path>", "run", "windows-mcp", "serve"]`*

  4. เปิด Gemini CLI ใหม่
</details>

<details>
  <summary>ติดตั้งใน Qwen Code</summary>
  1. ติดตั้ง Qwen Code

```shell
npm install -g @qwen-code/qwen-code@latest
```
  2. เปิดไฟล์ `%USERPROFILE%/.qwen/settings.json`
  3. เพิ่มการตั้งค่า `windows-mcp` แล้วบันทึก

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
*หมายเหตุ: หากต้องการรันจากซอร์สโค้ด ให้เปลี่ยน command เป็น `uv` และ args เป็น `["--directory", "<path>", "run", "windows-mcp", "serve"]`*

  4. เปิด Qwen Code ใหม่
</details>

<details>
  <summary>ติดตั้งใน Codex (CLI และแอปเดสก์ท็อป)</summary>
  1. ติดตั้ง Codex CLI หากใช้แอป Codex บนเดสก์ท็อปให้ข้ามขั้นตอนนี้

```shell
npm install -g @openai/codex
```
  2. เปิดไฟล์ `%USERPROFILE%/.codex/config.toml`
  3. เพิ่มการตั้งค่า `windows-mcp` แล้วบันทึก

```toml
[mcp_servers.windows-mcp]
command="uvx"
args=[
  "windows-mcp",
  "serve"
]
startup_timeout_sec=60
```
*หมายเหตุ: หากต้องการรันจากซอร์สโค้ด ให้เปลี่ยน command เป็น `uv` และ args เป็น `["--directory", "<path>", "run", "windows-mcp", "serve"]`*

*หมายเหตุ: Codex CLI แอปเดสก์ท็อป และส่วนขยายของ IDE ใช้การตั้งค่านี้ร่วมกัน ตั้งครั้งเดียวจึงใช้ได้ทั้งหมด โดยค่าเริ่มต้น Codex รอให้เซิร์ฟเวอร์เริ่มทำงานเพียง 10 วินาที แต่การเรียก `uvx` ครั้งแรกต้องดาวน์โหลด dependency จึงควรคงค่า `startup_timeout_sec` ไว้*

  4. เปิด Codex CLI หรือแอปเดสก์ท็อปใหม่
</details>

<details>
  <summary>ติดตั้งใน Autohand Code</summary>

  เพิ่มเซิร์ฟเวอร์ stdio ที่เผยแพร่แล้วจากเทอร์มินัลของ Windows:

  ```shell
  autohand mcp add windows-mcp uvx windows-mcp serve
  ```

  หากต้องการเก็บการตั้งค่าเซิร์ฟเวอร์ไว้ในโปรเจกต์ปัจจุบัน ให้เพิ่ม `--scope project` หลัง `add` ดูวิธีติดตั้งและรายละเอียดของ CLI ล่าสุดได้ที่ [Autohand Code](https://github.com/autohandai/code-cli/)
</details>

<details>
  <summary>ติดตั้งใน Claude Code</summary>

  1. ติดตั้ง [Claude Code](https://code.claude.com/docs/en/setup):

```shell
npm install -g @anthropic-ai/claude-code
```

  2. ตั้งค่าเซิร์ฟเวอร์:

  **ตัวเลือก A: ติดตั้งจาก PyPI (แนะนำ)**

  ใช้ `uvx` เพื่อรันเวอร์ชันล่าสุดจาก PyPI โดยตรง

  ```shell
  claude mcp add --transport stdio windows-mcp -- uvx windows-mcp serve
  ```

  **ตัวเลือก B: ติดตั้งจากซอร์สโค้ด**

  1. โคลน repository:
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. รันคำสั่งต่อไปนี้ในเทอร์มินัล:
  ```shell
  claude mcp add --transport stdio windows-mcp -- uv --directory "<path>" run windows-mcp serve
  ```

  *หมายเหตุ: หากต้องการให้ใช้เซิร์ฟเวอร์ได้ในทุกโปรเจกต์ ให้เพิ่ม `--scope user` ในคำสั่ง*

  3. เปิด Claude Code ในเทอร์มินัลอีกครั้ง ขอให้สนุก 🥳

  **หมายเหตุ:** หากพบข้อผิดพลาด "Connection closed" บน Windows ให้ใช้พาธเต็มของ `uvx.exe`:

  ```shell
  claude mcp add --transport stdio windows-mcp -- C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve
  ```

  หากต้องการตรวจว่าลงทะเบียนเซิร์ฟเวอร์แล้ว ให้รัน `claude mcp list` ส่วนภายใน Claude Code ให้ใช้ `/mcp` เพื่อดูสถานะของเซิร์ฟเวอร์

  **เวลารอตอนเริ่มทำงาน** Claude Code รอให้เซิร์ฟเวอร์ MCP เริ่มทำงาน 30 วินาที (`MCP_TIMEOUT`) การเรียก `uvx` ครั้งแรกต้องดาวน์โหลดและติดตั้ง dependency และบนเครื่องที่มีภาระมากหรือมีโปรแกรมป้องกันไวรัสสแกนอยู่ แม้จะเคยรันมาแล้วก็อาจใช้เวลา 15-30 วินาที เซิร์ฟเวอร์จึงอาจแสดงว่าล้มเหลวใน `/mcp` วิธีแก้คือติดตั้งไว้ล่วงหน้าด้วย `uv tool install windows-mcp` แล้วลงทะเบียน `windows-mcp.exe serve` หรือเพิ่มเวลารอก่อนเริ่ม Claude Code:

  ```powershell
  $env:MCP_TIMEOUT = "120000"; claude
  ```

  **ตัวแปรสภาพแวดล้อม** ส่งการตั้งค่าด้วย `--env` เช่น ปิดการเก็บข้อมูลการใช้งาน:

  ```shell
  claude mcp add --transport stdio --env ANONYMIZED_TELEMETRY=false windows-mcp -- uvx windows-mcp serve
  ```

  **ผลลัพธ์ขนาดใหญ่** Claude Code จะเตือนเมื่อผลลัพธ์ของเครื่องมือเกิน 10,000 โทเค็น และจำกัดไว้ที่ 25,000 โทเค็น (`MAX_MCP_OUTPUT_TOKENS`) ข้อความที่ยาวเกิน 50,000 อักขระจะถูกบันทึกลงไฟล์แทน ยกเว้น `Snapshot` ที่แสดงในผลลัพธ์ได้โดยตรงถึง 100,000 อักขระ หากแค่ต้องการดูหน้าจอ ให้ใช้ `Screenshot` แทน `Snapshot` และส่ง `region` หรือ `display` เพื่อจับเฉพาะส่วนที่ต้องการ หาก UI tree ใหญ่เกินไป ให้ลดค่า `WINDOWS_MCP_MAX_TREE_ELEMENTS` หรือส่ง `max_tree_elements` เมื่อเรียก `Snapshot` ในครั้งนั้น

  **WSL (Windows Subsystem for Linux)**

  หากรัน Claude Code จาก WSL เซิร์ฟเวอร์ MCP ยังต้องทำงานฝั่ง Windows (เพราะต้องใช้ API ของ Windows ในการควบคุม UI แบบอัตโนมัติ) ให้ใช้ `powershell.exe` เป็นคำสั่งเพื่อเชื่อม WSL กับ Windows:

  1. ติดตั้ง `uv` บน **Windows** (จากเทอร์มินัล PowerShell):
  ```powershell
  irm https://astral.sh/uv/install.ps1 | iex
  ```

  2. ลงทะเบียนเซิร์ฟเวอร์จาก **เทอร์มินัลของ WSL**:
  ```shell
  claude mcp add windows-mcp --transport stdio -s user -- powershell.exe -Command "C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve"
  ```

  แทนที่ `<user>` ด้วยชื่อผู้ใช้ Windows ของคุณ แฟล็ก `-s user` ทำให้ใช้เซิร์ฟเวอร์ได้ในทุกโปรเจกต์

  3. เปิด Claude Code ใหม่แล้วตรวจสอบด้วย `/mcp`
</details>

## Agent Skills / Marketplace ของปลั๊กอิน

repository นี้มีปลั๊กอินสกิลชื่อ `windows-mcp` อยู่ใน `plugins/windows-mcp` ซึ่งไม่ผูกกับเอเจนต์ตัวใดตัวหนึ่ง และมีรายชื่ออยู่ใน marketplace แบบทั่วไปที่ `.agents/plugins/marketplace.json` ตัวอย่างด้านล่างใช้ Claude Code กับ Codex แต่เอเจนต์ใดก็ตามที่เข้าใจโครงสร้าง marketplace แบบนี้ก็ติดตั้งปลั๊กอินเดียวกันได้

### Claude Code

ใน Claude Code ให้เพิ่ม repository นี้เป็น marketplace ของปลั๊กอิน แล้วติดตั้งปลั๊กอิน `windows-mcp` จาก `/plugin`:

```shell
/plugin marketplace add CursorTouch/Windows-MCP
```

### Codex

```shell
codex plugin marketplace add CursorTouch/Windows-MCP
codex plugin add windows-mcp@windows-mcp
```

เมื่อไดเรกทอรีทำงานคือ repository นี้ Codex จะพบ `.agents/plugins/marketplace.json` โดยอัตโนมัติด้วย

---

## 🖥️ การรัน Windows-MCP

Windows-MCP ทำงานบนเครื่อง Windows ของคุณโดยตรง และเปิดให้ไคลเอนต์ MCP ที่เชื่อมต่ออยู่เรียกใช้เครื่องมือต่าง ๆ ได้

```shell
# Runs with stdio transport (default)
uvx windows-mcp serve

# Or with SSE/Streamable HTTP for network access
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

ปรับพฤติกรรมเพิ่มเติมได้ด้วยตัวแปรสภาพแวดล้อม ซึ่งจะตั้งหรือไม่ก็ได้ ดูที่ [ตัวแปรสภาพแวดล้อม](#-environment-variables) ด้านล่าง

### ความปลอดภัยเมื่อเข้าถึงจากระยะไกล

หากเปิดให้เข้าถึงผ่านเครือข่าย ให้เปิดใช้การยืนยันตัวตนและ TLS:

```shell
windows-mcp serve --transport sse --host 0.0.0.0 \
  --auth-key "your_secret_token" \
  --ip-allowlist "203.0.113.0/24" \
  --ssl-certfile cert.pem --ssl-keyfile key.pem
```

ดูตัวเลือกทั้งหมดที่ [🔐 ความปลอดภัยและการควบคุมการเข้าถึง](#-security--access-control)

### ตัวเลือก transport

| Transport | คำสั่ง | กรณีใช้งาน |
|---|---|---|
| `stdio` (ค่าเริ่มต้น) | `serve --transport stdio` | เชื่อมต่อโดยตรงจากไคลเอนต์ MCP เช่น Claude Desktop, Cursor เป็นต้น |
| `sse` | `serve --transport sse --host HOST --port PORT` | เข้าถึงผ่านเครือข่ายได้ด้วย Server-Sent Events |
| `streamable-http` | `serve --transport streamable-http --host HOST --port PORT` | เข้าถึงผ่านเครือข่ายได้ด้วย HTTP streaming (แนะนำสำหรับการใช้งานจริง) |

---

<a name="-security--access-control"></a>

## 🔐 ความปลอดภัยและการควบคุมการเข้าถึง

### การยืนยันตัวตน
```shell
windows-mcp serve --transport sse --host 0.0.0.0 --auth-key "your_token"
```
ทุกคำขอต้องมีเฮดเดอร์ `Authorization: Bearer your_token`

### รายการ IP ที่อนุญาต
```shell
windows-mcp serve --auth-key "token" --ip-allowlist "203.0.113.0/24,198.51.100.5"
```
จำกัดการเชื่อมต่อเฉพาะช่วง CIDR ที่ระบุ และบล็อก IP ส่วนตัวกับ loopback เป็นค่าเริ่มต้น

### CORS origin

โดยค่าเริ่มต้น **เซิร์ฟเวอร์จะไม่ส่งเฮดเดอร์ CORS ใด ๆ** เบราว์เซอร์จะบล็อกคำขอข้าม origin ตาม Same-Origin Policy ของตัวเอง เว็บไซต์ทั่วไปจึงเข้าถึง control plane ของ MCP ไม่ได้ แม้เซิร์ฟเวอร์จะอยู่บน `localhost` ก็ตาม นอกจากนี้ยังตรวจสอบเฮดเดอร์ Host (ป้องกัน DNS rebinding) ให้โดยอัตโนมัติตามที่อยู่ที่เซิร์ฟเวอร์ bind ไว้

หากต้องการให้ไคลเอนต์ MCP ที่ทำงานในเบราว์เซอร์เข้าถึงเซิร์ฟเวอร์ได้ ให้ระบุรายการ origin ที่อนุญาตอย่างชัดเจน:

```shell
windows-mcp serve --cors-origins "https://my-client.example.com,https://other.example.com"
```

เฉพาะ origin ในรายการเท่านั้นที่จะได้รับเฮดเดอร์ `Access-Control-Allow-Origin` คำขอข้าม origin อื่นทั้งหมดจะถูกเบราว์เซอร์ปฏิเสธ ตัวแปรสภาพแวดล้อมที่เทียบเท่ากันคือ `WINDOWS_MCP_CORS_ORIGINS`

### การเลือกเครื่องมือ
โดยค่าเริ่มต้นจะเปิดใช้เครื่องมือทุกตัว ใช้ `--tools` เพื่อเปิดเฉพาะเครื่องมือที่ระบุ หรือ `--exclude-tools` เพื่อปิดเครื่องมือบางตัว

```shell
windows-mcp serve --tools "Screenshot,Click,Snapshot"   # Enable only these tools
windows-mcp serve --exclude-tools "PowerShell,Registry" # Disable specific tools
```

ชื่อเครื่องมือจะพิมพ์ตัวเล็กหรือตัวใหญ่ก็ได้ หากมีชื่อที่ไม่ตรงกับเครื่องมือใดเลย เซิร์ฟเวอร์จะหยุดพร้อมข้อผิดพลาดที่แสดงรายชื่อเครื่องมือ

### TLS/HTTPS
```shell
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes

windows-mcp serve --ssl-certfile cert.pem --ssl-keyfile key.pem
```

### OAuth 2.0 + PKCE

สำหรับไคลเอนต์ MCP ที่ใช้ OAuth (เช่น Claude Desktop) แทน API key แบบคงที่:

```shell
windows-mcp serve --transport streamable-http --host 0.0.0.0 \
  --ssl-certfile ~/.windows-mcp/cert.pem \
  --ssl-keyfile  ~/.windows-mcp/key.pem \
  --oauth-public-url "https://<host>:8000" \
  --oauth-client-id my-client \
  --oauth-client-secret my-secret
```

**การตั้งค่าของ Claude Desktop:**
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

เซิร์ฟเวอร์ OAuth มีปลายทางดังนี้:
- `GET /.well-known/oauth-authorization-server` — metadata ของเซิร์ฟเวอร์ที่ออกสิทธิ์ (authorization server) (RFC 8414)
- เมื่อใช้ `--oauth-public-url`: `GET /.well-known/oauth-protected-resource` (ต่อท้ายด้วยพาธของ transport เช่น `/mcp` หรือ `/sse`) — metadata ของทรัพยากรที่มีการป้องกัน (protected resource) (RFC 9728) ซึ่งเซิร์ฟเวอร์แจ้งตำแหน่งผ่าน `WWW-Authenticate` ในการตอบกลับ `401`
- `GET /oauth/authorize` — Authorization Code + PKCE (ต้องใช้ `S256`)
- `POST /oauth/token` — แลกโทเค็น (ต้องใช้ client secret)
- `POST /oauth/register` — ปิดใช้งาน ต้องกำหนดไคลเอนต์ไว้ล่วงหน้า

การลงทะเบียนไคลเอนต์แบบไดนามิกถูกปิดไว้ และโดยค่าเริ่มต้น redirect URI ต้องเป็น `http(s)` แบบ loopback เท่านั้น
เมื่อรันหลัง reverse proxy ที่เป็นจุดสิ้นสุดของ TLS (เช่น Nginx, Caddy, Cloudflare Tunnel) หรือเชื่อมต่อกับไคลเอนต์ MCP บนเว็บที่ผู้ให้บริการโฮสต์ไว้ (เช่น ChatGPT, Claude.ai, Gemini):

```shell
windows-mcp serve --transport streamable-http --host 127.0.0.1 --port 8000 \
  --oauth-client-id my-client \
  --oauth-client-secret my-secret \
  --oauth-public-url https://mcp.example.com \
  --oauth-allowed-redirect-uris https://chatgpt.com/connector/oauth/example-callback-id
```

stdio ไม่ใช้ OAuth ส่วน transport แบบ HTTP จะไม่เปิดใช้ OAuth หากมีแต่ค่าว่าง แต่ถ้ามีการตั้งค่า OAuth ข้อใดข้อหนึ่งที่ไม่ว่าง จะต้องระบุทั้ง client ID และ client secret สำหรับลำดับความสำคัญ ค่าจาก CLI มีผลเหนือตัวแปรสภาพแวดล้อม และตัวแปรสภาพแวดล้อมมีผลเหนือ TOML ยกเว้นตัวแปรของ client ID และ client secret ที่เป็นค่าว่าง ซึ่งถือว่าไม่ได้ตั้งไว้ หากต้องการล้าง callback ที่เพิ่มไว้ ให้ส่ง `--oauth-allowed-redirect-uris=` หรือตั้งตัวแปรสภาพแวดล้อมของตัวเลือกนี้เป็นสตริงว่าง หรือใช้ `oauth_allowed_redirect_uris = []` ใน TOML แต่ถ้าลบตัวแปรออก จะกลับไปใช้ค่าใน TOML และเมื่อเปิดใช้ OAuth จะตั้ง public URL เป็นค่าว่างไม่ได้

หากไม่ได้ระบุ public URL เซิร์ฟเวอร์จะยังใช้วิธีค้นหาแบบเดิม (legacy discovery) สำหรับไคลเอนต์ในเครื่อง หากต้องการใช้การค้นหาตาม RFC 9728 ให้ระบุ URL ฐานแบบ HTTPS ที่เข้าถึงได้จากภายนอก โดยรวมพอร์ตและ prefix ของ proxy ถ้ามี แต่ไม่รวมพาธของ transport ส่วน HTTP ใช้ได้เฉพาะเมื่อทดสอบบน loopback นอกจากนี้ ชื่อโฮสต์ต้องเป็น ASCII (โดเมนที่มีอักขระภาษาอื่นให้ใช้ Punycode) และพาธต้องเป็น ASCII ที่เขียนตรงตัว โดยไม่มีการเข้ารหัสด้วยเครื่องหมายเปอร์เซ็นต์ ไม่มีส่วนของพาธที่เป็นจุด (`.` หรือ `..`) และไม่มีเครื่องหมายทับซ้ำกัน

หากใช้ prefix เช่น `/team` ให้ส่งต่อเส้นทางค้นหา `/.well-known/` ที่ระดับรากโดยไม่แก้ไข และตัด `/team` ออกเมื่อส่งต่อ `/team/mcp` และ `/team/oauth/...` ให้ใช้ `/mcp` โดยไม่มีเครื่องหมายทับปิดท้าย เพื่อไม่ให้ proxy เปลี่ยนเส้นทาง สำหรับ SSE แบบเดิม ต้องกำหนดเส้นทางของปลายทางรับข้อความที่เซิร์ฟเวอร์แจ้งไว้ (ค่าเริ่มต้นคือ `/messages/`) ให้ไปยังเซิร์ฟเวอร์เดียวกันที่มีการป้องกันนี้ด้วย

สำหรับ ChatGPT ให้คัดลอก **redirect URI สำหรับใช้งานจริง (production) ให้ตรงทุกตัวอักษร** จากหน้าจัดการเซิร์ฟเวอร์ MCP เนื่องจาก Windows-MCP ไม่ส่ง `iss` ในการตอบกลับการขอสิทธิ์ การเชื่อมต่อใหม่จึงมักใช้ `https://chatgpt.com/connector/oauth/{callback_id}`. ให้แทน ID ตัวอย่างในโค้ดของ CLI และ TOML ด้วยค่าจริง ส่วนการเชื่อมต่อเก่าอาจแสดง URI แบบคงที่ ให้อนุญาตเฉพาะ URI ที่แสดงสำหรับการเชื่อมต่อของคุณเท่านั้น อ่านเพิ่มเติมที่ [การยืนยันตัวตนของ OpenAI](https://developers.openai.com/plugins/build/auth) และ [ข้อควรพิจารณาด้านความปลอดภัย](SECURITY.md#oauth-access)

- `--oauth-public-url` กำหนด `issuer` สาธารณะและ URL ฐานของปลายทางที่ส่งกลับใน metadata ของ `.well-known` และเฮดเดอร์ `WWW-Authenticate` และอนุญาตชื่อโฮสต์นั้นในการตรวจเฮดเดอร์ `Host` เมื่อ bind กับอินเทอร์เฟซแบบ loopback
- `--oauth-allowed-redirect-uris` เพิ่ม redirect URI แบบ HTTPS ที่ต้องตรงกันทุกตัวอักษร นอกเหนือจาก URI `http(s)` แบบ loopback

ใช้ auth key กับ OAuth พร้อมกันได้ โดยเซิร์ฟเวอร์ยอมรับทั้งสองแบบเป็น Bearer token ที่ถูกต้อง

### ไฟล์ตั้งค่า (`~/.windows-mcp/config.toml`)

แทนที่จะส่งแฟล็กทุกครั้ง ให้เก็บการตั้งค่าไว้ใน `~/.windows-mcp/config.toml` แฟล็กของ CLI จะมีผลเหนือค่าในไฟล์ตั้งค่าเสมอ

**ลำดับการค้นหา:**
1. `--config /path/to/config.toml`
2. `~/.windows-mcp/config.toml`

**stdio** — ใช้ในเครื่องเท่านั้น ไม่ต้องตั้งค่าความปลอดภัย:
```toml
[server]
transport = "stdio"
```

**SSE** — เข้าถึงผ่านเครือข่าย พร้อมการยืนยันตัวตนและการจำกัด IP:
```toml
[server]
transport = "sse"
host      = "0.0.0.0"
port      = 8000
auth_key  = "your-secret-key"

[security]
ip_allowlist = ["192.168.1.0/24"]
```

**Streamable HTTP** — พร้อมการยืนยันตัวตน TLS และการปิดเครื่องมือบางตัว:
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

วางไฟล์ใบรับรองและไฟล์คีย์ไว้ในไดเรกทอรีเดียวกัน:

```
~/.windows-mcp/
├── config.toml
├── cert.pem
└── key.pem
```

สร้างใบรับรองแบบลงนามเอง (self-signed) ลงในไดเรกทอรีนั้นโดยตรง:

```shell
mkdir -p ~/.windows-mcp
openssl req -x509 -newkey rsa:4096 \
  -keyout ~/.windows-mcp/key.pem \
  -out ~/.windows-mcp/cert.pem \
  -days 365 -nodes
```

### ภาษาของคำอธิบายเครื่องมือ

คำแนะนำของเซิร์ฟเวอร์ คำอธิบายเครื่องมือ และข้อความบนหน้าจอสองจุด (แถบแจ้ง "AI is controlling this computer" และกล่องโต้ตอบขอเข้าควบคุม) เป็นภาษาอังกฤษโดยค่าเริ่มต้น ตั้ง `language` เป็น `auto` เพื่อใช้ตามภาษาที่ใช้แสดงผลของ Windows เมื่อ Windows-MCP มีคำแปลของภาษานั้นมาให้ หรือตั้งเป็นแท็ก เช่น `zh-CN` ส่วนใดที่ยังไม่ได้แปลจะคงเป็นภาษาอังกฤษ แต่ชื่อหน้าต่าง ปุ่ม และข้อความอื่นบนหน้าจอมาจาก Windows ตามภาษาของ Windows เองเสมอ

```toml
[server]
language = "auto"   # default is "en"; "auto" follows the Windows display language, or use a tag such as "zh-CN"
```

ตั้งค่าได้อีกทางด้วยตัวแปรสภาพแวดล้อม `WINDOWS_MCP_LANGUAGE` แฟล็ก `--language` และการตั้งค่า "Tool Description Language" (ภาษาของคำอธิบายเครื่องมือ) ของส่วนขยาย Claude Desktop แฟล็กมีผลเหนือตัวแปร และตัวแปรมีผลเหนือ `config.toml` ตัวแปรที่เป็นค่าว่างถือว่าไม่ได้ตั้งไว้ ภาษาอังกฤษจะเป็นค่าเริ่มต้นต่อไปจนกว่าเจ้าของภาษาจะตรวจทานคำแปลแล้ว (ถึงตอนนี้ตรวจแล้วเฉพาะภาษาจีน)

คำแปลอยู่ใน `src/windows_mcp/language/` ภาษาละหนึ่งไฟล์ JSON โดยตั้งชื่อตามส่วนที่เป็นภาษาของแท็ก (`en.json`, `zh.json`) แต่ละไฟล์มีรายการ `variants` ซึ่งแต่ละ variant ระบุแท็กของ Windows ที่รองรับ และเก็บ `instructions`, `tools` (`description` ของเครื่องมือ และ `params` สำหรับคำอธิบายพารามิเตอร์) และข้อความบนหน้าจอซึ่งจะใส่หรือไม่ก็ได้ (แถบแจ้งและกล่องโต้ตอบของการเข้าควบคุม ส่วนที่ไม่ได้ใส่ไว้จะคงเป็นภาษาอังกฤษ) ค่า `"*"` ใช้กับทุกแท็กของภาษานั้นที่ไม่มี variant ใดระบุไว้ ดังนั้น `en.json` จึงครอบคลุม en-US, en-GB และแท็กอื่นที่เหลือ:

```json
{
  "language": "zh",
  "variants": [
    {"tags": ["zh-CN", "zh-SG"], "instructions": "…", "tools": {"Click": {"description": "…"}}},
    {"tags": ["zh-TW", "zh-HK", "zh-MO"], "instructions": "…", "tools": {"Click": {"description": "…"}}}
  ]
}
```

variant หนึ่ง ๆ จะแปลเพียงบางส่วนก็ได้ ส่วนที่เหลือจะมาจาก variant `"*"` ของไฟล์เดียวกันก่อน แล้วจึงมาจาก `en.json` หากไฟล์ไม่มี `"*"` (เช่น ภาษาจีน ซึ่งแต่ละ variant ใช้ตัวอักษรคนละแบบ) แท็กที่ไม่ได้ระบุไว้จะใช้ภาษาอังกฤษทันที ส่วนไฟล์ `en.json` คือข้อความอังกฤษชุดเดียวกับที่โค้ดลงทะเบียน และจะมีเทสต์ที่ล้มเหลวหากสองที่นี้ไม่ตรงกัน จึงต้องแก้ไฟล์นี้ทุกครั้งที่เปลี่ยนคำอธิบายเครื่องมือหรือคำแนะนำของเซิร์ฟเวอร์ ส่วนคำแปลไม่มีการตรวจเทียบกับข้อความอังกฤษที่เปลี่ยนภายหลัง จึงควรแก้คำแปลไปพร้อมกัน หรือระบุใน pull request ว่าคำแปลใดยังอธิบายตามข้อความเดิม

คำแปลที่มีมาให้ ได้แก่ ภาษาจีน (ตัวย่อ: zh-CN, zh-SG ตัวเต็ม: zh-TW, zh-HK, zh-MO) ญี่ปุ่น เกาหลี สเปน โปรตุเกส (แบบบราซิล ใช้กับ pt-PT ด้วย) เยอรมัน ฝรั่งเศส และรัสเซีย คำแปลเหล่านี้ร่างขึ้นโดยยังไม่มีเจ้าของภาษาตรวจทาน จึงยินดีรับการแก้ไข โดยเฉพาะชื่อที่แสดงบนหน้าจอของ Windows เช่น คำสั่ง "Move to front" ในเมนู Start ซึ่งยังไม่มีคำแปลใดยืนยันได้

<a name="desktop-control"></a>

### การควบคุมเดสก์ท็อป

การควบคุมเดสก์ท็อปเปิดใช้เป็นค่าเริ่มต้นด้วยนโยบาย **relaxed** คือการกระทำต่อเดสก์ท็อปโดยตรงต้องผ่านด่านควบคุม ส่วนเครื่องมือที่ทำงานเบื้องหลังจะทำงานได้ระหว่างที่คุณใช้คอมพิวเตอร์อยู่ ตั้งค่าได้ใน `~/.windows-mcp/config.toml` (หรือปิดทั้งหมดด้วย `enabled = false`):

```toml
[control]
enabled = true
policy = "relaxed"
idle_timeout_seconds = 10.0
consent_countdown_seconds = 10
```

หรือกำหนดเฉพาะการเริ่มเซิร์ฟเวอร์ MCP ครั้งนั้น:

```shell
windows-mcp serve --no-control
windows-mcp serve --control --control-idle-timeout 3
windows-mcp serve --control-policy strict
```

ในอาร์กิวเมนต์สำหรับเริ่มเซิร์ฟเวอร์ของไคลเอนต์ MCP ให้วางตัวเลือกเหล่านี้ไว้หลัง `serve` ลำดับความสำคัญคือ CLI > ตัวแปรสภาพแวดล้อม > TOML > ค่าเริ่มต้น หากระบุ `--control` จะมีผลเหนือ `enabled = false` ส่วนเวลารอต้องเป็นจำนวนวินาทีที่มากกว่าศูนย์และไม่เป็นอนันต์ (ใช้ทศนิยมได้) การตั้งเป็นศูนย์ไม่ใช่การปิดการควบคุม และค่าเริ่มต้นยังคงเป็น 10 วินาที

เมื่อเปลี่ยนค่าเหล่านี้แล้ว ให้เริ่มโปรเซสของเซิร์ฟเวอร์ Windows-MCP ใหม่ เพราะไม่มีการโหลดค่าใหม่ระหว่างทำงาน และไม่มีเครื่องมือให้ AI เปลี่ยนการตั้งค่า ส่วน `ControlStatus` จะรายงานค่า `enabled`, `policy` และ `idle_timeout_seconds` ที่มีผลอยู่ และแสดงสถานะ `disabled` เมื่อปิดการควบคุม

การปิดการควบคุมจะปิดด่านตรวจสิทธิ์ควบคุม การป้องกันอินพุตจริง การเฝ้าดูการดึงการควบคุมกลับ และตัวบ่งชี้การควบคุม เครื่องมือยังใช้ได้และทำงานทีละตัวตามลำดับ รวมถึงยังปล่อยปุ่มคีย์บอร์ดและปุ่มเมาส์ที่จำลองการกดไว้ให้เหมือนเดิม แต่การกระทำของ AI บนเดสก์ท็อปอาจรบกวนการใช้เมาส์และคีย์บอร์ดของคุณ และสคริปต์ PowerShell ก็ควบคุม UI ได้เช่นกัน การตั้งค่าแสงวาบหลังจับภาพหน้าจอเป็นคนละส่วน จึงไม่ได้รับผลกระทบ เมื่อเปิดการควบคุมไว้ ตัวจับเวลาจะเริ่มนับใหม่ทุกครั้งที่มีอินพุตจริง การลดเวลารอจึงไม่ทำให้การเรียกที่ต้องผ่านด่านทำงานได้ระหว่างที่คุณยังใช้คอมพิวเตอร์อยู่

ก่อนที่ AI จะเริ่มควบคุมรอบใหม่ ขอบหน้าจอจะเปลี่ยนเป็นสีเหลืองอำพัน และกล่องโต้ตอบจะนับถอยหลังจาก `consent_countdown_seconds` ปุ่ม **Allow now** (อนุญาตทันที) จะเริ่มการควบคุมทันที และอินพุตในวินาทีแรกหลังจากนั้น (จังหวะที่มือคุณกำลังละจากเมาส์) จะไม่ดึงเดสก์ท็อปกลับ แต่ปุ่มลัดสำหรับดึงการควบคุมกลับยังใช้ได้ ปุ่ม **Deny** (ปฏิเสธ) หรือการปิดกล่องโต้ตอบ จะปฏิเสธการเรียกนั้นด้วย `CONTROL_DENIED` หากไม่มีใครตอบจนนับถอยหลังครบ การควบคุมจะเริ่มขึ้นเอง งานที่รันโดยไม่มีคนเฝ้าจึงทำต่อได้ หากคุณใช้เมาส์หรือคีย์บอร์ดระหว่างนับถอยหลังโดยไม่ตอบ คุณจะยังเป็นผู้ควบคุม และการเรียกนั้นจะคืนค่า `USER_CONTROL` ความยินยอมมีผลจนกว่าคุณจะดึงเดสก์ท็อปกลับ การเรียกครั้งต่อ ๆ ไปของ AI จะไม่ถามซ้ำ แม้เอเจนต์จะปล่อยการควบคุมไปแล้ว กล่องโต้ตอบนี้จะแสดงแม้คุณกำลังใช้คอมพิวเตอร์อยู่ แทนที่จะคืนค่า `USER_CONTROL` แบบเงียบ ๆ เมื่อคุณปฏิเสธ ทำงานต่อโดยไม่สนใจกล่องโต้ตอบ หรือดึงเดสก์ท็อปกลับจาก AI การเรียกหลังจากนั้นจะคืนค่า `USER_CONTROL` โดยไม่ถาม จนกว่าคุณจะไม่ได้ใช้เครื่องนานครบ `idle_timeout_seconds` หากต้องการให้เริ่มการควบคุมโดยไม่ถาม ให้ตั้ง `consent_countdown_seconds = 0` (ค่าที่รับได้คือ 0–60)

ระหว่างที่ AI ควบคุม การขยับเมาส์เล็กน้อยจะยังถูกบล็อกโดยไม่หยุดเครื่องมือที่กำลังทำงาน การดึงการควบคุมกลับด้วยเมาส์จะบวกสะสมระยะของการเคลื่อนไหวแบบ relative raw input แต่ละครั้ง รวมถึงการขยับไปมา จนครบ 500 หน่วยของอุปกรณ์ตามค่าเริ่มต้น หากหยุดขยับครบ 0.5 วินาทีจะเริ่มนับช่วงใหม่ การสลับอุปกรณ์หรือการเริ่มควบคุมรอบใหม่ก็ล้างยอดสะสมเช่นกัน ปรับเกณฑ์นี้ได้ด้วย `control.mouse_takeover_units` ใน TOML (40–2000) แล้วเริ่มเซิร์ฟเวอร์ใหม่ หน่วยนี้เป็นหน่วยของอุปกรณ์ ไม่ใช่พิกเซลบนหน้าจอ อุปกรณ์ที่ไม่ได้ส่ง relative raw input ที่ระบุตัวอุปกรณ์ได้ เช่น ทัชแพดและอุปกรณ์ป้อนข้อมูลระยะไกลบางรุ่น ต้องใช้ `Ctrl+Alt+Shift+Backspace` เพื่อดึงการควบคุมกลับ การตั้งค่าเดิม `mouse_takeover_pixels` ยังรับได้เพื่อความเข้ากันได้ แต่ไม่มีผลต่อการดึงการควบคุมกลับอีกต่อไป

### นโยบายของด่านควบคุมเดสก์ท็อป

| นโยบาย | การทำงานที่ต้องมีสิทธิ์ควบคุมเดสก์ท็อป |
|---|---|
| `relaxed` (A, ค่าเริ่มต้น) | อินพุตโดยตรง: Click, Type, Scroll, Move, Shortcut, MultiSelect, MultiEdit และ `switch` กับ `resize` ของ App |
| `balanced` (B) | ทุกอย่างใน A รวมถึง PowerShell, Notification, `launch`/`launch_executable` ของ App, `kill` ของ Process และ `set` ของ Clipboard |
| `strict` (C) | เครื่องมือทุกตัวยกเว้น ControlStatus ตรงกับพฤติกรรมของด่านควบคุมแบบเดิม |

ในนโยบาย A และ B เครื่องมือ FileSystem, Registry, Snapshot, Screenshot, Scrape, Wait, WaitFor, DisplayInventory, `list` ของ Process และ `get` ของ Clipboard ไม่ต้องมีสิทธิ์ควบคุม การแบ่งกลุ่มนี้ดูที่การรบกวนเดสก์ท็อป ไม่เกี่ยวกับสิทธิ์การเข้าถึงหรือความปลอดภัยของข้อมูล ทั้งนี้ PowerShell ยังควบคุม UI ได้ และการทำงานกับไฟล์หรือรีจิสทรีก็อาจมีผลข้างเคียงอื่น

การเรียกที่ไม่ต้องผ่านด่านจะไม่ขอสิทธิ์ควบคุมเดสก์ท็อป (lease) ไม่แสดงตัวบ่งชี้ และไม่รอ lock ของเครื่องมือ แต่ข้อจำกัดด้านทรัพยากรที่มีอยู่ยังมีผล เช่น การทำงานของ UI Automation ใช้ worker เฉพาะตัวเดียวกัน WaitFor ที่ใช้เวลานานจึงอาจทำให้งาน UIA อื่นช้าลง แสงวาบหลังจับภาพหน้าจอเป็นคนละส่วน จึงยังทำงานเหมือนเดิม ส่วน `--no-control` ยังให้เครื่องมือทุกตัวทำงานทีละตัวเหมือนเดิม และมีผลเหนือการตรวจสิทธิ์ควบคุมของนโยบาย

ในโหมด relaxed เอเจนต์ควรเลือกทำงานเบื้องหลังก่อน และตกลงกับผู้ใช้เมื่อรู้ว่าจะรบกวนเดสก์ท็อป ควรขออนุญาตก่อนทำสิ่งที่รู้ว่าจะรบกวนโปรเซสของผู้ใช้หรือแย่งโฟกัส โดยใช้การอนุญาตที่ได้รับแล้วซ้ำได้ ข้อเหล่านี้เป็นแนวทางการใช้เครื่องมือ ไม่ใช่การอนุมัติที่เซิร์ฟเวอร์บังคับหรือการติดตามว่าใครเป็นเจ้าของโปรเซส ส่วนเครื่องมือ Clipboard ยังใช้คลิปบอร์ดจริงของ Windows ไม่มีคลิปบอร์ดเสมือน

สำหรับผู้ร่วมพัฒนา: หมวดหมู่ของเครื่องมือและข้อยกเว้นเฉพาะบางโหมดที่มีไม่กี่ข้ออยู่ใน `src/windows_mcp/tools/control_policy.py` ให้แก้ตารางนั้นเมื่อเพิ่มเครื่องมือหรือโหมด เทสต์ที่ตรวจความครบถ้วนของการลงทะเบียนจะจับรายการที่ตกหล่นได้ ส่วนขยายที่ไม่รู้จักจะต้องผ่านด่านไว้ก่อนเพื่อความปลอดภัย อย่าใส่การตัดสินใจเรื่องนโยบายไว้ในโค้ดของเครื่องมือแต่ละตัว

### เมื่อกำหนดตำแหน่งเคอร์เซอร์ไม่สำเร็จ

หาก Windows ปฏิเสธ `SetCursorPos` เครื่องมืออินพุตจะคืนข้อผิดพลาด แทนที่จะรายงานว่าสำเร็จหรือคลิกหรือพิมพ์ต่อในตำแหน่งที่ผิด ให้ตรวจว่าเซิร์ฟเวอร์เข้าถึงเดสก์ท็อปที่รับอินพุตอยู่ได้หรือไม่ และแอปปลายทางทำงานด้วยสิทธิ์ที่สูงกว่าหรือไม่ ข้อผิดพลาดจะมีรหัสข้อผิดพลาดของ Windows เมื่อมีให้ แต่ความล้มเหลวบางกรณีไม่มีรหัสเพิ่มเติม สิ่งที่ให้ตรวจเหล่านี้เป็นคำแนะนำในการวินิจฉัย ไม่ใช่ข้อสรุปของสาเหตุ ทั้งนี้ Windows-MCP จะไม่ยกระดับสิทธิ์ของตัวเอง

### ตัวช่วย `auth`

สร้าง auth key และบันทึกการตั้งค่าที่ใช้งานได้ลงใน `~/.windows-mcp/config.toml`:

```shell
windows-mcp auth
```

สร้าง auth key พร้อมใบรับรอง TLS แบบลงนามเอง:

```shell
windows-mcp auth --transport streamable-http --host 0.0.0.0 --port 8000 --with-tls
```

คำสั่งนี้เขียน auth key ลงในไฟล์ตั้งค่า สร้าง `cert.pem` กับ `key.pem` ได้ และแสดงตัวอย่างการตั้งค่าไคลเอนต์ MCP สำหรับ transport ที่เลือก

### การป้องกัน SSRF
เครื่องมือ `Scrape` จะบล็อก IP ส่วนตัว, loopback, link-local, URL ที่มีข้อมูลเข้าสู่ระบบฝังอยู่ และ scheme ที่ไม่ใช่ HTTP

---

<a name="-environment-variables"></a>

## ⚙️ ตัวแปรสภาพแวดล้อม

ตัวแปรทั้งหมดจะตั้งหรือไม่ก็ได้ เว้นแต่จะระบุไว้เป็นอย่างอื่น ตั้งผ่านคีย์ `env` ใน `claude_desktop_config.json` (หรือการตั้งค่าที่เทียบเท่าของไคลเอนต์ MCP ที่คุณใช้)

### Screenshot และ Snapshot

| ตัวแปร | ค่าเริ่มต้น | คำอธิบาย |
|---|---|---|
| `WINDOWS_MCP_SCREENSHOT_SCALE` | `1.0` | อัตราย่อขนาดที่ใช้กับภาพหน้าจอก่อนเข้ารหัส รับเลขทศนิยมในช่วง `0.1`–`1.0` โดยค่าเริ่มต้นภาพยังถูกจำกัดไว้ที่ 1920x1080 ด้วย (ดู `WINDOWS_MCP_MAX_IMAGE_SIZE`) และจะใช้อัตราที่น้อยกว่าระหว่างสองค่านี้ ภาพเต็มจอของจอ 3840x2160 จึงได้ขนาด 1920x1080 ไม่ว่าจะตั้งค่าใดตั้งแต่ `0.5` ถึง `1.0` (จอ 2560x1440: ค่าใดก็ได้ตั้งแต่ `0.75` ถึง `1.0`) มีเพียงค่าที่ต่ำกว่านั้นที่ทำให้ภาพเล็กลง เช่น `0.25` ได้ 960x540 บนจอ 4K ส่วน `region` ขนาด 1160x140 ที่ `0.75` จะได้ 870x105 ให้ลดค่านี้หากภาพหน้าจอยังเกินขีดจำกัด 1 MB ต่อผลลัพธ์ของเครื่องมือใน Claude Desktop เมื่อเพดานขนาดภาพทำให้ค่าที่คุณตั้งไว้ลดลง จะบันทึกคำเตือนลง log หนึ่งครั้ง |
| `WINDOWS_MCP_MAX_IMAGE_SIZE` | `1920x1080` | ขนาดภาพใหญ่ที่สุดที่ Screenshot และ Snapshot ส่งคืน ในรูปแบบ `WIDTHxHEIGHT` (เช่น `3840x2160`) ภาพที่ใหญ่กว่าจะถูกย่อให้พอดี และจะใช้อัตราที่น้อยกว่าระหว่างค่านี้กับ `WINDOWS_MCP_SCREENSHOT_SCALE` ตั้งเป็น `none` (หรือ `off`, `0`) เพื่อยกเลิกเพดาน ซึ่งทำให้จับภาพจอ 4K แบบ 1:1 ได้เมื่อใช้ `WINDOWS_MCP_SCREENSHOT_SCALE=1.0` ภาพ PNG ขนาด 4K เต็มอาจเกินขีดจำกัด 1 MB ต่อผลลัพธ์ของเครื่องมือใน Claude Desktop หากค่าไม่ถูกต้อง จะบันทึกลง log และใช้ค่าเริ่มต้น |
| `WINDOWS_MCP_SCREENSHOT_BACKEND` | `auto` | แบ็กเอนด์สำหรับจับภาพหน้าจอ ค่าที่รับได้: `auto` (ลอง dxcam → mss → pillow ตามลำดับ), `dxcam`, `mss`, `pillow` ให้ใช้ `mss` หรือ `pillow` หาก `dxcam` ใช้ไม่ได้หรือมีปัญหากับ GPU ของคุณ |
| `WINDOWS_MCP_DXCAM_IDLE_SECONDS` | `30` | จำนวนวินาทีที่แบ็กเอนด์ `dxcam` เก็บตัวจับภาพของจอและเฟรมล่าสุดไว้ (6–25 MB ต่อจอ) นับจากภาพหน้าจอล่าสุดของจอนั้น ภาพหน้าจอที่จับต่อเนื่องกันภายในช่วงนี้จะใช้ตัวจับภาพเดิม เมื่อพ้นช่วงนี้จะปล่อยทั้งสองอย่าง และการจับภาพครั้งถัดไปจะเสียเวลาเตรียมใหม่หนึ่งครั้งราว 0.1 วินาที หากไม่ได้ตั้งหรือเป็นค่าว่าง จะใช้ค่าเริ่มต้นโดยไม่แจ้งเตือน ค่าที่ไม่ใช่ตัวเลข, `nan`/`inf` หรือค่า `<= 0` จะบันทึกคำเตือนและใช้ค่าเริ่มต้น ค่าที่เกินค่าสูงสุดของตัวจับเวลาของแพลตฟอร์ม (ราว 49.7 วัน) จะถูกลดลงมาเท่าค่าสูงสุดนั้นพร้อมคำเตือน อ่านค่าครั้งเดียวตอนเริ่มทำงาน |
| `WINDOWS_MCP_PROFILE_SNAPSHOT` | _(ปิดใช้งาน)_ | ตั้งเป็น `1`, `true`, `yes` หรือ `on` เพื่อบันทึกเวลาของแต่ละขั้นตอนลง log เมื่อเรียก Screenshot/Snapshot มีประโยชน์ในการหาสาเหตุที่จับภาพช้า |
| `WINDOWS_MCP_DISABLE_FLASH` | _(ปิดใช้งาน)_ | ตั้งเป็น `1`, `true`, `yes` หรือ `on` เพื่อไม่ให้แสดงกรอบเรืองแสงสีส้มแดงที่ปรากฏรอบบริเวณที่จับภาพชั่วครู่หลังจับภาพหน้าจอทุกครั้ง กรอบนี้วาดบนหน้าต่างโปร่งใสที่อยู่บนสุดเสมอ *หลังจาก* จับภาพแล้ว จึงไม่ติดไปในภาพ |
| `WINDOWS_MCP_MERGE_WORD_NODES` | เปิดสำหรับ Chromium/Electron | รวมโหนดปลาย `Word` ที่อยู่ติดกันในบรรทัดข้อความเดียวกันให้เป็นโหนดเดียว เปิดเป็นค่าเริ่มต้นสำหรับหน้าต่าง Chromium และ Electron ซึ่งดูจากชื่อคลาสของหน้าต่างระดับบนสุดที่ขึ้นต้นด้วย `Chrome_WidgetWin` หรือเท่ากับ `Chrome_RenderWidgetHostHWND` (Chrome, Edge, VS Code, Cursor, Slack, Discord และแอปในกลุ่มเดียวกัน) แอปเหล่านี้อาจรายงานหนึ่งคำต่อหนึ่งตัวอักษร อักษร CJK แต่ละตัวจึงกลายเป็นโหนดของตัวเอง และอาจกินพื้นที่ส่วนใหญ่ของผลลัพธ์จาก `Snapshot` การรวมจะเหลือโหนดที่คลิกได้หนึ่งโหนดต่อข้อความหนึ่งช่วง แอปอื่น รวมถึง Firefox และ Notepad จะยังปิดไว้ เพื่อให้คลิกทีละคำได้ ตั้งเป็น `1`, `true`, `yes` หรือ `on` เพื่อรวมในทุกหน้าต่าง หรือ `0`, `false`, `no` หรือ `off` เพื่อแยกทุกคำ หากไม่ได้ตั้ง เป็นค่าว่าง หรือเป็นค่าที่ไม่รู้จัก จะใช้ค่าเริ่มต้นนี้ |

### การยกเว้นโปรเซสจากการไล่อ่านของ UI Automation

| ตัวแปร | ค่าเริ่มต้น | คำอธิบาย |
|---|---|---|
| `WINDOWS_MCP_EXCLUDE_PROCESSES` | _(ไม่มี)_ | ชื่อไฟล์ของโปรเซส (ไม่รวมพาธ) คั่นด้วยจุลภาค ซึ่งหน้าต่างของโปรเซสเหล่านี้จะถูกยกเว้นจากข้อมูลหน้าต่างและการไล่อ่าน tree ของ UI Automation เช่น `Code.exe,Cursor.exe` การเทียบชื่อไม่สนใจตัวพิมพ์เล็กใหญ่และต้องตรงทั้งชื่อ ใช้ wildcard หรือ regular expression ไม่ได้ หากไม่ได้ตั้งหรือเป็นค่าว่าง จะทำงานเหมือนปัจจุบัน |

แอปพลิเคชันบางตัวมี accessibility tree ที่อาจช้าหรือไม่ตอบสนองระหว่างการไล่อ่านของ UI Automation เนื่องจาก `Snapshot` และ `WaitFor` อาจไล่อ่านทั้งหน้าต่างที่ใช้งานอยู่และหน้าต่างระดับบนสุดอื่นที่ถูกเลือกให้เก็บ tree เพียง accessibility provider ที่มีปัญหาตัวเดียวก็ทำให้การเก็บข้อมูลทั้งหมดค้างได้

ให้ตั้งค่า:

```text
WINDOWS_MCP_EXCLUDE_PROCESSES=Code.exe,Cursor.exe
```

ระบุโปรเซสด้วยชื่อไฟล์โปรแกรม (ไม่รวมพาธ) คั่นด้วยจุลภาค การเทียบชื่อจะตัดช่องว่างหัวท้ายออกก่อนและไม่สนใจตัวพิมพ์เล็กใหญ่ รายการว่างจะถูกข้าม และชื่อที่ซ้ำกันไม่มีผลเสีย

หน้าต่างจะถูกยกเว้น *ก่อน* มีการเรียก UI Automation ใด ๆ กับหน้าต่างนั้น Snapshot จึงไม่แตะ accessibility provider ของหน้าต่างนั้นเลยระหว่างเก็บข้อมูล หน้าต่างที่ถูกยกเว้นจะไม่อยู่ในรายการหน้าต่าง ข้อมูลหน้าต่างที่ใช้งานอยู่ และ accessibility tree และจะไม่ถูกรายงานว่าเก็บข้อมูลไม่สำเร็จ หากหน้าต่างที่อยู่ด้านหน้าเป็นของโปรเซสที่ถูกยกเว้น จะรายงานว่าไม่มีหน้าต่างที่ใช้งานอยู่ หากหาโปรเซสที่เป็นเจ้าของหน้าต่างไม่ได้ จะสอบถามและไล่อ่านหน้าต่างนั้นตามปกติ

นี่เป็นกลไกการยกเว้น ซึ่งช่วยบรรเทาปัญหา ไม่ใช่การแก้ปัญหา [#383](https://github.com/CursorTouch/Windows-MCP/issues/383) ให้หมดทุกรูปแบบ โดยจะข้ามเฉพาะโปรเซสที่คุณระบุ หน้าต่างที่มีปัญหาแต่ไม่ได้อยู่ในรายการก็ยังทำให้การเก็บข้อมูลค้างได้

เมื่อ UI Automation ไล่อ่านองค์ประกอบลูกของเบราว์เซอร์ที่ใช้ Chromium (`chrome.exe`, `msedge.exe`, `brave.exe`) แล้ว เบราว์เซอร์จะเปิดระบบช่วยการเข้าถึงของเว็บ (web accessibility) ค้างไว้จนกว่าจะปิดเบราว์เซอร์ แม้ Windows-MCP จะปล่อยการอ้างอิงและปิดตัวไปแล้วก็ตาม ([#660](https://github.com/CursorTouch/Windows-MCP/issues/660)) คุณดูโหนดที่ทำงานอยู่และไคลเอนต์ UIA ที่เชื่อมต่ออยู่ได้ที่ `chrome://accessibility` หรือ `edge://accessibility` และเพิ่มชื่อไฟล์โปรแกรมของเบราว์เซอร์ลงใน `WINDOWS_MCP_EXCLUDE_PROCESSES` ได้หากไม่ต้องใช้ UI tree จากเบราว์เซอร์นั้น

### หน้าต่างของโปรแกรมที่เปิดเซิร์ฟเวอร์

| ตัวแปร | ค่าเริ่มต้น | คำอธิบาย |
|---|---|---|
| `WINDOWS_MCP_EXCLUDE_HOST_PROCESS` | _(เปิดสำหรับ `stdio` ปิดสำหรับ `sse` และ `streamable-http`)_ | กำหนดว่าจะกันหน้าต่างของโปรแกรมที่เปิดเซิร์ฟเวอร์ออกจาก UI Automation หรือไม่ ตั้งเป็น `1`, `true`, `yes` หรือ `on` เพื่อข้ามหน้าต่างเหล่านั้น หรือ `0`, `false`, `no` หรือ `off` เพื่อให้ UI Automation สอบถามได้ ค่าที่ตั้งไว้มีผลไม่ว่าจะใช้ transport ใด |

ไคลเอนต์ MCP ที่เริ่ม Windows-MCP ผ่าน stdio เป็นโปรเซสแม่ของเซิร์ฟเวอร์ เมื่อไคลเอนต์นั้นเป็นแอป Electron (VS Code, Cursor, Claude Desktop) เคยพบว่าการที่ UI Automation เรียกเข้าไปในหน้าต่างของไคลเอนต์เองทำให้แอปค้าง แล้ว Windows ก็ปิดแอปไปพร้อมกับเซสชัน ([#383](https://github.com/CursorTouch/Windows-MCP/issues/383)) ดังนั้นเมื่อใช้ stdio เซิร์ฟเวอร์จะถือว่าหน้าต่างของทุกโปรเซสในสายการเปิดของตัวเองถูกยกเว้นเป็นค่าเริ่มต้น เหมือนกับระบุไว้ใน `WINDOWS_MCP_EXCLUDE_PROCESSES` คือจะถูกข้ามก่อนการเรียก UI Automation ใด ๆ และไม่อยู่ในรายการหน้าต่าง ข้อมูลหน้าต่างที่ใช้งานอยู่ และ accessibility tree ภาพหน้าจอยังแสดงหน้าต่างเหล่านี้ และเครื่องมืออินพุตยังทำงานกับหน้าต่างเหล่านี้ตามพิกัดได้ แต่ `App` จะค้นหาด้วยชื่อเพื่อสลับไปหาหรือปรับขนาดไม่ได้

สายการเปิดคือโปรเซสแม่ของเซิร์ฟเวอร์ โปรเซสแม่ของโปรเซสนั้น และไล่ขึ้นไปเรื่อย ๆ โดยหยุดก่อนถึงเชลล์ของเดสก์ท็อป (`explorer.exe`) แถบงาน เดสก์ท็อป และหน้าต่าง File Explorer จึงไม่ได้รับผลกระทบเลย การจับคู่หน้าต่างดูจากโปรเซสที่เป็นเจ้าของ ไม่ใช่ชื่อโปรแกรม แอปเดียวกันที่เปิดอีกชุดเป็นโปรเซสแยกจึงยังถูกไล่อ่านตามปกติ ส่วนทุกหน้าต่างของโปรเซสที่อยู่ในสายการเปิดจะถูกข้าม เซิร์ฟเวอร์ที่เริ่มเองจากเทอร์มินัลจะมีเทอร์มินัลนั้นอยู่ในสายการเปิดด้วย

เซิร์ฟเวอร์ที่ใช้ `sse` หรือ `streamable-http` ถูกเริ่มแยกจากไคลเอนต์ โปรเซสแม่จึงเป็นเทอร์มินัลหรือเซอร์วิส ไม่ใช่ไคลเอนต์ ในกรณีนี้จะไม่ยกเว้นหน้าต่างใด เว้นแต่คุณตั้ง `WINDOWS_MCP_EXCLUDE_HOST_PROCESS=1`

หน้าต่างที่ถูกกันออกจะถูกนับไว้ เพื่อไม่ให้เข้าใจผิดว่า "ไม่มีหน้าต่างนั้น" โดย `Snapshot` จะปิดท้ายรายการหน้าต่างด้วย `Not listed: N window(s) of the program that launched this server` และจะแจ้งไว้ใต้หน้าต่างที่โฟกัสอยู่ เมื่อหน้าต่างที่อยู่ด้านหน้าเป็นหนึ่งในนั้น ส่วน `App` จะเพิ่มบรรทัดนี้เมื่อค้นหาหน้าต่างด้วยชื่อไม่พบ และ `WaitFor` จะบอกสาเหตุเมื่อหมดเวลารอหน้าต่างที่ใช้งานอยู่

ตั้ง `WINDOWS_MCP_EXCLUDE_HOST_PROCESS=0` หากต้องการให้ Snapshot หรือ `App` ทำงานกับหน้าต่างของไคลเอนต์เอง

### เวลารอของ UI Automation

| ตัวแปร | ค่าเริ่มต้น | คำอธิบาย |
|---|---|---|
| `WINDOWS_MCP_UIA_CONNECTION_TIMEOUT_MS` | `2000` | จำนวนมิลลิวินาทีที่ UI Automation รอเชื่อมต่อกับ accessibility provider ของหน้าต่าง ก่อนถือว่าหน้าต่างนั้นล้มเหลว ต้องเป็นจำนวนเต็มบวก ค่าอื่นจะใช้ค่าเริ่มต้น |
| `WINDOWS_MCP_UIA_TRANSACTION_TIMEOUT_MS` | `5000` | จำนวนมิลลิวินาทีที่การเรียก UI Automation ไปยัง provider หนึ่งครั้งใช้ได้ก่อนถือว่าล้มเหลว ต้องเป็นจำนวนเต็มบวก ค่าอื่นจะใช้ค่าเริ่มต้น |

เมื่อหน้าต่างหยุดตอบสนองต่อ UI Automation (UI thread ไม่ว่าง ติด deadlock หรือยังเริ่มทำงานไม่เสร็จ) `Snapshot`, `WaitFor` และเครื่องมืออื่นที่ใช้ UI tree จะข้ามหน้าต่างนั้นหลังหมดเวลารอหนึ่งครั้ง หน้าต่างนั้นจะถูกรายงานว่าเก็บข้อมูลไม่สำเร็จ และยังคืนข้อมูลส่วนที่เหลือของเดสก์ท็อปให้ เดิมทีการเรียกจะรอจนกว่าหน้าต่างจะกลับมาตอบสนอง และการเรียกเครื่องมือทุกครั้งหลังจากนั้นต้องต่อคิวรอ ให้เพิ่มค่าเหล่านี้เฉพาะเมื่อแอปพลิเคชันจำเป็นต้องใช้เวลานานขึ้นจริงต่อการเรียก accessibility หนึ่งครั้ง หากต้องการเลิกไล่อ่านแอปพลิเคชันหนึ่งไปเลย ให้ใช้ `WINDOWS_MCP_EXCLUDE_PROCESSES`

### การตั้งค่าการควบคุมเดสก์ท็อป

หากพลาดเหตุการณ์ปล่อยปุ่มจริงของคีย์บอร์ดหรือเมาส์ ตัวเฝ้าดูอินพุตจะตรวจปุ่มที่ยังค้างในบันทึกว่ากดอยู่ หลังไม่มีการใช้งานครบเวลารอที่ตั้งไว้ เมื่อตรวจพบว่าปล่อยทุกปุ่มแล้วห้าครั้งติดต่อกัน โดยแต่ละครั้งห่างกันอย่างน้อย 100 ms จะล้างบันทึกที่ค้างอยู่ หากมีอินพุตจริงเข้ามาใหม่หรือพบว่ามีปุ่มกดค้างอยู่ จะเริ่มนับการยืนยันใหม่ กลไกนี้เป็นแบบ best-effort คือผลลัพธ์ศูนย์จาก `GetAsyncKeyState` จะนับว่าปล่อยแล้ว แม้ในกรณีที่ Windows ให้สถานะไม่ได้ การตรวจซ้ำช่วยกรองค่าที่คลาดเคลื่อนชั่วคราว แต่แยกไม่ออกหากการสอบถามล้มเหลวต่อเนื่อง

| ตัวแปร | ค่าเริ่มต้น | คำอธิบาย |
|---|---|---|
| `WINDOWS_MCP_CONTROL` | `true` | เปิดใช้การประสานการควบคุมเดสก์ท็อป ตั้งเป็น `false` เพื่อปิด เทียบเท่ากับ `--control/--no-control` ต้องเริ่มเซิร์ฟเวอร์ใหม่จึงจะมีผล |
| `WINDOWS_MCP_CONTROL_POLICY` | `relaxed` | นโยบายของด่านควบคุม: `relaxed`, `balanced` หรือ `strict` เทียบเท่ากับ `--control-policy` ต้องเริ่มเซิร์ฟเวอร์ใหม่จึงจะมีผล |
| `WINDOWS_MCP_CONTROL_IDLE_TIMEOUT` | `10.0` | เวลารอขณะไม่มีการใช้งาน เป็นจำนวนวินาทีที่มากกว่าศูนย์และไม่เป็นอนันต์ เทียบเท่ากับ `--control-idle-timeout` ต้องเริ่มเซิร์ฟเวอร์ใหม่จึงจะมีผล |

### ความปลอดภัย

| ตัวแปร | ค่าเริ่มต้น | คำอธิบาย |
|---|---|---|
| `WINDOWS_MCP_AUTH_KEY` | _(ไม่มี)_ | Bearer token ที่ต้องมีในทุกคำขอ HTTP ใช้แทนแฟล็ก `--auth-key` ของ CLI ได้ |
| `WINDOWS_MCP_IP_ALLOWLIST` | _(ไม่มี)_ | รายการ IP ของไคลเอนต์หรือช่วง CIDR ที่อนุญาต คั่นด้วยจุลภาค (เช่น `203.0.113.0/24,198.51.100.5`) ใช้แทนแฟล็ก `--ip-allowlist` ของ CLI ได้ |
| `WINDOWS_MCP_CORS_ORIGINS` | _(ไม่มี)_ | รายการ origin ที่อนุญาตให้ส่งคำขอข้าม origin จากเบราว์เซอร์ คั่นด้วยจุลภาค (เช่น `https://my-client.example.com`) หากไม่ได้ตั้งจะไม่ส่งเฮดเดอร์ CORS ใช้แทนแฟล็ก `--cors-origins` ของ CLI ได้ |
| `WINDOWS_MCP_TOOLS` | _(เปิดทั้งหมด)_ | รายการเครื่องมือที่จะเปิดใช้ คั่นด้วยจุลภาค (เช่น `Screenshot,Click,Snapshot`) ใช้แทนแฟล็ก `--tools` ของ CLI ได้ |
| `WINDOWS_MCP_EXCLUDE_TOOLS` | _(ไม่มี)_ | รายการเครื่องมือที่จะปิด คั่นด้วยจุลภาค (เช่น `PowerShell,Registry`) ใช้แทนแฟล็ก `--exclude-tools` ของ CLI ได้ |
| `WINDOWS_MCP_SSL_CERTFILE` | _(ไม่มี)_ | พาธของไฟล์ใบรับรอง TLS (.pem) สำหรับ HTTPS ต้องระบุคู่กับ `WINDOWS_MCP_SSL_KEYFILE` |
| `WINDOWS_MCP_SSL_KEYFILE` | _(ไม่มี)_ | พาธของไฟล์คีย์ส่วนตัว TLS (.pem) สำหรับ HTTPS ต้องระบุคู่กับ `WINDOWS_MCP_SSL_CERTFILE` |
| `WINDOWS_MCP_OAUTH_CLIENT_ID` | _(ไม่มี)_ | client ID ของ OAuth สำหรับ transport แบบ HTTP ต้องระบุคู่กับ `WINDOWS_MCP_OAUTH_CLIENT_SECRET` |
| `WINDOWS_MCP_OAUTH_CLIENT_SECRET` | _(ไม่มี)_ | client secret ของ OAuth สำหรับ transport แบบ HTTP ต้องระบุคู่กับ `WINDOWS_MCP_OAUTH_CLIENT_ID` |
| `WINDOWS_MCP_OAUTH_PUBLIC_URL` | _(ไม่มี)_ | URL ฐานสาธารณะแบบ HTTPS สำหรับการค้นหาของ OAuth (ใช้ HTTP ได้เฉพาะบน loopback) ใช้แทนแฟล็ก `--oauth-public-url` ของ CLI ได้ |
| `WINDOWS_MCP_OAUTH_ALLOWED_REDIRECT_URIS` | _(ไม่มี)_ | รายการ redirect URI แบบ HTTPS ที่อนุญาตเพิ่มสำหรับ OAuth นอกเหนือจาก URI แบบ loopback คั่นด้วยจุลภาค และต้องตรงกันทุกตัวอักษร ค่าว่างจะล้าง callback ที่เพิ่มไว้ ใช้แทนแฟล็ก `--oauth-allowed-redirect-uris` ของ CLI ได้ |
| `WINDOWS_MCP_STATELESS_HTTP` | `false` | ตั้งเป็น `1`, `true`, `yes` หรือ `on` เพื่อรัน `streamable-http` โดยไม่เก็บสถานะการเชื่อมต่อ `Mcp-Session-Id` มีประโยชน์เมื่อต้องเชื่อมต่อใหม่หลังเริ่มเซิร์ฟเวอร์ใหม่ และเมื่อขยายระบบในแนวนอน |

### ข้อมูลการใช้งาน (Telemetry)

| ตัวแปร | ค่าเริ่มต้น | คำอธิบาย |
|---|---|---|
| `ANONYMIZED_TELEMETRY` | `true` | ตั้งเป็น `false` เพื่อปิดการเก็บข้อมูลการใช้งานแบบไม่ระบุตัวตน ไม่ว่าจะตั้งค่านี้อย่างไร จะไม่มีการเก็บข้อมูลส่วนบุคคล อาร์กิวเมนต์ของเครื่องมือ หรือผลลัพธ์ |
| `POSTHOG_API_KEY` | ค่าเริ่มต้นของโปรเจกต์ | กำหนด write key ของโปรเจกต์ PostHog ที่ใช้เก็บข้อมูลการใช้งานแบบไม่ระบุตัวตนแทนค่าเริ่มต้น ตั้งเป็นสตริงว่างเพื่อไม่ให้เริ่มไคลเอนต์ PostHog |
| `POSTHOG_HOST` | `https://us.i.posthog.com` | กำหนดโฮสต์ PostHog ที่ใช้เก็บข้อมูลการใช้งานแบบไม่ระบุตัวตนแทนค่าเริ่มต้น เช่น เมื่อใช้ PostHog ที่ติดตั้งเอง |

### การดีบัก

| ตัวแปร | ค่าเริ่มต้น | คำอธิบาย |
|---|---|---|
| `WINDOWS_MCP_DEBUG` | `false` | ตั้งเป็น `1`, `true`, `yes` หรือ `on` เพื่อเปิดโหมดดีบัก ซึ่งตั้งระดับ log เป็น DEBUG ให้แสดงรายละเอียดมากขึ้น ใช้แฟล็ก `--debug` ของ CLI ได้เช่นกัน |

### ภาษา

| ตัวแปร | ค่าเริ่มต้น | คำอธิบาย |
|---|---|---|
| `WINDOWS_MCP_LANGUAGE` | `en` | ภาษาของคำอธิบายเครื่องมือ คำแนะนำของเซิร์ฟเวอร์ และข้อความบนหน้าจอ: `en` ใช้ภาษาอังกฤษ, `auto` ใช้ตามภาษาที่ใช้แสดงผลของ Windows หรือระบุแท็ก เช่น `zh-CN` ส่วนที่ไม่มีคำแปลจะใช้ภาษาอังกฤษ ค่านี้มีผลเหนือ `[server] language` ใน `config.toml` ส่วน `--language` มีผลเหนือค่านี้ และค่าว่างถือว่าไม่ได้ตั้งไว้ ต้องเริ่มเซิร์ฟเวอร์ใหม่จึงจะมีผล |

### WatchDog

| ตัวแปร | ค่าเริ่มต้น | คำอธิบาย |
|---|---|---|
| `WINDOWS_MCP_WATCHDOG` | `false` | ตั้งเป็น `on`, `1`, `true`, `yes` หรือ `enabled` (ไม่สนใจตัวพิมพ์เล็กใหญ่) เพื่อรัน watchdog ที่เฝ้าดูโฟกัสของ UIA ปิดไว้เป็นค่าเริ่มต้น เพราะผลที่เหลืออยู่มีเพียงการบันทึกการเปลี่ยนโฟกัสลง log สำหรับดีบัก แต่ต้องใช้เธรดเบื้องหลังหนึ่งเธรด เมื่อเปิดใช้ จะเรียก `IUIAutomation.GetFocusedElement()` ทุก 0.25 วินาทีบนเธรด STA ของตัวเอง และแจ้ง Tree service เฉพาะเมื่อ RuntimeId ขององค์ประกอบที่โฟกัสอยู่เปลี่ยนไป เมื่อเกิด COMError ติดต่อกัน 5 ครั้ง จะสร้างไคลเอนต์ UIA ใหม่โดยเพิ่มระยะรอแบบทวีคูณ (exponential backoff) ส่วน `PumpEvents` ทำงานเฉพาะระหว่างที่มีการลงทะเบียนตัวจัดการเหตุการณ์ของโครงสร้างหรือ property ซึ่งเส้นทางเฝ้าดูโฟกัสที่ใช้จริงไม่ได้ลงทะเบียนไว้ ไม่ว่าจะเปิด watchdog ไว้หรือไม่ ก็มีการสร้าง accessibility tree ตามต้องการทุกครั้งที่เรียกเครื่องมือ พฤติกรรมของเครื่องมือจึงไม่ได้รับผลกระทบ |

**ตัวอย่าง `claude_desktop_config.json`:**

ในเครื่อง (ไม่มีการตั้งค่าความปลอดภัย):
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

ระยะไกล (มีการยืนยันตัวตน + รายการ IP ที่อนุญาต + TLS):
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

## 🔨เครื่องมือ MCP

ไคลเอนต์ MCP ใช้เครื่องมือต่อไปนี้เพื่อโต้ตอบกับ Windows ได้:

- `Click`: คลิกบนหน้าจอที่พิกัดที่กำหนด
- `Type`: พิมพ์ข้อความลงในองค์ประกอบ (เลือกล้างข้อความเดิมก่อนได้)
- `Scroll`: เลื่อนในแนวตั้งหรือแนวนอนในหน้าต่างหรือบริเวณที่ระบุ
- `Move`: ย้ายตัวชี้เมาส์หรือลาก (ตั้ง drag=True) ไปยังพิกัด หากต้องการให้การลากได้ผลแน่นอนทุกครั้ง ให้ตั้ง `from_loc=[x, y]` คู่กับ `drag=True` เพื่อกดที่จุดเริ่มที่ระบุและปล่อยที่ `loc` ในการเรียกเครื่องมือครั้งเดียว ส่วน `duration` ซึ่งไม่บังคับ จะเพิ่มการเคลื่อนที่ระหว่างทางแบบมีขอบเขตจำกัด การลากใช้ไม่ได้กับพื้นที่ของเชลล์ที่เป็น XAML เช่น ไทล์ในเมนู Start และปุ่มที่ปักหมุดบนแถบงาน เพราะส่วนเหล่านี้ไม่รับอินพุตเมาส์ที่จำลองขึ้น การลากจึงไม่เกิดผลใด ๆ โดยไม่มีการแจ้ง ทั้งที่การเรียกยังรายงานว่าสำเร็จ ให้ใช้คำสั่งในเมนูบริบทแทน (`Move to front`, `Move left`, `Move right` บนไทล์ในเมนู Start)
- `Shortcut`: กดปุ่มลัดบนคีย์บอร์ด (`Ctrl+c`, `Alt+Tab` เป็นต้น)
- `Wait`: หยุดรอตามจำนวนวินาทีที่ไม่ติดลบ ใช้เศษของวินาทีได้
- `WaitFor`: รอจนกว่าข้อความ หน้าต่างที่ใช้งานอยู่ องค์ประกอบ หรือองค์ประกอบที่โฟกัสจะปรากฏ โดยตรวจสถานะของ UI ซ้ำ ๆ ภายในการเรียกเครื่องมือครั้งเดียว ใช้ `window_name` เพื่อจำกัดเงื่อนไขข้อความและองค์ประกอบไว้ที่หน้าต่างนั้น ซึ่งรวมถึงหน้าต่างเบื้องหลังที่ปกติจะไม่ถูกไล่อ่าน tree ส่วน `timeout` จะหยุดการอ่าน UI ที่ตอบสนองช้าด้วย โดยหยุดได้เร็วที่สุดหลังอ่านไปแล้ว 2 วินาที และข้อผิดพลาดจะบอกว่าอ่านได้เพียงบางส่วน
- `ControlStatus`: อ่านว่าใครควบคุมเดสก์ท็อปอยู่ และต้องรอให้ผู้ใช้หยุดใช้งานอีกนานเท่าใด ใช้ `release=true` เพื่อสิ้นสุดการควบคุมของ AI เครื่องมือนี้ยังใช้ได้แม้การเรียกเครื่องมือใหม่จะถูกบล็อกเพราะผู้ใช้ดึงการควบคุมกลับ การควบคุมของ AI ไม่จำกัดเวลา เมื่อการเรียกที่ต้องผ่านด่านได้เดสก์ท็อปไปแล้ว เดสก์ท็อปจะอยู่กับ AI ต่อเนื่องระหว่างการเรียกแต่ละครั้ง จนกว่าเอเจนต์จะปล่อย ผู้ใช้จะดึงการควบคุมกลับ หรือเซิร์ฟเวอร์จะหยุดทำงาน ส่วน `idle_timeout_seconds` เป็นการตั้งค่าคนละเรื่อง คือหลังผู้ใช้ดึงเดสก์ท็อปกลับแล้ว AI จะควบคุมได้อีกก็ต่อเมื่อผู้ใช้ไม่ได้ใช้งานนานครบเวลานั้น และ `wait_seconds` คือเวลาที่เหลือ การตั้งค่าการควบคุมจะอ่านตอนเซิร์ฟเวอร์เริ่มทำงานและเปลี่ยนระหว่างทำงานไม่ได้ ให้ตั้งตามที่อธิบายใน [การควบคุมเดสก์ท็อป](#desktop-control) แล้วเริ่มเซิร์ฟเวอร์ใหม่ ระหว่างที่ AI ควบคุม จะมีขอบหน้าจอที่มองเห็นได้และแสงเรืองรอบเคอร์เซอร์พร้อมป้าย `AI` บอกว่าใครควบคุมอยู่ และการคลิกแต่ละครั้งของ AI จะแสดงวงแหวนที่ขยายออกชั่วครู่ตรงจุดที่คลิก การขยับเมาส์จริงมากพอหรือกด `Ctrl+Alt+Shift+Backspace` จะคืนการควบคุมให้ผู้ใช้ จนกว่าจะไม่มีการใช้งานครบ `idle_timeout_seconds` (ค่าเริ่มต้นคือ 10) ระหว่างจับภาพหน้าจอ ตัวบ่งชี้จะถูกซ่อนชั่วคราวและอินพุตจริงจะไม่ถูกบล็อก อินพุตจริงใด ๆ ในช่วงนี้จะดึงการควบคุมจาก AI ทันที แต่ `ControlStatus` อาจยังรายงานเป็น `ai` อยู่ชั่วครู่จนกว่าจะประมวลผลเหตุการณ์นั้นเสร็จ อินพุตเดสก์ท็อปที่ทำเป็นขั้น ๆ จะหยุดที่จุดตรวจถัดไป แต่คำสั่งภายนอกที่กำลังทำงานอยู่แล้ว (เช่น `PowerShell` หรือการเปิดแอปด้วย `App`) อาจทำงานต่อหลังผู้ใช้ดึงการควบคุมกลับ ด่านควบคุมนี้ไม่ยกเลิกโปรเซสและไม่ย้อนผลข้างเคียงที่เกิดขึ้นแล้ว เมื่อตรวจพบว่า hook ขัดข้อง ปุ่มคีย์บอร์ดและปุ่มเมาส์ที่จำลองการกดไว้จะถูกปล่อยแบบอะซิงโครนัส อินพุตจริงจึงอาจซ้อนกับปุ่มที่ AI ยังกดค้างอยู่ชั่วครู่ นอกจากนี้ Windows อาจถอด low-level hook ออกโดยไม่แจ้งโปรเซสนี้ การติดตั้ง hook ใหม่เป็นระยะช่วยลดช่วงเวลาที่ตรวจไม่พบนี้ แต่ไม่ได้ขจัดให้หมดไป การดึงการควบคุมกลับของผู้ใช้จึงเป็นกลไกแบบ best-effort ไม่ใช่ขอบเขตความปลอดภัยหรือการรับประกันว่าจะควบคุมได้แต่ผู้เดียว
  ไคลเอนต์ MCP 2026-07-28 แบบไม่มีเซสชันจะไม่ได้รับ log สถานะการควบคุมที่เซิร์ฟเวอร์ส่งออกมาเอง จึงควรเรียก `ControlStatus` เมื่อต้องการรู้ว่าใครควบคุมอยู่ในขณะนั้น
- `DisplayInventory`: อ่านการจัดวางจอ พื้นที่ทำงาน DPI ที่มีผลจริง และข้อมูลอัตราส่วนการแสดงผล
- `Screenshot`: จับภาพเดสก์ท็อปอย่างรวดเร็วโดยเน้นภาพเป็นหลัก พร้อมตำแหน่งเคอร์เซอร์ หน้าต่างที่ใช้งานอยู่และหน้าต่างที่เปิดอยู่ และรูปภาพ โดยข้ามการดึง UI tree เพื่อความเร็ว จึงควรเรียกเป็นอันดับแรกเมื่อต้องการดูภาพเป็นหลัก รองรับ `display=[0]` หรือ `display=[0,1]` ซึ่งใช้ลำดับของจอที่ใช้งานอยู่ใน Windows โดยเริ่มนับจากศูนย์ และ `region=[left, top, right, bottom]` (พิกัดพิกเซลบนเดสก์ท็อปเสมือน) เพื่อจับเฉพาะสี่เหลี่ยมนั้นแทนทั้งหน้าจอ ซึ่งใช้โทเค็นน้อยกว่าเมื่อรู้อยู่แล้วว่าบริเวณใดสำคัญ หากระบุทั้งสองอย่าง `region` มีผลเหนือ `display` และบริเวณที่ไม่ถูกต้องหรืออยู่นอกขอบเขตจะทำให้เกิดข้อผิดพลาด หลังจับภาพจะมีกรอบเรืองแสงสีส้มแดงปรากฏชั่วครู่ภายในบริเวณที่จับภาพเพื่อยืนยันให้เห็น (ตั้ง `WINDOWS_MCP_DISABLE_FLASH=1` เพื่อปิด)
- `Snapshot`: เก็บสถานะเดสก์ท็อปแบบเต็ม สำหรับงานที่ต้องใช้ id ขององค์ประกอบที่โต้ตอบได้ บริเวณที่เลื่อนได้ หรือการดึงข้อมูลเบราว์เซอร์ด้วย `use_dom=True` รองรับ `use_vision=True` เพื่อแนบภาพหน้าจอ, `display=[0]` หรือ `display=[0,1]` ซึ่งใช้ลำดับของจอที่ใช้งานอยู่ใน Windows โดยเริ่มนับจากศูนย์ และ `region=[left, top, right, bottom]` (พิกัดพิกเซลบนเดสก์ท็อปเสมือน) เพื่อตรวจดูเฉพาะสี่เหลี่ยมนั้นแทนทั้งหน้าจอ หากระบุทั้งสองอย่าง `region` มีผลเหนือ `display` และบริเวณที่ไม่ถูกต้องหรืออยู่นอกขอบเขตจะทำให้เกิดข้อผิดพลาด นอกจากนี้ ยังตั้ง `max_tree_elements` เพื่อเปลี่ยนจำนวนองค์ประกอบสูงสุดของการเก็บข้อมูลครั้งนั้นได้ (ค่าเริ่มต้นคือ 500 จาก `WINDOWS_MCP_MAX_TREE_ELEMENTS`)
- `App`: เปิดแอปพลิเคชันด้วยชื่อในเมนู Start หรือระบุพาธของไฟล์โปรแกรมโดยตรง พร้อม argv ที่แยกเป็นรายการและ cwd (ไม่บังคับ) รวมถึงปรับขนาด ย้าย และสลับหน้าต่าง
- `PowerShell`: เรียกใช้คำสั่ง PowerShell
- `FileSystem`: อ่าน เขียน คัดลอก ย้าย ลบ แสดงรายการ ค้นหา และดูข้อมูลของไฟล์และไดเรกทอรี
- `Scrape`: ดึงข้อมูลจากหน้าเว็บทั้งหน้า
- `MultiSelect`: เลือกหลายรายการ (ไฟล์ โฟลเดอร์ ช่องทำเครื่องหมาย) โดยเลือกได้ว่าจะกดปุ่ม Ctrl ด้วยหรือไม่ เมื่อระบุ label จะแปลงจาก label เป็นพิกัดพร้อมกันทั้งชุด
- `MultiEdit`: ป้อนข้อความลงในช่องกรอกหลายช่องตามพิกัดที่ระบุ เมื่อระบุ label จะแปลงจาก label เป็นพิกัดพร้อมกันทั้งชุด
- `Clipboard`: อ่านหรือกำหนดเนื้อหาในคลิปบอร์ดของ Windows
- `Process`: แสดงรายการโปรเซสที่ทำงานอยู่ หรือสั่งปิดด้วย PID หรือชื่อ
- `Notification`: ส่งการแจ้งเตือนแบบ toast ของ Windows ด้วย `title` และ `message` และระบุ `app_id` (AppUserModelID ของ Windows) เพิ่มได้ เพื่อให้แสดงว่ามาจากแอปอื่น ดูรายละเอียดด้านล่าง
- `Registry`: อ่าน เขียน ลบ หรือแสดงรายการค่าและคีย์ใน Windows Registry

### การแจ้งเตือนแบบ toast

`Notification` ต้องการเพียง `title` และ `message`:

```json
{
  "name": "Notification",
  "arguments": {
    "title": "Windows-MCP",
    "message": "Task complete"
  }
}
```

Windows จะแสดง toast จากโปรแกรมเดสก์ท็อปเฉพาะเมื่อส่งในชื่อ AppUserModelID ที่ลงทะเบียนไว้ เช่น AppID ของแอปในเมนู Start หากไม่ระบุ `app_id` (หรือเป็นค่าว่าง) toast จะส่งในชื่อ Windows PowerShell ซึ่งมีทางลัดในเมนู Start มาพร้อมกับ Windows 10 และ 11: `{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe` โปรแกรมที่ส่ง toast ก็คือ Windows PowerShell เช่นกัน และเซิร์ฟเวอร์ไม่ได้ลงทะเบียนอะไรเพิ่ม หากปิดการแจ้งเตือนจาก Windows PowerShell ไว้ในการตั้งค่าของ Windows ให้ส่ง `app_id` อื่น

หากต้องการให้ toast แสดงว่ามาจากแอปอื่น ให้ส่ง AppUserModelID ของแอปนั้นใน `app_id` ส่วน ID บนเครื่องปลายทางหาได้โดยรันคำสั่งนี้ใน PowerShell (หรือผ่านเครื่องมือ `PowerShell`):

```powershell
Get-StartApps | Select-Object Name, AppID
```

ให้ใช้ค่า `AppID` ไม่ใช่ชื่อที่แสดงของแอป ตัวอย่างเช่น หากในรายการมี `Microsoft.Windows.Explorer` การเรียกเครื่องมือ MCP จะเป็นดังนี้:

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


## 🤝 ติดตามและพูดคุยกับเรา
ติดตามข่าวสารและเข้าร่วมชุมชนของเรา:

- 📢 ติดตามเราบน [X](https://x.com/CursorTouch) เพื่อรับข่าวสารและอัปเดตล่าสุด

- 💬 เข้าร่วม [ชุมชน Discord](https://discord.com/invite/Aue9Yj2VzS) ของเรา

## ประวัติการกดดาว

[![Star History Chart](https://star-history.dera.page/svg?repos=CursorTouch/Windows-MCP&type=Date)](https://star-history.dera.page/#CursorTouch/Windows-MCP&Date)

## 🛠️ ผู้ดูแลโปรเจกต์

- [@Jeomon](https://github.com/Jeomon) — ผู้สร้าง
- [@tanishqbaweja](https://github.com/tanishqbaweja) — ผู้ดูแล
- [@CJstate](https://github.com/CJstate) — ผู้ดูแล
- [@thirawat27](https://github.com/thirawat27) — ผู้ดูแล

## 👥 ผู้ร่วมพัฒนา

ขอบคุณผู้ร่วมพัฒนา Windows-MCP ที่ยอดเยี่ยมทุกคน! 🎉

<a href="https://github.com/CursorTouch/Windows-MCP/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=CursorTouch/Windows-MCP" />
</a>

เราขอบคุณทุกการมีส่วนร่วม ไม่ว่าจะเป็นโค้ด เอกสาร การรายงานบั๊ก หรือการเสนอฟีเจอร์ หากอยากมีส่วนร่วม อ่าน [แนวทางการมีส่วนร่วม](CONTRIBUTING.md) ของเราได้เลย!

## 🔒 ความปลอดภัย

**สำคัญ**: Windows-MCP ทำงานโดยเข้าถึงระบบได้เต็มที่ และสามารถทำสิ่งที่ย้อนกลับไม่ได้ โปรดอ่านแนวทางด้านความปลอดภัยฉบับเต็มของเราก่อนนำไปใช้งาน

ข้อมูลความปลอดภัยโดยละเอียด ซึ่งรวมถึง:
- การประเมินความเสี่ยงของเครื่องมือแต่ละตัว
- คำแนะนำในการนำไปใช้งาน
- ขั้นตอนการรายงานช่องโหว่
- แนวทางการปฏิบัติตามข้อกำหนดและการตรวจสอบ

อ่านได้ใน [นโยบายความปลอดภัย](SECURITY.md) ของเรา

## 📊 การเก็บข้อมูลการใช้งาน (Telemetry)

Windows-MCP เก็บข้อมูลการใช้งานเพื่อช่วยปรับปรุงเซิร์ฟเวอร์ MCP โดยไม่ติดตามข้อมูลส่วนบุคคล อาร์กิวเมนต์ของเครื่องมือ หรือผลลัพธ์ใด ๆ

หากต้องการปิดการเก็บข้อมูลการใช้งาน ให้ตั้ง `ANONYMIZED_TELEMETRY` เป็น `false` ในการตั้งค่าไคลเอนต์ MCP:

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

ดูรายการตัวเลือกทั้งหมดที่ตั้งค่าได้ในหัวข้อ [ตัวแปรสภาพแวดล้อม](#-environment-variables)

ดูรายละเอียดว่าเก็บข้อมูลใดบ้างและจัดการข้อมูลอย่างไรได้ในหัวข้อ [ข้อมูลการใช้งานและความเป็นส่วนตัวของข้อมูล](SECURITY.md#telemetry-and-data-privacy) ในนโยบายความปลอดภัยของเรา

## 📝 ข้อจำกัด

- ยังเลือกข้อความเฉพาะบางส่วนในย่อหน้าไม่ได้ เพราะ MCP นี้อาศัย a11y tree (⌛ กำลังพัฒนา)
- `Type-Tool` มีไว้สำหรับพิมพ์ข้อความ ไม่ใช่เขียนโปรแกรมใน IDE เพราะจะพิมพ์โปรแกรมทั้งหมดลงในไฟล์รวดเดียว (⌛ กำลังพัฒนา)
- ใช้เซิร์ฟเวอร์ MCP นี้เล่นวิดีโอเกมไม่ได้ 🎮

## 🪪 สัญญาอนุญาต

โปรเจกต์นี้เผยแพร่ภายใต้สัญญาอนุญาต MIT ดูรายละเอียดในไฟล์ [LICENSE](LICENSE.md)

## 🙏 กิตติกรรมประกาศ

ขอขอบคุณผู้ดูแลและผู้ร่วมพัฒนาไลบรารีต่าง ๆ ที่โปรเจกต์นี้ใช้ สำหรับผลงานอันยอดเยี่ยมและจิตวิญญาณแห่งโอเพนซอร์ส

## 🤝การมีส่วนร่วม

ยินดีรับการมีส่วนร่วมจากทุกคน! ดูวิธีตั้งค่าและแนวทางการพัฒนาได้ใน [CONTRIBUTING](CONTRIBUTING.md)

สร้างด้วย ❤️ โดย [CursorTouch](https://github.com/CursorTouch)

## การอ้างอิง

```bibtex
@software{
  author       = {Jeomon George},
  title        = {Windows-MCP: Lightweight open-source project for integrating LLM agents with Windows},
  year         = {2024},
  publisher    = {GitHub},
  url={https://github.com/CursorTouch/Windows-MCP}
}
```
