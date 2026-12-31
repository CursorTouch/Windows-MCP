"""Snapshot's OCR option: clean full-resolution capture and response wiring."""

import asyncio
import io
import threading
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from PIL import Image

from windows_mcp.desktop import service
from windows_mcp.desktop.service import Desktop
from windows_mcp.ocr.service import OcrError, OcrLine, OcrResult, OcrWord
from windows_mcp.tools import snapshot as snapshot_module
from windows_mcp.tree.views import TreeState
from windows_mcp.uia import Rect


def _result() -> OcrResult:
    word = OcrWord("Hello", 10, 20, 60, 18)
    return OcrResult(
        lines=(OcrLine("Hello", 10, 20, 60, 18, (word,)),),
        language="en-US",
    )


class FakeDesktop:
    def __init__(self, image=None):
        self.image = image or Image.new("RGB", (10, 10))
        self.calls = {}

    def get_screenshot(self, capture_rect=None):
        self.calls["rect"] = capture_rect
        return self.image

    def get_screen_box(self):
        return SimpleNamespace(left=-1920, top=0, right=1920, bottom=1080)


class FakeRect:
    def __init__(self, left, top, right, bottom):
        self.left, self.top, self.right, self.bottom = left, top, right, bottom


@pytest.fixture
def fake_recognize(monkeypatch):
    seen = {}

    def recognize(image, language):
        seen["image"] = image
        seen["language"] = language
        return _result()

    monkeypatch.setattr(snapshot_module, "recognize", recognize)
    monkeypatch.setattr(snapshot_module.uia, "Rect", FakeRect)
    return seen


def test_snapshot_ocr_captures_its_region_at_full_resolution(fake_recognize):
    desktop = FakeDesktop()
    region_box = SimpleNamespace(left=10, top=20, right=210, bottom=120)
    capture = {"desktop_state": SimpleNamespace(screenshot_region=region_box)}

    text = snapshot_module._read_snapshot_ocr(
        desktop,
        capture,
        region=[10, 20, 210, 120],
        display=None,
        language="fr-FR",
        include_boxes=True,
    )

    assert fake_recognize["image"] is desktop.image
    assert fake_recognize["language"] == "fr-FR"
    rect = desktop.calls["rect"]
    assert (rect.left, rect.top, rect.right, rect.bottom) == (10, 20, 210, 120)
    assert "OCR text (language en-US, 1 lines, region [10, 20, 210, 120])" in text
    assert "[20,40 60x18] Hello" in text


def test_snapshot_ocr_uses_the_virtual_screen_origin(fake_recognize):
    desktop = FakeDesktop()
    capture = {"desktop_state": SimpleNamespace(screenshot_region=None)}

    text = snapshot_module._read_snapshot_ocr(
        desktop,
        capture,
        region=None,
        display=None,
        language="",
        include_boxes=False,
    )

    assert desktop.calls["rect"] is None
    assert "the whole screen" in text
    assert "Hello" in text


def test_snapshot_ocr_names_the_selected_display(fake_recognize):
    desktop = FakeDesktop()
    region_box = SimpleNamespace(left=0, top=0, right=1920, bottom=1080)
    capture = {"desktop_state": SimpleNamespace(screenshot_region=region_box)}

    text = snapshot_module._read_snapshot_ocr(
        desktop,
        capture,
        region=None,
        display=[0, 1],
        language="",
        include_boxes=False,
    )

    assert "display [0, 1]" in text


class FakeMCP:
    def __init__(self) -> None:
        self.tools = {}

    def tool(self, *, name, **kwargs):
        def decorator(func):
            self.tools[name] = func
            return func

        return decorator


def _registered_snapshot(monkeypatch, desktop):
    mcp = FakeMCP()
    # register() replaces these two for the whole test run. monkeypatch puts them back.
    for name in ("state_tool", "screenshot_tool"):
        monkeypatch.setattr(snapshot_module, name, getattr(snapshot_module, name))
    snapshot_module.register(mcp, get_desktop=lambda: desktop, get_analytics=lambda: None)
    return mcp.tools["Snapshot"]


