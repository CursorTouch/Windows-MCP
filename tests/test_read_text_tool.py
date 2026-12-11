"""ReadText: OCR formatting, language selection, and area resolution.

The live tests need the optional ``ocr`` extra and an installed Windows OCR
language; they skip rather than fail when either is missing.
"""

import sys
import threading
from types import SimpleNamespace

import pytest
from PIL import Image, ImageDraw, ImageFont

from windows_mcp.ocr import service as ocr
from windows_mcp.ocr.service import OcrLine, OcrResult, OcrWord


def _result() -> OcrResult:
    welcome = OcrWord("Welcome", 10, 20, 60, 18)
    back = OcrWord("back", 80, 20, 40, 18)
    return OcrResult(
        lines=(
            OcrLine("Welcome back", 10, 20, 110, 18, (welcome, back)),
            OcrLine("File", 10, 50, 30, 18, (OcrWord("File", 10, 50, 30, 18),)),
        ),
        language="en-US",
    )


def test_plain_text_lists_the_lines_and_how_to_get_boxes() -> None:
    out = ocr.format_result(_result(), source="window 'Notepad'")

    assert "language en-US" in out
    assert "2 lines" in out
    assert "window 'Notepad'" in out
    assert "Welcome back\nFile" in out
    assert "include_boxes=True" in out


def test_boxes_are_offset_to_absolute_screen_coordinates() -> None:
    out = ocr.format_result(
        _result(), source="a region", include_boxes=True, origin=(100, 200)
    )

    assert "[110,220 110x18] Welcome back" in out
    assert "[110,220 60x18] Welcome" in out
    assert "absolute screen pixels" in out


def test_box_undoes_a_downscale() -> None:
    rect = SimpleNamespace(x=10.0, y=20.0, width=61.0, height=18.0)

    assert ocr._box(rect, 0.5) == (20, 40, 122, 36)


def test_truncation_stops_at_a_line_boundary_and_reports_the_drop() -> None:
    long = OcrResult(
        lines=tuple(OcrLine(f"line {index}", 0, 0, 10, 10) for index in range(50)),
        language="en-US",
    )

    out = ocr.format_result(long, source="the screen", max_chars=40)

    assert "truncated" in out
    assert "line 0" in out
    assert "line 49" not in out


def test_a_missing_extra_explains_the_install_step(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "winrt.windows.media.ocr", None)

    with pytest.raises(ocr.OcrError) as excinfo:
        ocr._imports()

    assert "uv sync --extra ocr" in str(excinfo.value)


def test_an_unknown_language_names_the_installed_ones(monkeypatch) -> None:
    class FakeLanguage:
        def __init__(self, tag: str) -> None:
            self.language_tag = tag

    class FakeEngine:
        @staticmethod
        def is_language_supported(language) -> bool:
            return False

    monkeypatch.setattr(ocr, "available_languages", lambda: ["en-US"])

    with pytest.raises(ocr.OcrError) as excinfo:
        ocr._create_engine("fr-FR", FakeEngine, FakeLanguage)

    message = str(excinfo.value)
    assert "fr-FR" in message
    assert "en-US" in message
    assert "Optional features" in message


def test_recognize_runs_on_a_dedicated_thread(monkeypatch) -> None:
    """A WinRT await on the server's STA or neutral threads never completes."""
    seen: dict[str, str] = {}

    def fake(image, language):
        seen["thread"] = threading.current_thread().name
        return OcrResult(lines=(), language="en-US")

    monkeypatch.setattr(ocr, "_recognize_on_worker", fake)

    assert ocr.recognize(Image.new("RGB", (4, 4))).language == "en-US"
    assert seen["thread"] == "windows-ocr"


def test_no_installed_language_is_reported(monkeypatch) -> None:
    class FakeEngine:
        @staticmethod
        def try_create_from_user_profile_languages():
            return None

    monkeypatch.setattr(ocr, "available_languages", lambda: [])

    with pytest.raises(ocr.OcrError) as excinfo:
        ocr._create_engine("", FakeEngine, None)

    assert "No Windows OCR language" in str(excinfo.value)


