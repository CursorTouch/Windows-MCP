#!/usr/bin/env python3
"""Check translated READMEs (README.<tag>.md) against README.md.

A translation must keep the structure of README.md: every fenced code block byte for
byte and in order, every inline code span, every URL and relative link, the same
heading levels, table rows and HTML blocks, the language switcher (its own language
as plain text, the others linked), a note pointing to README.md as the up-to-date
version, and an `<a name>` anchor for every in-page link, since translated headings
get different anchors. Long prose lines left identical to the English are reported.

    python scripts/check_readme.py              # every README.<tag>.md
    python scripts/check_readme.py zh-CN ja     # only these

Exits non-zero if any file has a problem.
"""

import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Switcher order and the name each language is shown under.
LANGS = {
    "zh-CN": "简体中文",
    "zh-TW": "繁體中文",
    "ja": "日本語",
    "ko": "한국어",
    "es": "Español",
    "pt-BR": "Português (Brasil)",
    "de": "Deutsch",
    "fr": "Français",
    "ru": "Русский",
    "ar": "العربية",
    "th": "ไทย",
}

FENCE = re.compile(r"^([ \t]*)(```+)[^\n]*\n.*?^\1\2[ \t]*$", re.M | re.S)
URL = r"https?://[^\s)\"'<>]+"
RELATIVE = r"\]\(((?!https?:|#)[^)\s]+)\)"
HTML = ("<details>", "</details>", "<summary>", "<img", "<div", "</div>", "<br>", "<p", "</p>")


def levels(text: str) -> list[int]:
    return [len(m) for m in re.findall(r"^(#{1,6}) ", text, re.M)]


def rows(text: str) -> int:
    return len(re.findall(r"^\s*\|", text, re.M))


def check(tag: str, en: str) -> list[str]:
    tr = (ROOT / f"README.{tag}.md").read_text("utf-8")
    problems: list[str] = []

    en_blocks = [m.group(0) for m in FENCE.finditer(en)]
    tr_blocks = [m.group(0) for m in FENCE.finditer(tr)]
    if len(en_blocks) != len(tr_blocks):
        problems.append(
            f"code blocks: {len(tr_blocks)} in translation, {len(en_blocks)} in English"
        )
    for i, (a, b) in enumerate(zip(en_blocks, tr_blocks), 1):
        if a != b:
            first = a.splitlines()[0][:60]
            problems.append(
                f"code block {i} ({first!r}) differs from English; keep it byte for byte"
            )
            break

    en_text, tr_text = FENCE.sub("", en), FENCE.sub("", tr)

    inline = Counter(re.findall(r"`[^`\n]+`", en_text)) - Counter(re.findall(r"`[^`\n]+`", tr_text))
    if inline:
        problems.append(f"inline code missing or changed: {sorted(inline)[:15]}")
    urls = set(re.findall(URL, en_text)) - set(re.findall(URL, tr_text))
    if urls:
        problems.append(f"URLs missing or changed: {sorted(urls)[:10]}")
    relative = set(re.findall(RELATIVE, en_text)) - set(re.findall(RELATIVE, tr_text))
    if relative:
        problems.append(f"relative links missing: {sorted(relative)}")
    if levels(en_text) != levels(tr_text):
        problems.append(f"heading levels differ: English {levels(en_text)} vs {levels(tr_text)}")
    if rows(en_text) != rows(tr_text):
        problems.append(f"table rows: {rows(tr_text)} in translation, {rows(en_text)} in English")
    for name in HTML:
        if en_text.count(name) != tr_text.count(name):
            problems.append(
                f"{name}: {tr_text.count(name)} in translation, {en_text.count(name)} in English"
            )

    for anchor in sorted(set(re.findall(r"\]\(#([^)]+)\)", en_text))):
        if f"](#{anchor})" not in tr_text:
            problems.append(f"in-page link (#{anchor}) missing")
        if not re.search(rf'<a (?:name|id)="{re.escape(anchor)}"></a>', tr_text):
            problems.append(f'no <a name="{anchor}"></a> before the matching heading')

    switch = next(
        (
            line
            for line in tr.splitlines()
            if 'href="README.md"' in line or "README.zh-CN.md" in line
        ),
        "",
    )
    if not switch:
        problems.append("language switcher line not found")
    else:
        if f'href="README.{tag}.md"' in switch:
            problems.append(
                "switcher links to the page itself; show its own language as plain text"
            )
        if LANGS[tag] not in switch:
            problems.append(f"switcher does not name {LANGS[tag]}")
        if '<a href="README.md">English</a>' not in switch:
            problems.append('switcher needs <a href="README.md">English</a>')
        for other, name in LANGS.items():
            if other != tag and f'<a href="README.{other}.md">{name}</a>' not in switch:
                problems.append(f'switcher needs <a href="README.{other}.md">{name}</a>')
    if "README.md" not in tr.split("</div>", 1)[-1][:600]:
        problems.append("no note after the header pointing to README.md as the up-to-date version")

    skip = re.compile(r"^\s*(\||<|!\[|\[!|https?:)")
    english = {
        line.strip()
        for line in en_text.splitlines()
        if len(line.strip()) > 50 and not skip.match(line)
    }
    same = [line.strip() for line in tr_text.splitlines() if line.strip() in english]
    if same:
        problems.append(f"{len(same)} prose lines left in English, e.g. {same[0][:80]!r}")
    return problems


def main(tags: list[str]) -> int:
    en = (ROOT / "README.md").read_text("utf-8")
    tags = tags or [tag for tag in LANGS if (ROOT / f"README.{tag}.md").exists()]
    failed = 0
    for tag in tags:
        problems = check(tag, en)
        if problems:
            failed += 1
            print(f"README.{tag}.md:")
            print("\n".join(f"  {p}" for p in problems))
        else:
            print(f"README.{tag}.md: OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
