"""SetClipboardText must size its buffer in UTF-16 units, not code points (#437).

A character outside the BMP occupies two UTF-16 units, so sizing from
len(text) under-allocates by one unit per surrogate pair. wcsncpy then stops
short of the tail and, because the source is longer than the copy count, never
writes the terminating NUL -- leaving an unterminated CF_UNICODETEXT behind.

The Win32 clipboard entry points are replaced with a stand-in heap block so the
real wcsncpy copy still runs and the resulting buffer can be read back.
"""

import ctypes

import pytest

from windows_mcp.uia import core

EARTH = "\U0001f30d"
GRINNING = "\U0001f600"


class FakeGlobalHeap:
    """Stands in for the moveable global block the clipboard takes ownership of."""

    HANDLE = 0xABCD

    def __init__(self) -> None:
        self.allocated_bytes: int | None = None
        self.copy_count: int | None = None
        self.stored_format: int | None = None
        self._buffer: ctypes.Array[ctypes.c_char] | None = None

    def alloc(self, flags: int, size: int) -> int:
        self.allocated_bytes = size
        # Deliberately not zero-filled: a buffer the copy fails to terminate
        # must not read back as terminated by accident.
        self._buffer = ctypes.create_string_buffer(b"\xff" * size, size)
        return self.HANDLE

    def lock(self, handle: object) -> int:
        return ctypes.addressof(self._buffer)

    def read_text(self) -> str:
        return ctypes.wstring_at(ctypes.addressof(self._buffer))

    @property
    def raw(self) -> bytes:
        return self._buffer.raw


@pytest.fixture
def heap(monkeypatch: pytest.MonkeyPatch) -> FakeGlobalHeap:
    fake = FakeGlobalHeap()
    kernel32 = ctypes.windll.kernel32
    user32 = ctypes.windll.user32
    msvcrt = ctypes.cdll.msvcrt

    monkeypatch.setattr(core, "_OpenClipboard", lambda value: 1)
    monkeypatch.setattr(user32, "EmptyClipboard", lambda: 1)
    monkeypatch.setattr(kernel32, "GlobalAlloc", fake.alloc)
    monkeypatch.setattr(kernel32, "GlobalLock", fake.lock)
    monkeypatch.setattr(kernel32, "GlobalUnlock", lambda handle: 1)
    monkeypatch.setattr(kernel32, "GlobalFree", lambda handle: 0)
    monkeypatch.setattr(user32, "CloseClipboard", lambda: 1)

    real_wcsncpy = msvcrt.wcsncpy

    def counting_wcsncpy(dst: object, src: object, count: object) -> object:
        fake.copy_count = count.value
        return real_wcsncpy(dst, src, count)

    monkeypatch.setattr(msvcrt, "wcsncpy", counting_wcsncpy)

    def fake_set_clipboard_data(format_: object, handle: object) -> int:
        fake.stored_format = format_.value
        return 1

    monkeypatch.setattr(user32, "SetClipboardData", fake_set_clipboard_data)
    return fake


@pytest.mark.parametrize(
    "text",
    [
        "",
        "plain ascii",
        f"{EARTH}{GRINNING}0123456789abcdefgh",  # 20 code points, 22 UTF-16 units
        f"tail is {EARTH}",
        EARTH * 40,
        "caf\u00e9 \u65e5\u672c\u8a9e",
        f"{EARTH}mixed\U0010fffd",
    ],
)
def test_clipboard_text_survives_the_copy_intact(heap: FakeGlobalHeap, text: str) -> None:
    assert core.SetClipboardText(text) is True

    assert heap.read_text() == text


def test_buffer_is_sized_in_utf16_units_with_room_for_the_terminator(
    heap: FakeGlobalHeap,
) -> None:
    text = f"{EARTH}{GRINNING}0123456789abcdefgh"

    core.SetClipboardText(text)

    units = len(text.encode("utf-16-le")) // 2
    assert units == 22
    assert len(text) == 20, "code points differ from UTF-16 units: that is the bug"
    assert heap.allocated_bytes == (units + 1) * 2
    assert heap.copy_count == units + 1