# --- area resolution -------------------------------------------------------


def _desktop(windows, foreground=None):
    calls: dict[str, object] = {}

    class Desktop:
        def get_windows(self):
            return windows, set()

        def get_foreground_window(self):
            return SimpleNamespace(NativeWindowHandle=foreground)

        def parse_region_selection(self, region):
            calls["region"] = region
            return SimpleNamespace(left=region[0], top=region[1], right=region[2], bottom=region[3])

        def get_screenshot(self, capture_rect=None):
            calls["rect"] = capture_rect
            return Image.new("RGB", (10, 10))

        def get_screen_box(self):
            return SimpleNamespace(left=0, top=0, right=1920, bottom=1080)

    return Desktop(), calls


def _window(name: str, left=5, top=6, right=105, bottom=206, handle=1):
    box = SimpleNamespace(
        left=left, top=top, right=right, bottom=bottom, width=right - left, height=bottom - top
    )
    return SimpleNamespace(name=name, bounding_box=box, handle=handle)


def test_window_name_matches_fuzzily_and_captures_its_box() -> None:
    from windows_mcp.tools import read_text as tool

    desktop, calls = _desktop([_window("Untitled - Notepad")])

    _, origin, source = tool._capture(desktop, "notepad", None)

    assert source == "window 'Untitled - Notepad'"
    assert origin == (5, 6)
    assert calls["rect"].left == 5


def test_region_wins_over_window_name() -> None:
    from windows_mcp.tools import read_text as tool

    desktop, calls = _desktop([])

    _, origin, source = tool._capture(desktop, "notepad", [10, 20, 30, 40])

    assert source == "region [10, 20, 30, 40]"
    assert origin == (10, 20)
    assert calls["region"] == [10, 20, 30, 40]


def test_a_minimized_window_is_reported_rather_than_ocred() -> None:
    from windows_mcp.tools import read_text as tool

    desktop, _ = _desktop([_window("Notepad", left=0, top=0, right=0, bottom=0)])

    with pytest.raises(ValueError) as excinfo:
        tool._capture(desktop, "notepad", None)

    assert "minimized" in str(excinfo.value)


def test_a_window_behind_another_one_says_so() -> None:
    from windows_mcp.tools import read_text as tool

    desktop, _ = _desktop([_window("Notepad", handle=1)], foreground=99)

    _, _, source = tool._capture(desktop, "notepad", None)

    assert "not the foreground window" in source


def test_the_foreground_window_gets_no_caveat() -> None:
    from windows_mcp.tools import read_text as tool

    desktop, _ = _desktop([_window("Notepad", handle=1)], foreground=1)

    _, _, source = tool._capture(desktop, "notepad", None)

    assert source == "window 'Notepad'"


def test_an_unknown_window_lists_the_open_ones() -> None:
    from windows_mcp.tools import read_text as tool

    desktop, _ = _desktop([_window("Calculator")])

    with pytest.raises(ValueError) as excinfo:
        tool._capture(desktop, "zebra", None)

    assert "Calculator" in str(excinfo.value)


# --- live engine -----------------------------------------------------------


def _engine_ready() -> bool:
    try:
        ocr._imports()
        return bool(ocr.available_languages())
    except ocr.OcrError:
        return False


@pytest.mark.skipif(not _engine_ready(), reason="Windows OCR engine or ocr extra unavailable")
def test_reads_large_text_from_a_rendered_image() -> None:
    # Also the regression test for the STA deadlock: by this point the tool tests
    # above have imported windows_mcp.uia, so this thread is a COM STA, exactly
    # the condition that used to hang recognize().
    image = Image.new("RGB", (900, 220), "white")
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 64)
    ImageDraw.Draw(image).text((40, 60), "Hello OCR 12345", fill="black", font=font)

    result = ocr.recognize(image)

    assert "Hello" in result.text
    assert "12345" in result.text
    assert any(word.width > 0 and word.height > 0 for line in result.lines for word in line.words)
