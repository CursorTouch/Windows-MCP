#!/usr/bin/env python3
"""Check translated tool descriptions in src/windows_mcp/language/ against en.json.

Every variant of a language file must translate the server instructions, every tool
description and every parameter description, and keep each code-like token of the
English unchanged: tool and parameter names, key=value pairs, quoted literals, key
names and chords, PowerShell names, env vars, paths and numbers. The model has to
reproduce these exactly, so a translated `clear=True` or "ctrl+c" breaks the tool.

    python scripts/check_language.py          # every language file
    python scripts/check_language.py zh ja    # only these

Exits non-zero if any file has a problem.
"""

import json
import re
import sys
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "src" / "windows_mcp" / "language"

PATTERNS = [
    r"\b[A-Za-z_][A-Za-z0-9_]*=(?:\[[^\]]*\]|\"[^\"]*\"|'[^']*'|[^\s,;)]+)",  # key=value
    r"\b[a-z]+(?:_[a-z]+)+\b",  # snake_case identifiers
    r"\b[A-Z][A-Z0-9]*_[A-Z0-9_]+\b",  # ENV_VARS
    r"\b(?:HKCU|HKLM|HKEY|PID|CPU|UIA|DOM|PNG|DPI|URL|HTTP|LLM|XAML|AppUserModelID|AppID"
    r"|Get-StartApps|Select-Object|Invoke-WebRequest|Start-Process|-NoNewWindow|ExpandString"
    r"|MultiString|Binary|PowerShell|Chrome|Edge|Firefox|Windows PowerShell)\b",
    r"\b(?:Ctrl|Shift|Alt|Win)(?:\+[A-Za-z]+)+\b",  # key chords
    r"\b(?:Home|End|Backspace|Enter)\b",  # key names
    r"\[[^\]\n]{1,40}\]",  # [x, y], [left, top, right, bottom]
    r"~/\.windows-mcp/config\.toml|\[control\]|--[a-z][a-z-]+",
    r"%[A-Z]+%",
    r"\b\d+(?:\.\d+)?(?:x\d+)?\b",  # numbers, 1920x1080
]


def quoted(text: str) -> list[str]:
    """Quoted literals that look like code: no spaces, or code characters.

    An apostrophe inside a word ("element's") is not a quote.
    """
    out = []
    for pair in re.findall(r"\"([^\"\n]{1,60})\"|(?<![A-Za-z])'([^'\n]{1,60})'(?![A-Za-z])", text):
        literal = pair[0] or pair[1]
        if " " not in literal or re.search(r"[=+\\:\[]|0x", literal):
            out.append(literal)
    return out


def tokens(text: str, tools: list[str]) -> set[str]:
    found = set(quoted(text))
    for pattern in PATTERNS:
        found.update(re.findall(pattern, text))
    found.update(name for name in tools if re.search(rf"\b{name}\b", text))
    # A token at the end of a sentence must not carry the full stop with it.
    return {t.rstrip(".,;:") for t in found if t.rstrip(".,;:")}


def check(code: str, en: dict) -> list[str]:
    data = json.loads((FOLDER / f"{code}.json").read_text("utf-8"))
    tools = sorted(en["tools"])
    problems: list[str] = []

    def compare(where: str, english: str, translated: object, names: list[str]) -> None:
        if not isinstance(translated, str) or not translated.strip():
            problems.append(f"{where}: missing")
            return
        if translated.strip() == english.strip():
            problems.append(f"{where}: identical to English (not translated)")
        lost = sorted(t for t in tokens(english, names) if t not in translated)
        if lost:
            problems.append(f"{where}: code tokens changed or missing: {lost}")

    if data.get("language") != code:
        problems.append(f'"language" must be "{code}"')
    if not data.get("variants"):
        problems.append("no variants")
    seen: list[str] = []
    for variant in data.get("variants", []):
        tags = variant.get("tags", [])
        name = f"variant {tags}"
        for tag in tags:
            if tag != "*" and tag.lower().split("-")[0] != code:
                problems.append(f"{name}: tag {tag} is not {code}-*")
        seen += [t.lower() for t in tags]
        compare(f"{name} instructions", en["instructions"], variant.get("instructions"), tools)
        entries = variant.get("tools", {})
        extra = sorted(set(entries) - set(tools))
        if extra:
            problems.append(f"{name}: unknown tools {extra}")
        for tool in tools:
            entry = entries.get(tool, {})
            english = en["tools"][tool]
            compare(
                f"{name} {tool}.description",
                english["description"],
                entry.get("description"),
                tools,
            )
            for param, text in english.get("params", {}).items():
                compare(
                    f"{name} {tool}.params.{param}",
                    text,
                    entry.get("params", {}).get(param),
                    tools,
                )
            unknown = sorted(set(entry.get("params", {})) - set(english.get("params", {})))
            if unknown:
                problems.append(f"{name} {tool}: unknown params {unknown}")
        # On-screen text: a variant that translates it translates all of it, so a
        # prompt the reader would otherwise get in English is an omission.
        gui = variant.get("gui", {})
        unknown = sorted(set(gui) - set(en.get("gui", {})))
        if unknown:
            problems.append(f"{name}: unknown gui text {unknown}")
        missing = sorted(set(en.get("gui", {})) - set(gui))
        if gui and missing:
            problems.append(f"{name}: gui text missing {missing}")
        for key, english in en.get("gui", {}).items():
            if key not in gui:
                continue
            # On-screen text names no tool, so a word such as "Move" is prose here.
            compare(f"{name} gui.{key}", english, gui[key], [])
            # A placeholder holds a value the code fills in, such as the shortcut.
            for placeholder in re.findall(r"\{\w+\}", english):
                if placeholder not in gui[key]:
                    problems.append(f"{name} gui.{key}: missing {placeholder}")
            # Format fills only the names in English, so a new one raises at runtime.
            added = sorted(
                set(re.findall(r"\{\w+\}", gui[key])) - set(re.findall(r"\{\w+\}", english))
            )
            if added:
                problems.append(f"{name} gui.{key}: unknown placeholders {added}")
    if len(seen) != len(set(seen)):
        problems.append("a tag is listed in more than one variant")
    return problems


def main(codes: list[str]) -> int:
    en = json.loads((FOLDER / "en.json").read_text("utf-8"))["variants"][0]
    codes = codes or sorted(p.stem for p in FOLDER.glob("*.json") if p.stem != "en")
    failed = 0
    for code in codes:
        problems = check(code, en)
        if problems:
            failed += 1
            print(f"{code}.json:")
            print("\n".join(f"  {p}" for p in problems))
        else:
            print(f"{code}.json: OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
