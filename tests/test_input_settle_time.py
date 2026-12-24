"""Type must wait for the UI once per call, not once per character.

Since #445 it sends its text one character at a time, so a takeover can stop it
between two of them. Each character also kept the wait meant for the end of the
whole call: 0.05 s on top of the 0.04 s between keys.
"""

from collections.abc import Callable
from unittest.mock import Mock

import pytest

from windows_mcp.desktop import service
from windows_mcp.desktop.control_ledger import InputLedger
from windows_mcp.desktop.service import Desktop
from windows_mcp.uia import core


@pytest.fixture
def owner(monkeypatch: pytest.MonkeyPatch) -> Mock:
    owner = Mock()
    owner.input_ledger = InputLedger()
    owner.physical_key_down.return_value = False
    monkeypatch.setattr(service, "get_controller", lambda: owner)
    return owner


@pytest.fixture
def events(monkeypatch: pytest.MonkeyPatch, owner: Mock) -> list[tuple[str, object]]:
    """Every character and wait, in order, with no real input or waiting."""
    events: list[tuple[str, object]] = []
    monkeypatch.setattr(core.time, "sleep", lambda seconds: events.append(("sleep", seconds)))
    monkeypatch.setattr(service, "sleep", lambda seconds: events.append(("sleep", seconds)))
    monkeypatch.setattr(core, "keybd_event", lambda *args: None)
    monkeypatch.setattr(
        core, "SendUnicodeChar", lambda char, char_mode=True: events.append(("char", char))
    )
    monkeypatch.setattr(service.uia, "Click", lambda *args, **kwargs: None)
    monkeypatch.setattr(service.uia, "GetFocusedControl", lambda: None)
    monkeypatch.setattr(Desktop, "_validate_screen_point", staticmethod(lambda x, y: None))
    monkeypatch.setattr(Desktop, "_refuse_if_blocked", lambda self, x, y: None)
    return events


def _slept(events: list[tuple[str, object]]) -> float:
    return sum(value for kind, value in events if kind == "sleep")


def test_type_settles_once_after_the_last_character(events: list[tuple[str, object]]) -> None:
    text = "line 1\nline 2\n" * 5
    desktop = Desktop.__new__(Desktop)

    desktop.type((1, 2), text)

    typed = [index for index, (kind, _) in enumerate(events) if kind == "char"]
    assert len(typed) == len(text.replace("\n", ""))
    # 0.04 s between keys is what keeps slow systems from losing them (879a09c).
    assert _slept(events[typed[0] : typed[1]]) == pytest.approx(0.04)
    assert events[-1] == ("sleep", 0.05)
    # Enter holds its key for 0.01 s as well.
    assert _slept(events) == pytest.approx(len(text) * 0.04 + text.count("\n") * 0.01 + 0.05)


class SlowField:
    """A focused edit field whose app needs *per_key* seconds for each character."""

    ControlType = service.uia.ControlType.EditControl
    ControlTypeName = "EditControl"
    Name = ClassName = ""
    NativeWindowHandle = 0
    IsPassword = False
    IsReadOnly = False

    def __init__(self, events: list[tuple[str, object]], per_key: float) -> None:
        self.events = events
        self.per_key = per_key

    def GetPattern(self, pattern_id: int) -> "SlowField | None":
        return self if pattern_id == service.uia.PatternId.ValuePattern else None

    @property
    def Value(self) -> str:
        now = done = 0.0
        waiting = []
        for kind, value in self.events:
            if kind == "sleep":
                now += value
            else:
                done = max(done, now) + self.per_key
                waiting.append((done, value))
        return "".join(char for done, char in waiting if done <= now + 1e-9)


@pytest.fixture
def slow_field(
    monkeypatch: pytest.MonkeyPatch, events: list[tuple[str, object]]
) -> Callable[[float], None]:
    def install(per_key: float) -> None:
        field = SlowField(events, per_key)
        monkeypatch.setattr(service, "perf_counter", lambda: _slept(events))
        monkeypatch.setattr(service.uia, "GetFocusedControl", lambda: field)
        monkeypatch.setattr(service.uia, "ControlsAreSame", lambda a, b: a is b)

    return install


@pytest.mark.parametrize("clear", [False, True])
@pytest.mark.parametrize("text", ["notepad", "notepad.", "100 %"])
def test_type_waits_for_an_app_that_is_slower_than_the_keys(
    events: list[tuple[str, object]],
    slow_field: Callable[[float], None],
    owner: Mock,
    text: str,
    clear: bool,
) -> None:
    slow_field(0.08)

    note = Desktop.__new__(Desktop).type((1, 2), text, clear=clear, press_enter=True)

    assert "Warning" not in note
    if clear:
        assert note.endswith(f"Field reads back '{text}'.")


def test_type_does_not_wait_longer_for_an_app_that_keeps_up(
    events: list[tuple[str, object]], slow_field: Callable[[float], None]
) -> None:
    slow_field(0.0)

    assert Desktop.__new__(Desktop).type((1, 2), "notepad") == "Field reads back 'notepad'."

    assert _slept(events) == pytest.approx(7 * 0.04 + 0.05)


def test_type_gives_up_on_text_that_never_arrives(
    events: list[tuple[str, object]], slow_field: Callable[[float], None]
) -> None:
    slow_field(60.0)

    with pytest.raises(RuntimeError, match="did not arrive.*Enter was not pressed"):
        Desktop.__new__(Desktop).type((1, 2), "notepad", press_enter=True)

    assert _slept(events) == pytest.approx(7 * 0.04 + 0.05 + 1.0, abs=0.051)
