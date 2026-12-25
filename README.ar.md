<div align="center">
  <h1>🪟 Windows-MCP</h1>

  <p>
    <a href="README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.ja.md">日本語</a> | <a href="README.ko.md">한국어</a> | <a href="README.es.md">Español</a> | <a href="README.pt-BR.md">Português (Brasil)</a> | <a href="README.de.md">Deutsch</a> | <a href="README.fr.md">Français</a> | <a href="README.ru.md">Русский</a> | العربية | <a href="README.th.md">ไทย</a>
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

> هذه ترجمة لملف [README.md](README.md). عند وجود أي اختلاف، فإن ملف README الإنجليزي هو النسخة المحدَّثة.

مشروع **Windows-MCP** مفتوح المصدر وخفيف الوزن، ويتيح التكامل السلس بين وكلاء الذكاء الاصطناعي ونظام التشغيل Windows. يعمل كخادم MCP لسد الفجوة بين نماذج اللغات الكبيرة ونظام التشغيل Windows، مما يسمح للوكلاء بأداء مهام مثل **التنقل في الملفات، التحكم في التطبيقات، التفاعل مع واجهة المستخدم، اختبار الجودة،** والمزيد.

mcp-name: io.github.CursorTouch/Windows-MCP

## التحديثات
- وصل Windows-MCP إلى `2M+ Users` في [إضافات Claude Desktop](https://claude.ai/directory). 
- جرب [🪟Windows-Use](https://pypi.org/project/windows-use/)، وهو وكيل تم بناؤه باستخدام Windows-MCP.
- أصبح Windows-MCP متاحًا الآن على [PyPI](https://pypi.org/project/windows-mcp/) (وبالتالي يدعم `uvx windows-mcp`)
- تمت إضافة Windows-MCP إلى [سجل MCP](https://github.com/modelcontextprotocol/registry)

### أنظمة التشغيل المدعومة

- Windows 10
- Windows 11

تتطلب الحزمة الحالية Python 3.14+، والتي [تدعم Windows 10 والإصدارات الأحدث](https://docs.python.org/3.14/using/windows.html#supported-versions). الإصدارات الأقدم من Windows غير مدعومة من خلال التثبيت الحالي.

## 🎥 العروض التوضيحية

<https://github.com/user-attachments/assets/d0e7ed1d-6189-4de6-838a-5ef8e1cad54e>

<https://github.com/user-attachments/assets/d2b372dc-8d00-4d71-9677-4c64f5987485>

## ✨ الميزات الرئيسية

- **تكامل سلس مع Windows**  
  يتفاعل بشكل أصلي مع عناصر واجهة مستخدم Windows، ويفتح التطبيقات، ويتحكم في النوافذ، ويحاكي إدخال المستخدم، والمزيد.

- **استخدام أي نموذج لغوي كبير (الرؤية اختيارية)**
   على عكس العديد من أدوات الأتمتة، لا يعتمد Windows-MCP على أي تقنيات رؤية حاسوبية تقليدية أو على نماذج محددة خضعت للضبط الدقيق (fine-tuned)؛ بل يعمل مع أي نماذج لغوية كبيرة، مما يقلل من التعقيد ووقت الإعداد.

- **مجموعة أدوات غنية لأتمتة واجهة المستخدم**  
  تشمل أدوات لعمليات لوحة المفاتيح والماوس الأساسية والتقاط حالة النافذة/واجهة المستخدم.

- **خفيف الوزن ومفتوح المصدر**  
  تبعيات محدودة وإعداد سهل مع توفر الكود المصدري الكامل تحت ترخيص MIT.

- **قابل للتخصيص والتوسيع**  
  سهولة تكييف أو توسيع الأدوات لتناسب احتياجاتك الفريدة في الأتمتة أو التكامل مع الذكاء الاصطناعي.

- **التفاعل في الوقت الفعلي**  
  تتراوح فترة التأخير النموذجية بين الإجراءات (على سبيل المثال، من نقرة ماوس إلى التالية) من **0.2 إلى 0.5 ثانية**، وقد تختلف قليلاً بناءً على عدد التطبيقات النشطة وحمل النظام، وكذلك سرعة استنتاج النموذج اللغوي الكبير.

- **وضع DOM لأتمتة المتصفح**  
  وضع `use_dom=True` خاص لـ State-Tool يركز حصريًا على محتوى صفحة الويب، مع تصفية عناصر واجهة مستخدم المتصفح لأتمتة ويب أنظف وأكثر كفاءة. يدعم Chrome و Edge و Firefox (يستخدم Firefox بديل IAccessible2 لأنه لا يعرض `RootWebArea` عبر UIA).

## 🛠️التثبيت

**ملاحظة:** عند تثبيت خادم MCP هذا لأول مرة قد يستغرق دقيقة أو دقيقتين بسبب تثبيت التبعيات في `pyproject.toml`. في التشغيل الأول قد ينتهي وقت انتظار الخادم، تجاهل ذلك وأعد تشغيله.

### المتطلبات الأساسية

- Python 3.14+
- UV (مدير الحزم) من Astral، قم بتثبيته باستخدام `pip install uv` أو `curl -LsSf https://astral.sh/uv/install.sh | sh`
- أداة `App` تتعرّف على أسماء العرض المحلية لقائمة ابدأ بالإضافة إلى أسماء التطبيقات الداخلية؛ لا يلزم أن تكون لغة عرض Windows بالإنجليزية.

### التشغيل عند تسجيل الدخول

شغل الخادم مباشرة عند الحاجة:

```shell
uvx windows-mcp serve
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

ثبته كمهمة في الخلفية تبدأ الآن وفي كل تسجيل دخول:

```shell
windows-mcp install

# Or choose the HTTP transport and bind address explicitly
windows-mcp install --transport sse --host 127.0.0.1 --port 8000
```

هذا ينشئ مهمة مجدولة لكل مستخدم باسم `windows-mcp-server` ونص برمجي غلاف في
`~/.windows-mcp/start-server.cmd`. استخدم `windows-mcp uninstall` لإزالته. تُكتب السجلات
إلى `~/.windows-mcp/server.log` و `~/.windows-mcp/server.error.log`.

<details>
  <summary>التثبيت في Claude Desktop</summary>

  1. ثبّت [Claude Desktop](https://claude.ai/download).

```shell
npm install -g @anthropic-ai/mcpb
```

  2. قم بتكوين خادم MCP.

  **الخيار أ: التثبيت من PyPI (مُوصى به)**

  استخدم `uvx` لتشغيل أحدث إصدار مباشرة من PyPI.

  أضف هذا إلى ملفك `claude_desktop_config.json`:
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

  **الخيار ب: التثبيت من المصدر**

  1. استنسخ المستودع:
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. أضف هذا إلى ملفك `claude_desktop_config.json`:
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
  3. أعد تشغيل Claude Desktop بالكامل وتحقق من ظهور الخادم في قائمة أدوات MCP.

  **إصدار Claude Desktop من MSIX (متجر Microsoft)**

  يستخدم إصدار MSIX من Claude Desktop (نسخة متجر Microsoft) نسخة افتراضية معزولة من `%APPDATA%`. هذا يسبب مشكلتين رئيسيتين:
  1. ملف التكوين موجود في: `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json` (ليس `%APPDATA%\Claude\`).
  2. سيفشل التثبيت التلقائي من "دليل Claude" لأن متغير `${__dirname}` يشير إلى المسار غير الصحيح (غير المعزول).

  **لتكوين Windows-MCP على إصدار متجر Windows من Claude:**

  يجب عليك تحرير ملف التكوين يدويًا. لاحظ أن تطبيقات Electron في صندوق الرمل MSIX لا ترث متغير النظام `PATH`، لذا يجب عليك استخدام **المسار المطلق الكامل** إلى `uvx.exe` (أو `uv.exe`).

  **الخيار أ: استخدام الملف التنفيذي المثبت مسبقًا**

  1. في محطة طرفية، شغّل `uv tool install windows-mcp`.
  2. استخدم الملف التنفيذي المُنشأ في تكوينك:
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

  **الخيار ب: استخدام uvx**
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

  **الخيار ج: التثبيت من المصدر**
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

  استبدل `<user>` باسم مستخدم Windows الخاص بك. لإيجاد المسارات الصحيحة، شغّل `where uvx`، `where windows-mcp`، أو `where uv`. أغلق Claude Desktop تمامًا (صينية النظام → إنهاء) وأعد فتحه بعد حفظ التكوين.

  لمزيد من استكشاف أخطاء تكامل Claude Desktop وإصلاحها، راجع [توثيق MCP](https://modelcontextprotocol.io/quickstart/server#claude-for-desktop-integration-issues).
</details>

<details>
  <summary>التثبيت في Perplexity Desktop</summary>

  1. ثبّت [Perplexity Desktop](https://apps.microsoft.com/detail/xp8jnqfbqh6pvf).
  2. افتح Perplexity Desktop وانتقل إلى `Settings -> Connectors -> Add Connector -> Advanced`.
  3. أدخل الاسم كـ `Windows-MCP`، ثم الصق أحد التكوينات التالية.


  **الخيار أ: التثبيت من PyPI (مُوصى به)**

  ```json
  {
    "command": "uvx",
    "args": [
      "windows-mcp",
      "serve"
    ]
  }
  ```

  **الخيار ب: التثبيت من المصدر**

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

  4. انقر على `Save`، ثم أعد تشغيل Perplexity Desktop إذا لزم الأمر.

لمزيد من استكشاف أخطاء تكامل Perplexity Desktop وإصلاحها، راجع [دعم Perplexity MCP](https://www.perplexity.ai/help-center/en/articles/11502712-local-and-remote-mcps-for-perplexity). يتضمن التوثيق نصائح مفيدة للتحقق من السجلات وحل المشكلات الشائعة.
</details>

<details>
  <summary>التثبيت في Gemini CLI</summary>

  1. ثبّت Gemini CLI.

```shell
npm install -g @google/gemini-cli
```

  2. افتح `%USERPROFILE%/.gemini/settings.json`.
  3. أضف تكوين `windows-mcp` واحفظه.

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
*ملاحظة: للتشغيل من المصدر، استبدل الأمر بـ `uv` والمعاملات بـ `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

  4. أعد تشغيل Gemini CLI.
</details>

<details>
  <summary>التثبيت في Qwen Code</summary>
  1. ثبّت Qwen Code.

```shell
npm install -g @qwen-code/qwen-code@latest
```
  2. افتح `%USERPROFILE%/.qwen/settings.json`.
  3. أضف تكوين `windows-mcp` واحفظه.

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
*ملاحظة: للتشغيل من المصدر، استبدل الأمر بـ `uv` والمعاملات بـ `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

  4. أعد تشغيل Qwen Code.
</details>

<details>
  <summary>التثبيت في Codex (واجهة سطر الأوامر وتطبيق سطح المكتب)</summary>
  1. ثبّت واجهة سطر أوامر Codex، أو تخطَّ هذه الخطوة إذا كنت تستخدم تطبيق سطح مكتب Codex.

```shell
npm install -g @openai/codex
```
  2. افتح `%USERPROFILE%/.codex/config.toml`.
  3. أضف تكوين `windows-mcp` واحفظه.

```toml
[mcp_servers.windows-mcp]
command="uvx"
args=[
  "windows-mcp",
  "serve"
]
startup_timeout_sec=60
```
*ملاحظة: للتشغيل من المصدر، استبدل الأمر بـ `uv` والمعاملات بـ `["--directory", "<path>", "run", "windows-mcp", "serve"]`.*

*ملاحظة: واجهة سطر أوامر Codex وتطبيق سطح المكتب وملحق IDE تشترك في هذا التكوين، لذا فإن إعدادًا واحدًا يغطيها جميعًا. تنتظر Codex 10 ثوانٍ فقط لبدء تشغيل خادم افتراضيًا، وأول عملية تشغيل لـ `uvx` تقوم بتنزيل التبعيات، لذا احتفظ بـ `startup_timeout_sec`.*

  4. أعد تشغيل واجهة سطر أوامر Codex أو تطبيق سطح المكتب.
</details>

<details>
  <summary>التثبيت في Autohand Code</summary>

  أضف خادم stdio المنشور من محطة طرفية Windows:

  ```shell
  autohand mcp add windows-mcp uvx windows-mcp serve
  ```

  أضف `--scope project` بعد `add` للحفاظ على تكوين الخادم في المشروع الحالي. راجع [Autohand Code](https://github.com/autohandai/code-cli/) للحصول على تفاصيل التثبيت وواجهة سطر الأوامر الحالية.
</details>

<details>
  <summary>التثبيت في Claude Code</summary>

  1. ثبّت [Claude Code](https://code.claude.com/docs/en/setup):

```shell
npm install -g @anthropic-ai/claude-code
```

  2. قم بتكوين الخادم:

  **الخيار أ: التثبيت من PyPI (مُوصى به)**

  استخدم `uvx` لتشغيل أحدث إصدار مباشرة من PyPI.

  ```shell
  claude mcp add --transport stdio windows-mcp -- uvx windows-mcp serve
  ```

  **الخيار ب: التثبيت من المصدر**

  1. استنسخ المستودع:
  ```shell
  git clone https://github.com/CursorTouch/Windows-MCP.git
  cd Windows-MCP
  ```

  2. شغّل الأمر التالي في محطة الطرفية الخاصة بك:
  ```shell
  claude mcp add --transport stdio windows-mcp -- uv --directory "<path>" run windows-mcp serve
  ```

  *ملاحظة: لجعل الخادم متاحًا عبر جميع المشاريع، أضف `--scope user` إلى الأمر.*

  3. أعد تشغيل Claude Code في محطة الطرفية. استمتع 🥳

  **ملاحظة:** على Windows، إذا واجهت أخطاء "Connection closed"، استخدم المسار الكامل إلى `uvx.exe`:

  ```shell
  claude mcp add --transport stdio windows-mcp -- C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve
  ```

  للتحقق من تسجيل الخادم، شغّل `claude mcp list`. داخل Claude Code، استخدم `/mcp` للتحقق من حالة الخادم.

  **مهلة البدء.** تنتظر Claude Code 30 ثانية لبدء تشغيل خادم MCP (`MCP_TIMEOUT`). أول عملية تشغيل لـ `uvx` تقوم بتنزيل وتثبيت التبعيات، وعلى جهاز مزدحم أو يتم فحصه بواسطة برنامج مكافحة الفيروسات، حتى التشغيل الدافئ قد يستغرق 15-30 ثانية، لذا قد يظهر الخادم على أنه فشل في `/mcp`. إما أن تقوم بتثبيته مسبقًا باستخدام `uv tool install windows-mcp` وتسجيل `windows-mcp.exe serve`، أو ارفع المهلة قبل بدء تشغيل Claude Code:

  ```powershell
  $env:MCP_TIMEOUT = "120000"; claude
  ```

  **متغيرات البيئة.** مرر الإعدادات باستخدام `--env`، على سبيل المثال لإيقاف القياس عن بعد:

  ```shell
  claude mcp add --transport stdio --env ANONYMIZED_TELEMETRY=false windows-mcp -- uvx windows-mcp serve
  ```

  **النتائج الكبيرة.** تحذر Claude Code عندما تتجاوز نتيجة الأداة 10,000 رمز (token) وتقتطعها عند 25,000 (`MAX_MCP_OUTPUT_TOKENS`)؛ النص الذي يزيد عن 50,000 حرف يُحفظ في ملف بدلاً من ذلك، باستثناء `Snapshot`، الذي يسمح بما يصل إلى 100,000 حرف مضمن. فضّل `Screenshot` على `Snapshot` عندما تحتاج فقط لرؤية الشاشة، ومرر `region` أو `display` لالتقاط أقل، وخفض `WINDOWS_MCP_MAX_TREE_ELEMENTS` إذا كانت أشجار واجهة المستخدم كبيرة جدًا.

  **WSL (نظام Windows الفرعي لنظام Linux)**

  إذا كنت تشغل Claude Code من WSL، فيجب أن يظل خادم MCP يعمل على جانب Windows (يحتاج إلى واجهات برمجة تطبيقات Windows لأتمتة واجهة المستخدم). استخدم `powershell.exe` كأمر لربط WSL و Windows:

  1. ثبّت `uv` على **Windows** (من محطة طرفية PowerShell):
  ```powershell
  irm https://astral.sh/uv/install.ps1 | iex
  ```

  2. من محطة طرفية **WSL** الخاصة بك، سجل الخادم:
  ```shell
  claude mcp add windows-mcp --transport stdio -s user -- powershell.exe -Command "C:\Users\<user>\.local\bin\uvx.exe windows-mcp serve"
  ```

  استبدل `<user>` باسم مستخدم Windows الخاص بك. الخيار `-s user` يجعل الخادم متاحًا عبر جميع المشاريع.

  3. أعد تشغيل Claude Code وتحقق باستخدام `/mcp`.
</details>

---

## 🖥️ تشغيل Windows-MCP

يعمل Windows-MCP مباشرة على جهاز Windows الخاص بك ويعرض أدواته لعميل MCP المتصل.

```shell
# Runs with stdio transport (default)
uvx windows-mcp serve

# Or with SSE/Streamable HTTP for network access
uvx windows-mcp serve --transport sse --host localhost --port 8000
uvx windows-mcp serve --transport streamable-http --host localhost --port 8000
```

يمكن تعيين متغيرات بيئة اختيارية لتخصيص السلوك — انظر [متغيرات البيئة](#-environment-variables) أدناه.

### الأمان للوصول عن بعد

للوصول عبر الشبكة، قم بتمكين المصادقة وTLS:

```shell
windows-mcp serve --transport sse --host 0.0.0.0 \
  --auth-key "your_secret_token" \
  --ip-allowlist "203.0.113.0/24" \
  --ssl-certfile cert.pem --ssl-keyfile key.pem
```

انظر [🔐 الأمان والتحكم في الوصول](#-security--access-control) لجميع الخيارات.

### خيارات النقل

| النقل | الأمر | حالة الاستخدام |
|---|---|---|
| `stdio` (الافتراضي) | `serve --transport stdio` | اتصال مباشر من عملاء MCP مثل Claude Desktop، Cursor، إلخ. |
| `sse` | `serve --transport sse --host HOST --port PORT` | يمكن الوصول إليه عبر الشبكة باستخدام Server-Sent Events |
| `streamable-http` | `serve --transport streamable-http --host HOST --port PORT` | يمكن الوصول إليه عبر الشبكة باستخدام HTTP streaming (مستحسن للإنتاج) |

---

<a name="-security--access-control"></a>

## 🔐 الأمان والتحكم في الوصول

### المصادقة
```shell
windows-mcp serve --transport sse --host 0.0.0.0 --auth-key "your_token"
```
يتطلب رأس `Authorization: Bearer your_token` على جميع الطلبات.

### قائمة العناوين المسموح بها (IP Allowlist)
```shell
windows-mcp serve --auth-key "token" --ip-allowlist "203.0.113.0/24,198.51.100.5"
```
يقيد الاتصالات بنطاقات CIDR المحددة. يحظر عناوين IP الخاصة وعناوين الاسترجاع (loopback) افتراضيًا.

### أصول CORS

افتراضيًا، **لا يتم إصدار رؤوس CORS**. تمنع المتصفحات الطلبات عبر الأصول عبر سياسة المصدر الواحد (Same-Origin Policy) الخاصة بها، مما يعني أن المواقع الإلكترونية العشوائية لا يمكنها الوصول إلى مستوى التحكم (control plane) في MCP حتى إذا كان الخادم على `localhost`. يتم تطبيق التحقق من رأس المضيف (حماية إعادة ربط DNS) تلقائيًا أيضًا بناءً على عنوان الربط.

إذا كنت بحاجة إلى عميل MCP مستند إلى المتصفح للوصول إلى الخادم، فقم بالتفعيل باستخدام قائمة صريحة بالأصول المسموح بها:

```shell
windows-mcp serve --cors-origins "https://my-client.example.com,https://other.example.com"
```

تتلقى الأصول المدرجة فقط رؤوس `Access-Control-Allow-Origin`؛ يتم رفض جميع الطلبات عبر الأصول الأخرى بواسطة المتصفح. المتغير البيئي المكافئ هو `WINDOWS_MCP_CORS_ORIGINS`.

### اختيار الأدوات
جميع الأدوات مفعلة افتراضيًا. استخدم `--tools` للسماح بأدوات معينة فقط، أو `--exclude-tools` لحظر أدوات معينة.

```shell
windows-mcp serve --tools "Screenshot,Click,Snapshot"   # Enable only these tools
windows-mcp serve --exclude-tools "PowerShell,Registry" # Disable specific tools
```

أسماء الأدوات غير حساسة لحالة الأحرف. اسم لا يطابق أي أداة يوقف الخادم بخطأ يسرد أسماء الأدوات.

### TLS/HTTPS
```shell
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes

windows-mcp serve --ssl-certfile cert.pem --ssl-keyfile key.pem
```

### OAuth 2.0 + PKCE

لعملاء MCP الذين يستخدمون OAuth (مثل Claude Desktop) بدلاً من مفتاح API ثابت:

```shell
windows-mcp serve --transport streamable-http --host 0.0.0.0 \
  --ssl-certfile ~/.windows-mcp/cert.pem \
  --ssl-keyfile  ~/.windows-mcp/key.pem \
  --oauth-client-id my-client \
  --oauth-client-secret my-secret
```

**تكوين Claude Desktop:**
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

يكشف خادم OAuth عن:
- `GET /.well-known/oauth-authorization-server` — بيانات تعريف الخادم (RFC 8414)
- `GET /oauth/authorize` — رمز التفويض + PKCE (`S256` مطلوب)
- `POST /oauth/token` — تبادل الرمز (مطلوب سر العميل)
- `POST /oauth/register` — معطل؛ يجب توفير العملاء مسبقًا

تسجيل العملاء الديناميكي معطل. يجب أن تكون عناوين URI لإعادة التوجيه من نوع loopback `http(s)` فقط.
يمكن أن يتواجد مفتاح المصادقة وOAuth معًا — كلاهما مقبول كرموز Bearer صالحة.

### ملف التكوين (`~/.windows-mcp/config.toml`)

بدلاً من تمرير الخيارات في كل مرة، قم بتخزين تكوينك في `~/.windows-mcp/config.toml`. خيارات سطر الأوامر تتجاوز دائمًا قيم ملف التكوين.

**ترتيب البحث:**
1. `--config /path/to/config.toml`
2. `~/.windows-mcp/config.toml`

**stdio** — محلي فقط، لا حاجة للأمان:
```toml
[server]
transport = "stdio"
```

**SSE** — وصول شبكي مع المصادقة وقيود IP:
```toml
[server]
transport = "sse"
host      = "0.0.0.0"
port      = 8000
auth_key  = "your-secret-key"

[security]
ip_allowlist = ["192.168.1.0/24"]
```

**HTTP قابل للبث** — مع المصادقة، TLS، واستثناءات الأدوات:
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

ضع ملفات الشهادة والمفتاح في نفس الدليل:

```
~/.windows-mcp/
├── config.toml
├── cert.pem
└── key.pem
```

أنشئ شهادة موقعة ذاتيًا مباشرة في ذلك الدليل:

```shell
mkdir -p ~/.windows-mcp
openssl req -x509 -newkey rsa:4096 \
  -keyout ~/.windows-mcp/key.pem \
  -out ~/.windows-mcp/cert.pem \
  -days 365 -nodes
```

### لغة وصف الأدوات

تعليمات الخادم، ووصف الأدوات، والرسالتان على الشاشة (إشعار "الذكاء الاصطناعي يتحكم في هذا الكمبيوتر" ومربع حوار الاستحواذ) باللغة الإنجليزية افتراضيًا.
قم بتعيين `language` إلى `auto` لاتباع لغة عرض Windows عندما تتوفر ترجمة لها مع Windows-MCP، أو إلى رمز لغة مثل `zh-CN`؛ أي شيء غير مترجم يبقى باللغة الإنجليزية. عناوين النوافذ والأزرار ونصوص الشاشة الأخرى تأتي دائمًا من Windows بلغته الخاصة.

```toml
[server]
language = "auto"   # default is "en"; "auto" follows the Windows display language, or use a tag such as "zh-CN"
```

متوفر أيضًا كمتغير بيئي `WINDOWS_MCP_LANGUAGE`، والخيار `--language`، وإعداد "Tool Description Language" (لغة وصف الأدوات) في إضافة Claude Desktop. الخيار يتقدّم على المتغير، والمتغير على `config.toml`؛ المتغير الفارغ يُعتبر غير مضبوط. الإنجليزية تبقى الافتراضية حتى تتم مراجعة الترجمات من قبل الناطقين الأصليين (فقط الصينية تمت مراجعتها حتى الآن).

توجد الترجمات في `src/windows_mcp/language/`، ملف JSON واحد لكل لغة يُسمى بجزء اللغة من رمز اللغة (`en.json`، `zh.json`). يسرد كل ملف `variants`؛ كل variant يسمي رموز لغات Windows التي يخدمها ويحمل `instructions`، `tools` (وصف الأداة `description`، و`params` لوصف المعلمات) واختياريًا الرسائل على الشاشة (إشعار الاستحواذ ومربع الحوار؛ أي شيء يتركه يبقى باللغة الإنجليزية).
`"*"` يخدم كل رمز من اللغة التي لا يسردها أي variant، لذلك `en.json` يغطي en-US، en-GB والباقي:

```json
{
  "language": "zh",
  "variants": [
    {"tags": ["zh-CN", "zh-SG"], "instructions": "…", "tools": {"Click": {"description": "…"}}},
    {"tags": ["zh-TW", "zh-HK", "zh-MO"], "instructions": "…", "tools": {"Click": {"description": "…"}}}
  ]
}
```

قد يترجم الـ variant جزءًا فقط من النص: الباقي يأتي من variant `"*"` في الملف نفسه، ثم من `en.json`. ملف بدون `"*"` (الصينية، التي تمثل نسخها variants أنظمة كتابة مختلفة) يرسل الرموز التي لا يسردها مباشرة إلى الإنجليزية. `en.json` هي الإنجليزية التي يسجلها الكود، ويفشل اختبار إذا اختلفا، لذا قم بتحديثه مع أي تغيير على وصف أداة أو تعليمات الخادم. الترجمات لا يتم التحقق منها مقابل التغييرات الإنجليزية اللاحقة، لذا قم بتحديثها في نفس التغيير، أو اذكر في طلب السحب أي منها لا يزال يصف النص القديم.

تتوفر الترجمات للصينية (مبسطة: zh-CN، zh-SG؛ تقليدية: zh-TW، zh-HK، zh-MO)، اليابانية، الكورية، الإسبانية، البرتغالية (البرازيلية، تُستخدم أيضًا لـ pt-PT)، الألمانية، الفرنسية والروسية. تم صياغتها دون مراجعة من الناطقين الأصليين، لذا نرحب بالتصحيحات، خاصة أسماء Windows على الشاشة مثل أمر قائمة ابدأ "Move to front"، الذي لم تتمكن أي ترجمة من تأكيده.

<a name="desktop-control"></a>

### التحكم في سطح المكتب

التحكم في سطح المكتب مفعل افتراضيًا بسياسة **relaxed** (المتساهلة): إجراءات سطح المكتب المباشرة تمر عبر البوابة، بينما يمكن للأدوات الخلفية العمل أثناء استخدام الكمبيوتر.
قم بتكوينه في `~/.windows-mcp/config.toml` (أو قم بتعطيله بالكامل باستخدام `enabled = false`):

```toml
[control]
enabled = true
policy = "relaxed"
idle_timeout_seconds = 10.0
consent_countdown_seconds = 10
```

أو قم بتجاوزه لتشغيل خادم MCP واحد:

```shell
windows-mcp serve --no-control
windows-mcp serve --control --control-idle-timeout 3
windows-mcp serve --control-policy strict
```

في وسائط تشغيل عميل MCP الخاص بك، ضع هذه الخيارات بعد `serve`.
الأولوية هي سطر الأوامر > المتغير البيئي > TOML > الافتراضي. `--control` يمكن أن يتجاوز صراحة `enabled = false`. تقبل المهلة عددًا موجبًا منتهيًا من الثواني (بما في ذلك الكسور)؛ الصفر لا يعطل التحكم. الافتراضي يظل 10 ثوانٍ.

أعد تشغيل عملية خادم Windows-MCP بعد تغيير هذه الإعدادات. لا يوجد إعادة تحميل فوري أو أداة تكوين للذكاء الاصطناعي. `ControlStatus` يبلغ عن القيم الفعلية لـ `enabled` و`policy` و`idle_timeout_seconds`، مع الحالة `disabled` عندما يكون التحكم معطلاً.

تعطيل التحكم يغلق بوابة الملكية، وحماية الإدخال المادي، ومراقبة الاستحواذ، ومؤشر التحكم. تظل الأدوات متاحة ومتسلسلة، مع الاحتفاظ بتنظيف المفتاح/الزر المحقون. يمكن لإجراءات سطح المكتب للذكاء الاصطناعي بعد ذلك أن تتداخل مع إدخالك الخاص؛ يمكن لنصوص PowerShell أيضًا تشغيل واجهة المستخدم. إعداد وميض لقطة الشاشة المنفصل لا يتغير. عندما يكون التحكم مفعلاً، يُعاد ضبط مؤقت الخمول مع كل إدخال مادي، لذا فإن تقصيره لا يسمح باستدعاءات مقيدة أثناء استمرارك في استخدام الكمبيوتر.

قبل أن يبدأ الذكاء الاصطناعي فترة تحكم جديدة، تتحول حواف الشاشة إلى اللون الكهرماني ويعد مربع حوار تنازليًا من `consent_countdown_seconds`. الزر **Allow now** (السماح الآن) يبدأ التحكم على الفور، والإدخال في الثانية الأولى بعد ذلك (يدك تترك الماوس) لا يستعيد سطح المكتب؛ مفتاح الاختصار للاستحواذ لا يزال يفعل ذلك. الزر **Deny** (رفض)، أو إغلاق مربع الحوار، يرفض الاستدعاء مع `CONTROL_DENIED`، وانتهاء العد التنازلي دون رد يبدأ التحكم، لذا تستمر العمليات غير المراقبة في العمل. إذا استخدمت الماوس أو لوحة المفاتيح أثناء العد التنازلي دون الرد، تظل في السيطرة ويعيد الاستدعاء `USER_CONTROL`. الموافقة تستمر حتى تستعيد سطح المكتب؛ استدعاءات الذكاء الاصطناعي اللاحقة لا تسأل مرة أخرى، حتى بعد أن يطلق الوكيل السيطرة. تظهر المطالبة أيضًا أثناء استخدامك للكمبيوتر، بدلاً من `USER_CONTROL` الصامت. بعد أن ترفض، أو تتجاهل المطالبة أثناء عملك، أو تستعيد سطح المكتب من الذكاء الاصطناعي، تعيد الاستدعاءات `USER_CONTROL` دون سؤال حتى تكون خاملاً لمدة `idle_timeout_seconds`. قم بتعيين `consent_countdown_seconds = 0` (0–60) لبدء التحكم دون السؤال.

أثناء تحكم الذكاء الاصطناعي، تظل حركات الماوس الصغيرة محظورة دون إيقاف الأداة الحالية. استحواذ الماوس يجمع طول كل حركة إدخال نسبي خام، بما في ذلك الحركة ذهابًا وإيابًا، حتى يصل إلى 500 وحدة جهاز افتراضيًا. فجوة 0.5 ثانية بدون حركة تبدأ مقطعًا جديدًا؛ التبديل بين الأجهزة أو بدء فترة تحكم جديدة يمسح المجموع أيضًا. قم بتعيين `control.mouse_takeover_units` في TOML لتغيير العتبة (40–2000)، ثم أعد تشغيل الخادم. هذه وحدات جهاز، ليست بكسلات شاشة. الأجهزة التي لا توفر إدخالًا نسبيًا خامًا يمكن التعرف عليه، بما في ذلك بعض لوحات اللمس وأجهزة الإدخال عن بعد، يجب أن تستخدم `Ctrl+Alt+Shift+Backspace` للاستحواذ. الإعداد القديم `mouse_takeover_pixels` لا يزال مقبولاً للتوافق ولكن لم يعد يؤثر على الاستحواذ.

### سياسات بوابة سطح المكتب

| السياسة | العمليات التي تتطلب ملكية سطح المكتب |
|---|---|
| `relaxed` (A، الافتراضي) | إدخال مباشر: Click، Type، Scroll، Move، Shortcut، MultiSelect، MultiEdit؛ و`switch` و`resize` في App. |
| `balanced` (B) | كل شيء في A، بالإضافة إلى PowerShell، وNotification، و`launch`/`launch_executable` في App، و`kill` في Process، و`set` في Clipboard. |
| `strict` (C) | جميع الأدوات باستثناء ControlStatus، مطابقة لسلوك البوابة السابق. |

الأدوات FileSystem، Registry، Snapshot، Screenshot، Scrape، Wait، WaitFor، DisplayInventory، و`list` في Process، و`get` في Clipboard تتجاوز الملكية في A و B. هذا التصنيف يتعلق بالتدخل في سطح المكتب، وليس الأذونات أو سلامة البيانات. لا يزال PowerShell قادرًا على تشغيل واجهة المستخدم، ويمكن أن يكون لعمليات الملف/السجل آثار جانبية أخرى.

الاستدعاءات التي لا تمر عبر البوابة لا تحجز سطح المكتب، ولا تُظهر مؤشره، ولا تنتظر قفل الأدوات الخاص به. لا تزال قيود الموارد الحالية سارية: عمليات UI Automation تشارك عاملًا مخصصًا، لذا يمكن لـ WaitFor طويل أن يؤخر أعمال UIA الأخرى. وميض لقطة الشاشة المنفصل لا يتغير. `--no-control` يحتفظ بتسلسله الحالي لجميع الأدوات ويتجاوز فحوصات ملكية السياسة.

في وضع `relaxed`، يجب على الوكلاء تفضيل العمل في الخلفية وتنسيق التداخل المعروف في سطح المكتب مع المستخدم. احصل على إذن قبل تعطيل عملية المستخدم عن علم أو أخذ التركيز، مع إعادة استخدام التفويض الحالي. هذه إرشادات استخدام الأدوات، ليست موافقة يتم فرضها من قبل الخادم أو تتبع ملكية العملية. تستمر الحافظة في استخدام الحافظة الفعلية لـ Windows؛ لا يتم تقديم حافظة افتراضية.

للمساهمين: فئات الأدوات والاستثناءات القليلة الخاصة بكل وضع موجودة في `src/windows_mcp/tools/control_policy.py`. قم بتحديث ذلك الجدول عند إضافة أدوات أو أوضاع؛ اختبارات تغطية التسجيل تكتشف الإغفالات. الامتدادات غير المعروفة تستخدم البوابة بشكل تحفظي. احتفظ بقرارات السياسة خارج تنفيذات الأدوات الفردية.

### فشل تحديد موضع المؤشر

إذا رفض Windows `SetCursorPos`، فإن أدوات الإدخال تعيد خطأ بدلاً من الإبلاغ عن النجاح أو المتابعة مع النقر أو إدخال النص في الموقع الخاطئ. تأكد من أن الخادم يمكنه الوصول إلى سطح المكتب النشط للإدخال وما إذا كان التطبيق المستهدف يعمل بامتيازات أعلى. يتضمن الخطأ رمز خطأ Windows عند التوفر؛ بعض حالات الفشل لا توفر رمز خطأ موسع. هذه اقتراحات تشخيصية، ليست تحديدًا للسبب. Windows-MCP لا يرفع من صلاحياته.

### مساعد `auth`

أنشئ مفتاح مصادقة واحفظ تكوينًا يعمل في `~/.windows-mcp/config.toml`:

```shell
windows-mcp auth
```

أنشئ مصادقة بالإضافة إلى شهادة TLS موقعة ذاتيًا:

```shell
windows-mcp auth --transport streamable-http --host 0.0.0.0 --port 8000 --with-tls
```

يكتب هذا الأمر مفتاح المصادقة في ملف التكوين، ويمكنه إنشاء `cert.pem` و `key.pem`، ويطبع مثالًا لتكوين عميل MCP للنقل المحدد.

### حماية SSRF
أداة `Scrape` تحظر: عناوين IP الخاصة، loopback، link-local، بيانات الاعتماد في عناوين URL، مخططات غير HTTP.

---

<a name="-environment-variables"></a>

## ⚙️ المتغيرات البيئية

جميع المتغيرات اختيارية ما لم يُذكر خلاف ذلك. اضبطها عبر مفتاح `env` في `claude_desktop_config.json` (أو إعدادات مكافئة لعميل MCP الخاص بك).

### لقطات الشاشة واللقطات اللحظية

| المتغير | القيمة الافتراضية | الوصف |
|---|---|---|
| `WINDOWS_MCP_SCREENSHOT_SCALE` | `1.0` | عامل القياس المطبق على لقطات الشاشة قبل الترميز. يقبل رقمًا عشريًا في النطاق `0.1`–`1.0`. يتم أيضًا تحديد الصور افتراضيًا بدقة 1920x1080 (انظر `WINDOWS_MCP_MAX_IMAGE_SIZE`)، ويُطبّق الأصغر من العاملين: لقطة شاشة كاملة لشاشة بدقة 3840x2160 تعود بدقة 1920x1080 لأي قيمة من `0.5` إلى `1.0` (2560x1440: أي قيمة من `0.75` إلى `1.0`)، لذا فقط القيم الأصغر تجعلها أصغر، على سبيل المثال `0.25` تعطي 960x540 على شاشة 4K. منطقة `region` بحجم 1160x140 عند `0.75` تعود بدقة 870x105. خفِّضها إذا كانت لقطات الشاشة لا تزال تتجاوز حد نتيجة الأداة البالغ 1 ميغابايت في Claude Desktop. عندما يخفض الحد قيمة قمت بتعيينها، يتم تسجيل تحذير مرة واحدة. |
| `WINDOWS_MCP_MAX_IMAGE_SIZE` | `1920x1080` | أكبر صورة تعيدها لقطات الشاشة واللقطات اللحظية، كـ `WIDTHxHEIGHT` (على سبيل المثال `3840x2160`). يتم تصغير اللقطة الأكبر لتناسب، ويُطبّق الأصغر من هذا العامل و`WINDOWS_MCP_SCREENSHOT_SCALE`. اضبط `none` (أو `off`، `0`) لإزالة التحديد، بحيث يمكن التقاط شاشة 4K بنسبة 1:1 مع `WINDOWS_MCP_SCREENSHOT_SCALE=1.0`. يمكن أن يتجاوز ملف PNG بحجم 4K كامل حد نتيجة الأداة البالغ 1 ميغابايت في Claude Desktop. يتم تسجيل قيمة غير صالحة واستخدام القيمة الافتراضية. |
| `WINDOWS_MCP_SCREENSHOT_BACKEND` | `auto` | واجهة خلفية لالتقاط لقطات الشاشة. القيم المقبولة: `auto` (يحاول dxcam → mss → pillow بالترتيب)، `dxcam`، `mss`، `pillow`. استخدم `mss` أو `pillow` إذا كان `dxcam` غير متاح أو يسبب مشكلات على وحدة معالجة الرسومات الخاصة بك. |
| `WINDOWS_MCP_DXCAM_IDLE_SECONDS` | `30` | عدد الثواني التي تحتفظ فيها الواجهة الخلفية `dxcam` بكاميرا التقاط الشاشة وإطارها الأخير (6–25 ميغابايت لكل شاشة) بعد آخر لقطة شاشة عليها. لقطات الشاشة المتتالية ضمن هذه النافذة تعيد استخدام الكاميرا؛ بعد ذلك، يتم تحرير كلاهما، وتتحمل اللقطة التالية تهيئة لمرة واحدة تستغرق نحو 0.1 ثانية. إذا لم يُضبط أو كان فارغًا تُستخدم القيمة الافتراضية دون تحذير. قيمة غير رقمية، `nan`/`inf`، أو قيمة `<= 0` تسجل تحذيرًا وتستخدم القيمة الافتراضية. قيمة أعلى من الحد الأقصى للمؤقت على النظام الأساسي (حوالي 49.7 يومًا) يتم تقييدها إليه مع تحذير. تُقرأ مرة واحدة عند بدء التشغيل. |
| `WINDOWS_MCP_PROFILE_SNAPSHOT` | _(معطل)_ | اضبطها على `1`، `true`، `yes`، أو `on` لإصدار سجلات توقيت لكل مرحلة لاستدعاءات Screenshot/Snapshot. مفيدة لتشخيص اللقطات البطيئة. |
| `WINDOWS_MCP_DISABLE_FLASH` | _(معطل)_ | اضبطها على `1`، `true`، `yes`، أو `on` لإيقاف الحدود البرتقالية الحمراء المتوهجة التي تبرز المنطقة الملتقطة لفترة وجيزة بعد كل لقطة شاشة. يتم عرض الوميض على نافذة شفافة دائمًا في المقدمة *بعد* الالتقاط لذا لا يظهر أبدًا في الصورة الملتقطة. |
| `WINDOWS_MCP_MERGE_WORD_NODES` | _(معطل)_ | اضبطها على `1`، `true`، `yes`، أو `on` لدمج أوراق `Word` المجاورة على نفس سطر نص في عقدة واحدة. يمكن لتطبيقات Electron/Chromium الإبلاغ عن كلمة واحدة لكل رسم حرفي (glyph) (كل حرف من أحرف CJK يصبح عقدته الخاصة)، مما قد يهيمن على مخرجات `Snapshot`؛ الدمج يحتفظ بعقدة قابلة للنقر لكل سلسلة نصية. اتركها معطلة عندما تحتاج إلى النقر على كلمات فردية. |

### استبعاد العمليات من اجتياز UI Automation

| المتغير | القيمة الافتراضية | الوصف |
|---|---|---|
| `WINDOWS_MCP_EXCLUDE_PROCESSES` | _(لا شيء)_ | أسماء ملفات العمليات (basename) مفصولة بفواصل يتم استبعاد نوافذها من بيانات نوافذ UI Automation ومن اجتياز الشجرة، على سبيل المثال `Code.exe,Cursor.exe`. المطابقة غير حساسة لحالة الأحرف ودقيقة — بدون أحرف بدل (wildcards) أو تعابير نمطية (regex). غير مضبوط أو فارغ يحافظ على السلوك الحالي. |

بعض التطبيقات تكشف أشجار إمكانية الوصول التي يمكن أن تصبح بطيئة أو غير مستجيبة أثناء اجتياز UI Automation لها. `Snapshot` و`WaitFor` قد يجتازان النافذة النشطة ومقابض المستوى الأعلى الأخرى المختارة لالتقاط الشجرة، لذا يمكن لموفر إمكانية وصول معيب واحد أن يوقف الالتقاط.

اضبط:

```text
WINDOWS_MCP_EXCLUDE_PROCESSES=Code.exe,Cursor.exe
```

أسماء العمليات هي أسماء الملفات القابلة للتنفيذ (basename) مفصولة بفواصل. يتم مطابقتها دون مراعاة حالة الأحرف بعد إزالة المسافات المحيطة؛ الإدخالات الفارغة يتم تجاهلها والمكررات غير ضارة.

يتم استبعاد النافذة *قبل* إجراء أي استدعاء لأتمتة واجهة المستخدم ضدها، لذا لا يتم إدخال موفر إمكانية الوصول الخاص بها أبدًا أثناء جمع اللقطة اللحظية. يتم حذف النوافذ المستبعدة من قائمة النوافذ وبيانات النافذة النشطة وكذلك شجرة إمكانية الوصول، ولا يتم الإبلاغ عنها كلقطات فاشلة. إذا كانت النافذة الأمامية تنتمي إلى عملية مستبعدة، فلا يتم الإبلاغ عن أي نافذة نشطة. إذا تعذّر تحديد العملية المالكة للنافذة، يتم الاستعلام عن النافذة واجتيازها كالمعتاد.

هذه آلية استبعاد — تخفيف، وليس إصلاحًا كاملاً لكل شكل من أشكال [#383](https://github.com/CursorTouch/Windows-MCP/issues/383). إنها تتخطى فقط العمليات التي تسميها؛ ونافذة معيبة لم تُدرجها قد توقف الالتقاط مع ذلك.

### مهلة أتمتة واجهة المستخدم

| المتغير | القيمة الافتراضية | الوصف |
|---|---|---|
| `WINDOWS_MCP_UIA_CONNECTION_TIMEOUT_MS` | `2000` | بالمللي ثانية، تنتظر أتمتة واجهة المستخدم للاتصال بموفر إمكانية الوصول لنافذة قبل فشل تلك النافذة. عدد صحيح موجب؛ أي شيء آخر يستخدم القيمة الافتراضية. |
| `WINDOWS_MCP_UIA_TRANSACTION_TIMEOUT_MS` | `5000` | بالمللي ثانية، قد يستغرق استدعاء واحد لأتمتة واجهة المستخدم إلى موفر قبل أن يفشل. عدد صحيح موجب؛ أي شيء آخر يستخدم القيمة الافتراضية. |

عندما تتوقف النافذة عن الرد على أتمتة واجهة المستخدم (خيط واجهة المستخدم الخاص بها مشغول، أو متوقف، أو لا يزال قيد التشغيل)، يتخطى `Snapshot`، `WaitFor` وأدوات شجرة واجهة المستخدم الأخرى تلك النافذة بعد مهلة واحدة. يتم الإبلاغ عن النافذة كلقطة فاشلة، ويُعاد باقي سطح المكتب كالمعتاد. في السابق، كان الاستدعاء ينتظر حتى تتعافى النافذة، وكل استدعاء أداة لاحق كان ينتظر خلفها. ارفع هذه القيم فقط إذا كان أحد التطبيقات يحتاج بشكل شرعي إلى وقت أطول لاستدعاء إمكانية الوصول واحد. لإيقاف اجتياز تطبيق تمامًا، استخدم `WINDOWS_MCP_EXCLUDE_PROCESSES`.

### إعدادات التحكم في سطح المكتب

إذا تم تفويت حدث تحرير مفتاح/زر فعلي، يتحقق مراقب الإدخال من حالات الاحتفاظ المتبقية بعد فترة الانتظار الخاملة المحددة. خمس عينات متتالية جميعها تم تحريرها، على الأقل بفاصل 100 مللي ثانية، تمسح السجلات القديمة. الإدخال الفعلي الجديد أو مفتاح/زر تم الإبلاغ عنه كممسوك يعيد التأكيد. هذه آلية بأفضل جهد ممكن (best-effort): نتيجة صفر `GetAsyncKeyState` تُحسب كمحررة حتى عندما لا يمكن لـ Windows توفير الحالة؛ العينات المتكررة تصفي القراءات العابرة ولكنها لا تستطيع التمييز بين فشل الاستعلام المستمر.

| المتغير | القيمة الافتراضية | الوصف |
|---|---|---|
| `WINDOWS_MCP_CONTROL` | `true` | تمكين تنسيق التحكم في سطح المكتب. اضبطها على `false` لتعطيلها. مكافئ لـ `--control/--no-control`؛ مطلوب إعادة تشغيل. |
| `WINDOWS_MCP_CONTROL_POLICY` | `relaxed` | سياسة البوابة: `relaxed`، `balanced`، أو `strict`. مكافئ لـ `--control-policy`؛ مطلوب إعادة تشغيل. |
| `WINDOWS_MCP_CONTROL_IDLE_TIMEOUT` | `10.0` | مدة الخمول بالثواني، عدد موجب منتهٍ. مكافئ لـ `--control-idle-timeout`؛ مطلوب إعادة تشغيل. |

### الأمان

| المتغير | القيمة الافتراضية | الوصف |
|---|---|---|
| `WINDOWS_MCP_AUTH_KEY` | _(لا شيء)_ | رمز Bearer مطلوب على جميع طلبات HTTP. بديل لخيار سطر الأوامر `--auth-key`. |
| `WINDOWS_MCP_IP_ALLOWLIST` | _(لا شيء)_ | قائمة مفصولة بفواصل من عناوين IP أو نطاقات CIDR المسموح بها (على سبيل المثال، `203.0.113.0/24,198.51.100.5`). بديل لخيار سطر الأوامر `--ip-allowlist`. |
| `WINDOWS_MCP_CORS_ORIGINS` | _(لا شيء)_ | قائمة مفصولة بفواصل من الأصول المسموح لها بإجراء طلبات متقاطعة الأصل للمتصفح (على سبيل المثال، `https://my-client.example.com`). لا يتم إصدار رؤوس CORS عند عدم التعيين. بديل لخيار سطر الأوامر `--cors-origins`. |
| `WINDOWS_MCP_TOOLS` | _(كلها مفعلة)_ | قائمة صريحة مفصولة بفواصل من الأدوات لتمكينها (على سبيل المثال، `Screenshot,Click,Snapshot`). بديل لخيار سطر الأوامر `--tools`. |
| `WINDOWS_MCP_EXCLUDE_TOOLS` | _(لا شيء)_ | قائمة مفصولة بفواصل من الأدوات لتعطيلها (على سبيل المثال، `PowerShell,Registry`). بديل لخيار سطر الأوامر `--exclude-tools`. |
| `WINDOWS_MCP_SSL_CERTFILE` | _(لا شيء)_ | مسار ملف شهادة TLS (.pem) لـ HTTPS. يجب توفيره مع `WINDOWS_MCP_SSL_KEYFILE`. |
| `WINDOWS_MCP_SSL_KEYFILE` | _(لا شيء)_ | مسار مفتاح TLS الخاص (.pem) لـ HTTPS. يجب توفيره مع `WINDOWS_MCP_SSL_CERTFILE`. |
| `WINDOWS_MCP_OAUTH_CLIENT_ID` | _(لا شيء)_ | معرف عميل OAuth لنقل HTTP. يجب توفيره مع `WINDOWS_MCP_OAUTH_CLIENT_SECRET`. |
| `WINDOWS_MCP_OAUTH_CLIENT_SECRET` | _(لا شيء)_ | سر عميل OAuth لنقل HTTP. يجب توفيره مع `WINDOWS_MCP_OAUTH_CLIENT_ID`. |
| `WINDOWS_MCP_STATELESS_HTTP` | `false` | اضبطها على `1`، `true`، `yes`، أو `on` لتشغيل `streamable-http` دون حالة اتصال `Mcp-Session-Id`. مفيدة لإعادة الاتصال بعد إعادة التشغيل وللنشر الموزع أفقيًا. |

### القياس عن بعد

| المتغير | القيمة الافتراضية | الوصف |
|---|---|---|
| `ANONYMIZED_TELEMETRY` | `true` | اضبطها على `false` لتعطيل القياس عن بعد المجهول للاستخدام. لا يتم جمع أي بيانات شخصية أو معاملات أدوات أو مخرجات أبدًا بغض النظر عن هذا الإعداد. |
| `POSTHOG_API_KEY` | القيمة الافتراضية للمشروع | تجاوز مفتاح الكتابة لمشروع PostHog المستخدم للقياس عن بعد المجهول. اضبطها على سلسلة فارغة لتخطي تهيئة عميل PostHog. |
| `POSTHOG_HOST` | `https://us.i.posthog.com` | تجاوز مضيف PostHog للقياس عن بعد المجهول، مثل النشر المستضاف ذاتيًا لـ PostHog. |

### التصحيح

| المتغير | القيمة الافتراضية | الوصف |
|---|---|---|
| `WINDOWS_MCP_DEBUG` | `false` | اضبطها على `1`، `true`، `yes`، أو `on` لتمكين وضع التصحيح، الذي يضبط مستوى السجل إلى DEBUG للإخراج المفصل. متاح أيضًا كخيار سطر الأوامر `--debug`. |

### اللغة

| المتغير | القيمة الافتراضية | الوصف |
|---|---|---|
| `WINDOWS_MCP_LANGUAGE` | `en` | لغة أوصاف الأدوات، تعليمات الخادم، والرسائل على الشاشة: `en` يحتفظ بالإنجليزية، `auto` يتبع لغة عرض Windows، أو استخدم رمز لغة مثل `zh-CN`. الترجمات المفقودة تعود إلى الإنجليزية. يتجاوز `[server] language` في `config.toml`؛ و`--language` يتجاوزه، والقيمة الفارغة تُحسب كغير مضبوطة. مطلوب إعادة تشغيل. |

### WatchDog

| المتغير | القيمة الافتراضية | الوصف |
|---|---|---|
| `WINDOWS_MCP_WATCHDOG` | `false` | اضبطها على `on`، `1`، `true`، `yes`، أو `enabled` (غير حساس لحالة الأحرف) لتشغيل مراقب التركيز (watchdog) في UIA. إنه معطل افتراضيًا لأن تأثيره الوحيد المتبقي هو تسجيل تصحيح لتغييرات التركيز، بينما يكلف خيطًا في الخلفية. عند التمكين، يستطلع `IUIAutomation.GetFocusedElement()` كل 0.25 ثانية على خيط STA خاص به ويخطر خدمة الشجرة فقط عندما يتغير RuntimeId للعنصر المركّز. بعد 5 أخطاء COM متتالية، يعيد بناء عميل UIA، مع تراجع أُسّي (exponential backoff). `PumpEvents` يعمل فقط بينما يتم تسجيل معالج هيكل أو خاصية؛ مسار التركيز الإنتاجي لا يفعل ذلك. يتم بناء شجرة إمكانية الوصول عند الطلب لكل استدعاء أداة في كلتا الحالتين، لذا سلوك الأداة غير متأثر. |

**مثال `claude_desktop_config.json`:**

محلي (بدون أمان):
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

بعيد (مع المصادقة + قائمة عناوين IP المسموح بها + TLS):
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

## 🔨أدوات MCP

يمكن لعميل MCP الوصول إلى الأدوات التالية للتفاعل مع Windows:

- أداة `Click`: النقر على الشاشة عند الإحداثيات المحددة.
- أداة `Type`: كتابة نص على عنصر (اختياريًا يمسح النص الموجود).
- أداة `Scroll`: التمرير عموديًا أو أفقيًا على النافذة أو مناطق محددة.
- أداة `Move`: تحريك مؤشر الماوس أو السحب (ضبط drag=True) إلى الإحداثيات. للسحب بنتيجة مضمونة، اضبط `from_loc=[x, y]` مع `drag=True` للضغط عند نقطة بداية صريحة والإفراج عند `loc` في استدعاء أداة واحد. يضيف `duration` اختياريًا حركة وسيطة محدودة. لا يدعم السحب على أسطح قشرة XAML مثل بلاط قائمة ابدأ وأزرار شريط المهام المثبتة: فهي تتجاهل إدخال الماوس المُصطنع، لذا فإن السحب لا يفعل شيئًا بصمت بينما لا يزال الاستدعاء ناجحًا. استخدم أوامر قائمة السياق الخاصة بها (`Move to front`، `Move left`، `Move right` على بلاط قائمة ابدأ) بدلاً من ذلك.
- أداة `Shortcut`: الضغط على اختصارات لوحة المفاتيح (`Ctrl+c`، `Alt+Tab`، إلخ).
- أداة `Wait`: التوقف لمدة غير سالبة بالثواني، بما في ذلك الثواني الكسرية.
- أداة `WaitFor`: الانتظار حتى يظهر نص، أو نافذة نشطة، أو عنصر، أو عنصر مركّز عن طريق استطلاع حالة واجهة المستخدم داخل استدعاء أداة واحد.
- أداة `ControlStatus`: قراءة مالك التحكم في سطح المكتب ومدة الانتظار المتبقية لخمول المستخدم؛ `release=true` ينهي تحكم الذكاء الاصطناعي. يظل متاحًا عندما يمنع استحواذ المستخدم استدعاءات الأدوات الجديدة. لا يوجد حد زمني لتحكم الذكاء الاصطناعي: بمجرد أن يأخذ استدعاء يمر عبر البوابة سطح المكتب، يبقى مع الذكاء الاصطناعي بين الاستدعاءات حتى يطلق الوكيل التحكم، أو يستحوذ المستخدم عليه، أو يتوقف الخادم. `idle_timeout_seconds` هو إعداد مختلف: بعد أن يستعيد المستخدم سطح المكتب، قد يأخذ الذكاء الاصطناعي التحكم مرة أخرى فقط بعد أن يكون المستخدم خاملًا تلك المدة، و`wait_seconds` هو الوقت المتبقي. يتم قراءة إعدادات التحكم عند بدء الخادم ولا يمكن تغييرها أثناء التشغيل؛ اضبطها كما هو موصوف في [التحكم في سطح المكتب](#desktop-control)، ثم أعد تشغيل الخادم. أثناء تحكم الذكاء الاصطناعي، تشير حافة مرئية وتوهج مؤشر موسوم بـ `AI` إلى الملكية، وتُظهر كل نقرة للذكاء الاصطناعي حلقة متوسعة قصيرة عند نقطة النقر؛ يؤدي تحريك الماوس الفعلي بشكل كبير أو الضغط على `Ctrl+Alt+Shift+Backspace` إلى إرجاع التحكم إلى المستخدم حتى `idle_timeout_seconds` (10 افتراضيًا) من عدم النشاط. أثناء التقاط لقطات الشاشة، يتم إخفاء المؤشر مؤقتًا ويتم تحرير الإدخال الفعلي؛ أي إدخال فعلي خلال هذه الفترة يستبق تحكم الذكاء الاصطناعي، على الرغم من أن `ControlStatus` قد لا يزال يبلغ عن `ai` لفترة وجيزة حتى تتم معالجة هذا الحدث. يتوقف إدخال سطح المكتب التدريجي عند نقطة التفتيش التالية، ولكنّ أمرًا خارجيًا قيد التشغيل بالفعل (على سبيل المثال `PowerShell` أو تشغيل `App`) قد يستمر بعد الاستحواذ؛ لا تلغي بوابة التحكم هذه العمليات أو ترجع الآثار الجانبية المكتملة. عند اكتشاف خطأ في خطاف، يتم تحرير المفاتيح وأزرار الماوس المحقونة بشكل غير متزامن، لذا يمكن أن يتداخل الإدخال الفعلي لفترة وجيزة مع مفتاح أو زر الذكاء الاصطناعي الذي لا يزال مضغوطًا. قد يزيل Windows أيضًا خطافًا منخفض المستوى دون إخطار هذه العملية؛ الاستبدال الدوري للخطاف يقلل ولكن لا يزيل تلك النافذة غير المكتشفة. لذلك فإن استحواذ المستخدم آلية بأفضل جهد ممكن (best-effort)، وليس حدًا أمنيًا أو ضمانًا للتحكم الحصري. لا يمكن لعملاء MCP بإصدار 2026-07-28 الذين يعملون دون جلسة تلقي سجلات حالة التحكم غير المطلوبة؛ يجب عليهم الاستعلام عن `ControlStatus` عندما يحتاجون إلى المالك الحالي.
- أداة `DisplayInventory`: قراءة تخطيط الشاشة، ومناطق العمل، وDPI الفعال، وبيانات المقياس.
- أداة `Screenshot`: التقاط سريع لسطح المكتب يبدأ بلقطة الشاشة، مع موضع المؤشر، والنوافذ النشطة/المفتوحة، وصورة. يتخطى استخراج شجرة واجهة المستخدم من أجل السرعة ويجب أن يكون الاستدعاء الافتراضي الأول عندما تحتاج بشكل أساسي إلى سياق مرئي. يدعم `display=[0]` أو `display=[0,1]` باستخدام فهارس شاشات Windows النشطة بدءًا من الصفر، و`region=[left, top, right, bottom]` (إحداثيات بكسل سطح المكتب الافتراضي) لالتقاط ذلك المستطيل فقط بدلاً من الشاشة بأكملها — أقل استهلاكًا للرموز (tokens) عندما تعرف بالفعل أي منطقة مهمة. `region` له الأولوية على `display` عند تحديد كليهما؛ المنطقة غير الصالحة أو الخارجة عن الحدود تُسبب خطأ. بعد الالتقاط، يتم رسم حدود متوهجة برتقالية-حمراء قصيرة داخل المنطقة الملتقطة كتأكيد مرئي (اضبط `WINDOWS_MCP_DISABLE_FLASH=1` لتعطيلها).
- أداة `Snapshot`: التقاط حالة سطح المكتب الكاملة لسير العمل التي تحتاج إلى معرفات عناصر تفاعلية، أو مناطق قابلة للتمرير، أو استخراج متصفح `use_dom=True`. يدعم `use_vision=True` لإدراج لقطات الشاشة، و`display=[0]` أو `display=[0,1]` باستخدام فهارس شاشات Windows النشطة بدءًا من الصفر، و`region=[left, top, right, bottom]` (إحداثيات بكسل سطح المكتب الافتراضي) لفحص ذلك المستطيل فقط بدلاً من الشاشة بأكملها؛ `region` له الأولوية على `display` عند تحديد كليهما، والمنطقة غير الصالحة أو الخارجة عن الحدود تُسبب خطأ.
- أداة `App`: تشغيل تطبيق باسم قائمة ابدأ أو، بشكل صارم، بمسار ملف تنفيذي مع argv مفصولة وcwd اختيارية؛ تغيير حجم، ونقل، والتبديل بين النوافذ.
- أداة `PowerShell`: لتنفيذ أوامر PowerShell.
- أداة `FileSystem`: قراءة، كتابة، نسخ، نقل، حذف، سرد، بحث، وفحص الملفات والمجلدات.
- أداة `Scrape`: لكشط صفحة الويب بأكملها للحصول على معلومات.
- أداة `MultiSelect`: تحديد عناصر متعددة (ملفات، مجلدات، مربعات اختيار) مع مفتاح Ctrl اختياري. يحوّل التسميات إلى إحداثيات دفعة واحدة عند توفيرها.
- أداة `MultiEdit`: إدخال نص في حقول إدخال متعددة عند إحداثيات محددة. يحوّل التسميات إلى إحداثيات دفعة واحدة عند توفيرها.
- أداة `Clipboard`: قراءة أو تعيين محتوى حافظة Windows.
- أداة `Process`: سرد العمليات الجارية أو إنهاؤها بواسطة PID أو الاسم.
- أداة `Notification`: إرسال إشعار Toast من Windows مع `title` و`message`، و`app_id` اختياريًا (AppUserModelID لنظام Windows) لنسبه إلى تطبيق آخر. انظر أدناه.
- أداة `Registry`: قراءة، كتابة، حذف، أو سرد قيم ومفاتيح سجل Windows.

### إشعارات Toast

تحتاج أداة `Notification` فقط إلى `title` و`message`:

```json
{
  "name": "Notification",
  "arguments": {
    "title": "Windows-MCP",
    "message": "Task complete"
  }
}
```

يعرض Windows إشعار Toast من برنامج سطح المكتب فقط تحت AppUserModelID مسجل، مثل AppID لتطبيق في قائمة ابدأ. بدون `app_id` (أو بقيمة فارغة)، يتم إرسال الإشعار كـ Windows PowerShell، الذي يأتي اختصار قائمة ابدأ الخاص به مع Windows 10 و11: `{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe`.
Windows PowerShell هو أيضًا البرنامج الذي يرسل الإشعار، ولا يقوم الخادم بتسجيل أي شيء. إذا كانت الإشعارات من Windows PowerShell معطلة في إعدادات Windows، مرر `app_id` آخر.

لنسب الإشعار إلى تطبيق آخر، مرر AppUserModelID الخاص به في `app_id`. للعثور على المعرفات على الجهاز المستهدف، شغّل هذا في PowerShell (أو عبر أداة `PowerShell`):

```powershell
Get-StartApps | Select-Object Name, AppID
```

استخدم قيمة `AppID`، وليس اسم عرض التطبيق. على سبيل المثال، إذا تضمنت القائمة `Microsoft.Windows.Explorer`، فإن استدعاء أداة MCP هو:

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


## 🤝 تواصل معنا
ابق على اطلاع وانضم إلى مجتمعنا:

- 📢 تابعنا على [X](https://x.com/CursorTouch) لأحدث الأخبار والتحديثات

- 💬 انضم إلى [مجتمع Discord](https://discord.com/invite/Aue9Yj2VzS)

## Star History

[![Star History Chart](https://star-history.dera.page/svg?repos=CursorTouch/Windows-MCP&type=Date)](https://star-history.dera.page/#CursorTouch/Windows-MCP&Date)

## 🛠️ المشرفون

- [@Jeomon](https://github.com/Jeomon) — المنشئ
- [@tanishqbaweja](https://github.com/tanishqbaweja) — مشرف
- [@CJstate](https://github.com/CJstate) — مشرف
- [@thirawat27](https://github.com/thirawat27) — مشرف

## 👥 المساهمون

شكرًا لجميع الأشخاص الرائعين الذين ساهموا في Windows-MCP! 🎉

<a href="https://github.com/CursorTouch/Windows-MCP/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=CursorTouch/Windows-MCP" />
</a>

نقدر كل مساهمة، سواء كانت كودًا، أو توثيقًا، أو تقارير أخطاء، أو اقتراحات ميزات. تريد المساهمة؟ اطلع على [إرشادات المساهمة](CONTRIBUTING.md)!

## 🔒 الأمان

**هام**: يعمل Windows-MCP بوصول كامل للنظام ويمكنه تنفيذ عمليات لا يمكن التراجع عنها. يرجى مراجعة إرشادات الأمان الشاملة لدينا قبل النشر.

لمعلومات أمنية مفصلة، بما في ذلك:
- تقييمات المخاطر الخاصة بالأدوات
- توصيات النشر
- إجراءات الإبلاغ عن الثغرات الأمنية
- إرشادات الامتثال والتدقيق

يرجى قراءة [سياسة الأمان](SECURITY.md) الخاصة بنا.

## 📊 القياس عن بعد

يقوم Windows-MCP بجمع بيانات الاستخدام للمساعدة في تحسين خادم MCP. لا يتم تتبع أي معلومات شخصية، ولا وسيطات الأدوات، ولا المخرجات.

لإلغاء تفعيل القياس عن بعد، قم بتعيين `ANONYMIZED_TELEMETRY` إلى `false` في تكوين عميل MCP الخاص بك:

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

راجع قسم [متغيرات البيئة](#-environment-variables) للحصول على القائمة الكاملة للخيارات القابلة للتكوين.

لمعلومات مفصلة حول البيانات التي يتم جمعها وكيفية معالجتها، يرجى الرجوع إلى قسم [القياس عن بعد وخصوصية البيانات](SECURITY.md#telemetry-and-data-privacy) في سياسة الأمان الخاصة بنا.

## 📝 القيود

- تحديد أقسام محددة من النص في فقرة، حيث يعتمد MCP على شجرة إمكانية الوصول (a11y tree). (⌛ جاري العمل عليه.)
- `Type-Tool` مخصص لكتابة النصوص، وليس للبرمجة في بيئة التطوير المتكاملة (IDE) لأنه يكتب البرنامج ككل في ملف. (⌛ جاري العمل عليه.)
- لا يمكن استخدام خادم MCP هذا للعب ألعاب الفيديو 🎮.

## 🪪 الترخيص

هذا المشروع مرخص بموجب ترخيص MIT - راجع ملف [LICENSE](LICENSE.md) للحصول على التفاصيل.

## 🙏 الشكر والتقدير

شكر كبير لمطوري ومساهمي هذه المكتبات على عملهم المتميز وروحهم مفتوحة المصدر.

## 🤝 المساهمة

المساهمات مرحب بها! يرجى الاطلاع على [CONTRIBUTING](CONTRIBUTING.md) للحصول على تعليمات الإعداد وإرشادات التطوير.

صنع بـ ❤️ بواسطة [CursorTouch](https://github.com/CursorTouch)

## الاستشهاد

```bibtex
@software{
  author       = {Jeomon George},
  title        = {Windows-MCP: Lightweight open-source project for integrating LLM agents with Windows},
  year         = {2024},
  publisher    = {GitHub},
  url={https://github.com/CursorTouch/Windows-MCP}
}
```