def test_copied_text_is_nul_terminated(heap: FakeGlobalHeap) -> None:
    text = f"{EARTH}{GRINNING}0123456789abcdefgh"

    core.SetClipboardText(text)

    assert heap.raw.endswith(b"\x00\x00")


def test_astral_tail_is_not_dropped(heap: FakeGlobalHeap) -> None:
    """The reported symptom: one trailing character lost per surrogate pair."""
    text = f"{EARTH}{GRINNING}0123456789abcdefgh"

    core.SetClipboardText(text)

    assert heap.read_text().endswith("gh")


def test_get_clipboard_html_closes_clipboard_when_cf_html_absent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user32 = ctypes.windll.user32
    closed = []

    monkeypatch.setattr(core, "_OpenClipboard", lambda value: 1)
    monkeypatch.setattr(user32, "IsClipboardFormatAvailable", lambda fmt: 0)
    monkeypatch.setattr(user32, "CloseClipboard", lambda: (closed.append(1), 1)[1])

    assert core.GetClipboardHtml() == ""
    assert len(closed) == 1


def test_get_clipboard_html_closes_clipboard_when_handle_or_lock_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    closed = []
    unlocked = []

    monkeypatch.setattr(core, "_OpenClipboard", lambda value: 1)
    monkeypatch.setattr(user32, "IsClipboardFormatAvailable", lambda fmt: 1)
    monkeypatch.setattr(user32, "GetClipboardData", lambda fmt: 0)
    monkeypatch.setattr(kernel32, "GlobalUnlock", lambda handle: (unlocked.append(1), 1)[1])
    monkeypatch.setattr(user32, "CloseClipboard", lambda: (closed.append(1), 1)[1])

    assert core.GetClipboardHtml() == ""
    assert len(closed) == 1
    assert unlocked == []


def test_get_clipboard_html_unlocks_and_closes_clipboard_on_decode_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    buf = ctypes.create_string_buffer(b"\xff\xfe\x00")
    unlocked = []
    closed = []

    monkeypatch.setattr(core, "_OpenClipboard", lambda value: 1)
    monkeypatch.setattr(user32, "IsClipboardFormatAvailable", lambda fmt: 1)
    monkeypatch.setattr(user32, "GetClipboardData", lambda fmt: 0x1234)
    monkeypatch.setattr(kernel32, "GlobalLock", lambda handle: ctypes.addressof(buf))
    monkeypatch.setattr(kernel32, "GlobalUnlock", lambda handle: (unlocked.append(1), 1)[1])
    monkeypatch.setattr(user32, "CloseClipboard", lambda: (closed.append(1), 1)[1])

    with pytest.raises(UnicodeDecodeError):
        core.GetClipboardHtml()

    assert len(unlocked) == 1
    assert len(closed) == 1


def test_set_clipboard_html_nul_terminates_buffer_on_non_zero_heap(
    heap: FakeGlobalHeap,
) -> None:
    assert core.SetClipboardHtml(f"<p>hello {EARTH}</p>") is True
    assert heap.stored_format == core.ClipboardFormat.CF_HTML
    assert heap.raw.endswith(b"\x00")

    decoded = ctypes.c_char_p(ctypes.addressof(heap._buffer)).value.decode("utf-8")
    assert f"<!--StartFragment--><p>hello {EARTH}</p><!--EndFragment-->" in decoded
    assert decoded.endswith("</html>")


def test_set_clipboard_html_frees_handle_and_closes_clipboard_when_lock_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    freed = []
    closed = []

    monkeypatch.setattr(core, "_OpenClipboard", lambda value: 1)
    monkeypatch.setattr(user32, "EmptyClipboard", lambda: 1)
    monkeypatch.setattr(kernel32, "GlobalAlloc", lambda flags, size: 0xABCD)
    monkeypatch.setattr(kernel32, "GlobalLock", lambda handle: 0)
    monkeypatch.setattr(kernel32, "GlobalFree", lambda handle: (freed.append(handle), 0)[1])
    monkeypatch.setattr(user32, "CloseClipboard", lambda: (closed.append(1), 1)[1])

    assert core.SetClipboardHtml("<p>hi</p>") is False
    assert len(freed) == 1
    assert len(closed) == 1


