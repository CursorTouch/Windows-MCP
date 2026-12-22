"""Type must wait for the UI once per call, not once per character.

Since #445 it sends its text one character at a time, so a takeover can stop it
between two of them. Each character also kept the wait meant for the end of the
whole call: 0.05 s on top of the 0.04 s between keys.
"""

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
