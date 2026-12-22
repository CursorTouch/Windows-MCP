"""Scrape must not return the data of images and other files that are embedded in a page.

The bug: an image can be part of the page itself, as a ``data:`` URL. Scrape
returned such a URL in full, so the charts of one Jupyter notebook page came back
as more than 300,000 characters that no model can read.
"""

import pytest
from markdownify import markdownify

from tests.test_scrape_encoding import _scrape

PAYLOAD = "iVBORw0KGgoAAAANSUhEUgAA" * 2000


def _scrape_html(monkeypatch: pytest.MonkeyPatch, body: str) -> str:
    page = f"<html><body>{body}</body></html>"
    return _scrape(monkeypatch, page.encode("utf-8"), "text/html; charset=utf-8")


@pytest.mark.parametrize(
    ("element", "expected"),
    [
        (
            f'<img alt="Sales" title="2026" src="data:image/png;base64,{PAYLOAD}">',
            '![Sales](data:image/png;base64,... "2026")',
        ),
        (f'<img src=" DATA:image/png;base64,{PAYLOAD}">', "![](DATA:image/png;base64,...)"),
        (
            "<img alt='Logo' src=\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg'>"
            "<path d='M0,0 (1)'/></svg>\">",
            "![Logo](data:image/svg+xml;utf8,...)",
        ),
        (f'<img src="data:{PAYLOAD}">', f"![](data:{PAYLOAD[:100]},...)"),
        (
            f'<video poster="data:image/png;base64,{PAYLOAD}">Orbit'
            f'<source type="video/mp4" src="data:video/mp4;base64,{PAYLOAD}"></video>',
            "[![Orbit](data:image/png;base64,...)](data:video/mp4;base64,...)",
        ),
        (
            f'<a download="sales.csv" href="data:text/csv;base64,{PAYLOAD}">Download CSV</a>',
            "[Download CSV](data:text/csv;base64,...)",
        ),
        (
            f'<a href="data:image/png;base64,{PAYLOAD}">'
            f'<img alt="Sales" src="data:image/png;base64,{PAYLOAD}"></a>',
            "[![Sales](data:image/png;base64,...)](data:image/png;base64,...)",
        ),
    ],
    ids=["png", "uppercase", "svg", "no-comma", "video", "download-link", "linked-image"],
)
def test_scrape_leaves_out_embedded_data(
    monkeypatch: pytest.MonkeyPatch, element: str, expected: str
) -> None:
    content = _scrape_html(monkeypatch, f"<p>Before</p><div>{element}</div><p>After</p>")

    assert content.split("\n\n") == ["Before", expected, "After"]


def test_scrape_keeps_other_urls_and_text_about_data_urls(monkeypatch: pytest.MonkeyPatch) -> None:
    body = (
        '<img alt="Map" src="https://example.com/map.png?data:image/png;base64,abc">'
        '<p>Write <code>src="data:image/png;base64,iVBORw0KGgo="</code> to embed an image.</p>'
        '<a href="data:text/plain,Hello">Greeting</a>'
    )

    content = _scrape_html(monkeypatch, body)

    assert content == markdownify(html=f"<html><body>{body}</body></html>")
    assert "iVBORw0KGgo=" in content
