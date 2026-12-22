"""Scrape must return non-HTML bodies as fetched.

The reported bug: every body went through markdownify, which reads plain text
as a single HTML text node. JSON, source files and text lost their line breaks
and indentation, and "_" / "*" came back backslash-escaped.

A PDF, an image or another binary file must be refused with an error. Scrape
decoded its bytes as text, so a 2.2 MB PDF came back as 2.2 million characters
of noise.
"""

import pytest
from markdownify import markdownify

from tests.test_scrape_encoding import _scrape

PYTHON_SOURCE = "def add(a, b):\n    return a * b  # snake_case_name\n\nprint(add(2, 3))\n"
JSON_BODY = '{\n  "user_name": "a_b",\n  "glob": "*.py"\n}\n'
HTML_PAGE = "<html><body><h1>Title</h1><p>snake_case <b>bold</b></p></body></html>"

# How a PNG, a Word document (a ZIP archive) and a Windows program begin.
PNG = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x10\x00\x00\x00\x10\x08\x02\x00\x00\x00"
DOCX = b"PK\x03\x04\x14\x00\x06\x00\x08\x00\x00\x00!\x00"
EXE = b"MZ\x90\x00\x03\x00\x00\x00\x04\x00\x00\x00\xff\xff\x00\x00"
# A PDF of plain text from ReportLab, which writes ASCII85 streams, has no NUL byte at all.
ASCII_PDF = (
    b"%PDF-1.3\n1 0 obj\n<< /Filter [ /ASCII85Decode /FlateDecode ] /Length 21 >>\n"
    b"stream\nGap@E5u+Q@&4Q!3%V'D~>\nendstream\nendobj\n"
)


@pytest.mark.parametrize(
    ("body", "content_type"),
    [
        (PYTHON_SOURCE, "text/plain; charset=utf-8"),
        (PYTHON_SOURCE, "text/x-python"),
        (JSON_BODY, "application/json"),
        (JSON_BODY, "application/json; charset=utf-8"),
        # What GitHub sends for a text file on a release page, such as a checksum list.
        (PYTHON_SOURCE, "application/octet-stream"),
    ],
    ids=["text-plain", "text-x-python", "json", "json-charset", "octet-stream"],
)
def test_scrape_returns_non_html_body_verbatim(
    monkeypatch: pytest.MonkeyPatch, body: str, content_type: str
) -> None:
    content = _scrape(monkeypatch, body.encode("utf-8"), content_type)

    assert content == body


@pytest.mark.parametrize(
    "content_type", ["text/html", "TEXT/HTML; charset=utf-8", "application/xhtml+xml"]
)
def test_scrape_still_converts_html_to_markdown(
    monkeypatch: pytest.MonkeyPatch, content_type: str
) -> None:
    content = _scrape(monkeypatch, HTML_PAGE.encode("utf-8"), content_type)

    assert content == markdownify(html=HTML_PAGE)
    assert "**bold**" in content


def test_scrape_still_converts_html_with_a_nul(monkeypatch: pytest.MonkeyPatch) -> None:
    # A stray NUL does not make a web page a binary file.
    page = HTML_PAGE.replace("snake_case", "snake\0case")

    content = _scrape(monkeypatch, page.encode("utf-8"), "text/html; charset=utf-8")

    assert content == markdownify(html=page)


@pytest.mark.parametrize("content_type", ["application/rtf", "application/octet-stream"])
def test_scrape_still_reads_text_that_ends_with_a_nul(
    monkeypatch: pytest.MonkeyPatch, content_type: str
) -> None:
    # The RTF licenses in Windows' System32 folder do.
    body = "{\\rtf1\\ansi MICROSOFT SOFTWARE LICENSE TERMS\\par\r\n}\r\n\0"

    assert _scrape(monkeypatch, body.encode("ascii"), content_type) == body


@pytest.mark.parametrize(
    "content_type",
    ["text/plain", "text/plain; charset=utf-8", "application/json", "application/octet-stream"],
)
def test_scrape_still_reads_utf16_text(monkeypatch: pytest.MonkeyPatch, content_type: str) -> None:
    # Every other byte of this body is NUL, but the decoded text has none.
    content = _scrape(monkeypatch, PYTHON_SOURCE.encode("utf-16"), content_type)

    assert content == PYTHON_SOURCE


def test_scrape_still_reads_utf32_text(monkeypatch: pytest.MonkeyPatch) -> None:
    # The byte order mark of UTF-32 starts with the one of UTF-16.
    content = _scrape(monkeypatch, PYTHON_SOURCE.encode("utf-32"), "text/plain")

    assert content == PYTHON_SOURCE


@pytest.mark.parametrize(
    ("body", "content_type"),
    [
        (ASCII_PDF, "application/pdf"),
        (PNG, "image/png"),
        (DOCX, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        (EXE, "application/octet-stream"),
        (PNG, ""),
    ],
    ids=["pdf", "png", "docx", "exe", "no-content-type"],
)
def test_scrape_refuses_a_binary_file(
    monkeypatch: pytest.MonkeyPatch, body: bytes, content_type: str
) -> None:
    with pytest.raises(ValueError, match="^This URL is a binary file"):
        _scrape(monkeypatch, body, content_type)