def test_set_clipboard_text_guards_alloc_and_lock_and_closes_clipboard(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    freed = []
    closed = []

    monkeypatch.setattr(core, "_OpenClipboard", lambda value: 1)
    monkeypatch.setattr(user32, "EmptyClipboard", lambda: 1)
    monkeypatch.setattr(kernel32, "GlobalAlloc", lambda flags, size: 0xABCD)
    monkeypatch.setattr(kernel32, "GlobalLock", lambda handle: 0)
    monkeypatch.setattr(kernel32, "GlobalFree", lambda handle: (freed.append(handle), 0)[1])
    monkeypatch.setattr(user32, "CloseClipboard", lambda: (closed.append(1), 1)[1])

    assert core.SetClipboardText("hello") is False
    assert len(freed) == 1
    assert len(closed) == 1

    # GlobalAlloc failure returns False without GlobalFree and still closes clipboard.
    freed.clear()
    closed.clear()
    monkeypatch.setattr(kernel32, "GlobalAlloc", lambda flags, size: 0)
    assert core.SetClipboardText("hello") is False
    assert freed == []
    assert len(closed) == 1


def test_set_clipboard_text_unlocks_frees_and_closes_on_copy_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    msvcrt = ctypes.cdll.msvcrt
    buf = ctypes.create_string_buffer(32)
    unlocked = []
    freed = []
    closed = []

    monkeypatch.setattr(core, "_OpenClipboard", lambda value: 1)
    monkeypatch.setattr(user32, "EmptyClipboard", lambda: 1)
    monkeypatch.setattr(kernel32, "GlobalAlloc", lambda flags, size: 0xABCD)
    monkeypatch.setattr(kernel32, "GlobalLock", lambda handle: ctypes.addressof(buf))
    monkeypatch.setattr(kernel32, "GlobalUnlock", lambda handle: (unlocked.append(1), 1)[1])
    monkeypatch.setattr(kernel32, "GlobalFree", lambda handle: (freed.append(1), 0)[1])
    monkeypatch.setattr(user32, "CloseClipboard", lambda: (closed.append(1), 1)[1])

    def boom(*_args):
        raise OSError("copy failed")

    monkeypatch.setattr(msvcrt, "wcsncpy", boom)

    with pytest.raises(OSError, match="copy failed"):
        core.SetClipboardText("hello")

    assert len(unlocked) == 1
    assert len(freed) == 1
    assert len(closed) == 1


def test_get_clipboard_text_guards_null_handle_and_lock(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    unlocked = []
    closed = []

    monkeypatch.setattr(core, "_OpenClipboard", lambda value: 1)
    monkeypatch.setattr(user32, "IsClipboardFormatAvailable", lambda fmt: 1)
    monkeypatch.setattr(user32, "GetClipboardData", lambda fmt: 0)
    monkeypatch.setattr(kernel32, "GlobalUnlock", lambda handle: (unlocked.append(1), 1)[1])
    monkeypatch.setattr(user32, "CloseClipboard", lambda: (closed.append(1), 1)[1])

    assert core.GetClipboardText() == ""
    assert unlocked == []
    assert len(closed) == 1

    # Non-null handle with NULL GlobalLock must also return "" without GlobalUnlock.
    closed.clear()
    monkeypatch.setattr(user32, "GetClipboardData", lambda fmt: 0x1234)
    monkeypatch.setattr(kernel32, "GlobalLock", lambda handle: 0)
    assert core.GetClipboardText() == ""
    assert unlocked == []
    assert len(closed) == 1


def test_get_clipboard_formats_closes_clipboard_on_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user32 = ctypes.windll.user32
    closed = []

    monkeypatch.setattr(core, "_OpenClipboard", lambda value: 1)
    monkeypatch.setattr(
        user32, "EnumClipboardFormats", lambda fmt: (_ for _ in ()).throw(OSError("enum boom"))
    )
    monkeypatch.setattr(user32, "CloseClipboard", lambda: (closed.append(1), 1)[1])

    with pytest.raises(OSError, match="enum boom"):
        core.GetClipboardFormats()

    assert len(closed) == 1
