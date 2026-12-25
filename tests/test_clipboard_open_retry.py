"""The Clipboard tool with win32clipboard faked (runs on any OS)."""

import asyncio
import importlib.util
import struct
import sys
import types
from pathlib import Path

import pytest
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError


class FakeWin32Error(Exception):
    def __init__(self, winerror, funcname, strerror):
        super().__init__(winerror, funcname, strerror)
        self.winerror = winerror


def make_fake_clipboard(fail_times):
    mod = types.ModuleType("win32clipboard")
    mod.error = FakeWin32Error
    mod.CF_UNICODETEXT = 13
    mod.state = {"opens": 0, "closes": 0, "text": None}

    def open_clipboard():
        mod.state["opens"] += 1
        if mod.state["opens"] <= fail_times:
            raise FakeWin32Error(5, "OpenClipboard", "Access is denied.")

    def close_clipboard():
        mod.state["closes"] += 1

    def set_text(text, fmt):
        mod.state["text"] = text

    mod.OpenClipboard = open_clipboard
    mod.CloseClipboard = close_clipboard
    mod.EmptyClipboard = lambda: None
    mod.SetClipboardText = set_text
    mod.IsClipboardFormatAvailable = lambda fmt: mod.state["text"] is not None
    mod.GetClipboardData = lambda fmt: mod.state["text"]
    return mod


@pytest.fixture
def clipboard_module(monkeypatch):
    if sys.platform != "win32":
        # windows_mcp.infrastructure starts the UIA worker on import; stub what the tool uses.
        infra = types.ModuleType("windows_mcp.infrastructure")
        infra.with_analytics = lambda *a, **k: lambda f: f
        monkeypatch.setitem(sys.modules, "windows_mcp.infrastructure", infra)
        # windows_mcp.tools/__init__ imports every Windows-only tool; load this module alone.
        path = Path(__file__).parents[1] / "src" / "windows_mcp" / "tools" / "clipboard.py"
        spec = importlib.util.spec_from_file_location("_clipboard_under_test", path)
        clipboard = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(clipboard)
    else:
        from windows_mcp.tools import clipboard

    monkeypatch.setattr(clipboard.time, "sleep", lambda s: None)
    return clipboard


def run(clipboard, monkeypatch, fake, args):
    monkeypatch.setitem(sys.modules, "win32clipboard", fake)
    mcp = FastMCP("t")
    clipboard.register(mcp, get_desktop=lambda: None, get_analytics=lambda: None)
    return asyncio.run(mcp.call_tool("Clipboard", args))


def test_busy_clipboard_retries_then_succeeds(clipboard_module, monkeypatch):
    fake = make_fake_clipboard(fail_times=2)
    run(clipboard_module, monkeypatch, fake, {"mode": "set", "text": "hello"})
    assert fake.state["opens"] == 3 and fake.state["closes"] == 1
    assert fake.state["text"] == "hello"


@pytest.mark.parametrize("mode,args", [("set", {"text": "x"}), ("get", {})])
def test_busy_clipboard_gives_controlled_tool_error(clipboard_module, monkeypatch, mode, args):
    fake = make_fake_clipboard(fail_times=99)
    with pytest.raises(ToolError, match="Clipboard is unavailable \\(error 5\\)"):
        run(clipboard_module, monkeypatch, fake, {"mode": mode, **args})
    assert fake.state["opens"] == clipboard_module.OPEN_ATTEMPTS
    assert fake.state["closes"] == 0  # Never close a clipboard we did not open.


def test_backoff_is_exponential(clipboard_module, monkeypatch):
    delays = []
    monkeypatch.setattr(clipboard_module.time, "sleep", delays.append)
    fake = make_fake_clipboard(fail_times=99)
    with pytest.raises(ToolError):
        run(clipboard_module, monkeypatch, fake, {"mode": "get"})
    base = clipboard_module.OPEN_BASE_DELAY
    assert delays == [base, base * 2, base * 4, base * 8]


@pytest.mark.parametrize("line_end", ["\n", "\r\n", "\r"])
def test_set_writes_windows_line_ends(clipboard_module, monkeypatch, line_end):
    fake = make_fake_clipboard(fail_times=0)
    text = "Dear Ann,\nthe room is booked.\n\nTom\n".replace("\n", line_end)
    run(clipboard_module, monkeypatch, fake, {"mode": "set", "text": text})
    assert fake.state["text"] == "Dear Ann,\r\nthe room is booked.\r\n\r\nTom\r\n"


CF_DIB, CF_HDROP, CELLS = 8, 15, 49_400
OLE = {"DataObject": 49_161, "Ole Private Data": 49_171}
FILES = ("C:\\Users\\Ann\\Report.pdf", "C:\\Users\\Ann\\Photos")


@pytest.mark.parametrize(
    ("data", "answer"),
    [
        ({}, "Clipboard is empty."),
        (
            {CF_HDROP: FILES},
            "Clipboard has no text. Copied files and folders: 2\n" + "\n".join(FILES),
        ),
        (
            {CF_DIB: struct.pack("<Iii", 40, 640, 480) + bytes(28)},
            "Clipboard has no text, but an image of 640x480 pixels.",
        ),
        (
            {CF_DIB: struct.pack("<Iii", 40, 640, -480) + bytes(28)},
            "Clipboard has no text, but an image of 640x480 pixels.",
        ),
        ({CELLS: b"cells"}, "Clipboard has no text, but data of another kind."),
        (
            {OLE["DataObject"]: b"", CELLS: b"cells", OLE["Ole Private Data"]: b""},
            "Clipboard has no text, but data of another kind.",
        ),
        (dict.fromkeys(OLE.values(), b""), "Clipboard is empty."),
        ({13: "Hi Ann", CF_HDROP: FILES}, "Clipboard content:\nHi Ann"),
    ],
    ids=[
        "empty",
        "files",
        "image",
        "image from the top",
        "other",
        "other through OLE",
        "cleared through OLE",
        "text and files",
    ],
)
def test_get_says_what_the_clipboard_holds(clipboard_module, monkeypatch, data, answer):
    fake = make_fake_clipboard(fail_times=0)
    fake.CF_DIB, fake.CF_HDROP = CF_DIB, CF_HDROP
    fake.IsClipboardFormatAvailable = data.__contains__
    fake.GetClipboardData = data.__getitem__
    fake.EnumClipboardFormats = dict(zip([0, *data], [*data, 0])).__getitem__
    fake.RegisterClipboardFormat = OLE.__getitem__
    result = run(clipboard_module, monkeypatch, fake, {"mode": "get"})
    assert result.content[0].text == answer
    assert fake.state["closes"] == 1


def test_get_lists_at_most_100_files(clipboard_module, monkeypatch):
    fake = make_fake_clipboard(fail_times=0)
    fake.CF_HDROP = CF_HDROP
    fake.IsClipboardFormatAvailable = lambda fmt: fmt == CF_HDROP
    fake.GetClipboardData = lambda fmt: tuple(f"C:\\{number}.jpg" for number in range(250))
    lines = run(clipboard_module, monkeypatch, fake, {"mode": "get"}).content[0].text.split("\n")
    assert lines[0] == "Clipboard has no text. Copied files and folders: 250"
    assert lines[-2:] == ["C:\\99.jpg", "... and 150 more"]
    assert len(lines) == 102