def _snapshot_tool(monkeypatch, desktop=None):
    tool = _registered_snapshot(monkeypatch, desktop or FakeDesktop())
    monkeypatch.setattr(
        snapshot_module,
        "capture_desktop_state",
        lambda desktop, **kwargs: {
            "desktop_state": SimpleNamespace(screenshot_region=None),
            "screenshot_bytes": b"png",
        },
    )
    monkeypatch.setattr(
        snapshot_module,
        "build_snapshot_response",
        lambda capture_result, **kwargs: ["snapshot text"],
    )
    return tool


@pytest.mark.parametrize("annotate", [True, False], ids=["annotated", "save-with-grid"])
def test_snapshot_ocr_and_preview_use_one_frame(monkeypatch, tmp_path, annotate):
    desktop = Desktop.__new__(Desktop)
    desktop.tree = MagicMock()
    desktop.tree.get_state.return_value = TreeState(status=True)
    desktop.get_displays = lambda: []
    desktop.get_controls_handles = lambda: []
    desktop.get_windows = lambda controls_handles: ([], set())
    desktop.get_active_window = lambda windows: None
    desktop.get_cursor_location = lambda: (60, 60)
    monkeypatch.setattr(service.uia, "GetVirtualScreenRect", lambda: (0, 0, 800, 600))
    monkeypatch.setattr(service, "get_current_desktop", lambda: {"name": "Desktop 1"})
    monkeypatch.setattr(service, "get_all_desktops", lambda: [{"name": "Desktop 1"}])
    monkeypatch.setenv("WINDOWS_MCP_SCREENSHOT_SCALE", "0.5")
    monkeypatch.setenv("WINDOWS_MCP_MAX_IMAGE_SIZE", "none")
    # A second capture would see a different screen.
    frames = [Image.new("RGB", (200, 100), color) for color in ("white", "blue")]
    desktop.get_screenshot = MagicMock(side_effect=frames)
    recognize = MagicMock(return_value=_result())
    monkeypatch.setattr(snapshot_module, "recognize", recognize)
    tool = _registered_snapshot(monkeypatch, desktop)
    path = tmp_path / "preview.png"
    text, preview = asyncio.run(
        tool(
            ocr=True,
            ocr_boxes=True,
            use_vision=annotate,
            save_path=None if annotate else str(path),
            use_annotation=annotate,
            width_reference_line=2,
            height_reference_line=2,
            region=[10, 20, 210, 120],
        )
    )

    desktop.get_screenshot.assert_called_once_with(capture_rect=Rect(10, 20, 210, 120))
    recognize.assert_called_once_with(frames[0], "")
    assert frames[0].size == (200, 100) and frames[0].getextrema() == ((255, 255),) * 3
    assert "[20,40 60x18] Hello" in text
    assert desktop.desktop_state.screenshot is None
    with Image.open(io.BytesIO(preview.data)) as image:
        assert image.size == (100, 50)
        assert image.getpixel((50, 45)) != (255, 255, 255)  # grid
        assert (image.getpixel((25, 20)) != (255, 255, 255)) == annotate  # cursor
    if not annotate:
        assert path.read_bytes() == preview.data

    # OCR on the next call must capture a fresh frame even without a preview.
    result = asyncio.run(tool(ocr=True, region=[10, 20, 210, 120]))
    assert len(result) == 1 and "Hello" in result[0]
    assert desktop.get_screenshot.call_count == 2
    recognize.assert_called_with(frames[1], "")


def test_snapshot_tool_appends_ocr_text_when_asked(monkeypatch):
    calls = {}
    desktop = FakeDesktop()

    def fake_capture(desktop_arg, capture_result, **kwargs):
        calls["capture"] = kwargs
        return desktop.image, (0, 0), "a region"

    def fake_ocr(image, origin, source, language, include_boxes):
        calls["recognize"] = {
            "image": image,
            "origin": origin,
            "source": source,
            "language": language,
            "include_boxes": include_boxes,
        }
        return "OCR TEXT"

    monkeypatch.setattr(snapshot_module, "_capture_snapshot_ocr_image", fake_capture)
    monkeypatch.setattr(snapshot_module, "_recognize_snapshot_ocr", fake_ocr)
    tool = _snapshot_tool(monkeypatch, desktop=desktop)

    result = asyncio.run(
        tool(
            ocr="true",
            ocr_language="en-US",
            ocr_boxes="true",
            region=[0, 0, 10, 10],
            display=[0],
        )
    )

    assert result == ["snapshot text\n\nOCR:\nOCR TEXT"]
    assert calls["capture"] == {"region": [0, 0, 10, 10], "display": [0]}
    assert calls["recognize"] == {
        "image": desktop.image,
        "origin": (0, 0),
        "source": "a region",
        "language": "en-US",
        "include_boxes": True,
    }


def test_snapshot_tool_skips_ocr_by_default(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("OCR should not run")

    monkeypatch.setattr(snapshot_module, "_capture_snapshot_ocr_image", fail)
    monkeypatch.setattr(snapshot_module, "_recognize_snapshot_ocr", fail)
    tool = _snapshot_tool(monkeypatch)

    assert asyncio.run(tool()) == ["snapshot text"]


def test_snapshot_tool_saves_and_builds_off_the_event_loop(monkeypatch):
    seen = {}
    tool = _snapshot_tool(monkeypatch)

    def fake_save(data, path):
        seen["save_thread"] = threading.get_ident()
        seen["save_args"] = (data, path)
        return path

    def fake_build(capture_result, **kwargs):
        seen["build_thread"] = threading.get_ident()
        seen["build_kwargs"] = kwargs
        return ["snapshot text"]

    monkeypatch.setattr(snapshot_module, "save_screenshot", fake_save)
    monkeypatch.setattr(snapshot_module, "build_snapshot_response", fake_build)

    async def run():
        seen["loop_thread"] = threading.get_ident()
        return await tool(save_path="/tmp/shot.png")

    assert asyncio.run(run()) == ["snapshot text"]
    assert seen["save_args"] == (b"png", "/tmp/shot.png")
    assert seen["build_kwargs"] == {"include_ui_details": True, "saved_path": "/tmp/shot.png"}
    assert seen["save_thread"] != seen["loop_thread"]
    assert seen["build_thread"] != seen["loop_thread"]


def test_snapshot_tool_reports_ocr_setup_errors(monkeypatch):
    def missing_extra(*args, **kwargs):
        raise OcrError("OCR needs the optional extra: run 'uv sync --extra ocr'")

    monkeypatch.setattr(
        snapshot_module,
        "_capture_snapshot_ocr_image",
        lambda desktop, capture, **kwargs: (FakeDesktop().image, (0, 0), "a region"),
    )
    monkeypatch.setattr(snapshot_module, "_recognize_snapshot_ocr", missing_extra)
    tool = _snapshot_tool(monkeypatch)

    result = asyncio.run(tool(ocr=True))

    assert "Error reading text with OCR" in result[0]
    assert "uv sync --extra ocr" in result[0]


def test_snapshot_ocr_rejects_boxes_without_ocr(monkeypatch):
    tool = _snapshot_tool(monkeypatch)
    result = asyncio.run(tool(ocr_boxes=True))
    assert "require ocr=True" in result[0]
    result = asyncio.run(tool(ocr_language="en-US"))
    assert "require ocr=True" in result[0]


def test_snapshot_ocr_rejects_a_single_window(monkeypatch):
    tool = _snapshot_tool(monkeypatch)
    result = asyncio.run(tool(ocr=True, window="vlc"))
    assert "cannot be combined with window" in result[0]


def test_a_failed_capture_ends_with_one_full_stop(monkeypatch):
    def fail(*args, **kwargs):
        raise ValueError("No such window.")

    tool = _snapshot_tool(monkeypatch)
    monkeypatch.setattr(snapshot_module, "capture_desktop_state", fail)
    result = asyncio.run(tool(window="vlc"))
    assert result[0].endswith("No such window. Please try again.")


def test_snapshot_ocr_repairs_private_use_and_surrogate_text(fake_recognize):
    desktop = FakeDesktop()
    original = snapshot_module.recognize

    def weird(image, language):
        return OcrResult(
            lines=(OcrLine("\ue000Hello\ud83d", 0, 0, 10, 10),),
            language="en-US",
        )

    snapshot_module.recognize = weird
    try:
        text = snapshot_module._recognize_snapshot_ocr(desktop.image, (0, 0), "a region", "", False)
    finally:
        snapshot_module.recognize = original

    assert "\ue000" not in text
    text.encode("utf-8")
    assert "Hello" in text
