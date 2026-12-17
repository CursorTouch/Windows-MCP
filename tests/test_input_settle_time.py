"""Scroll and Type must wait for the UI once per call, not once per wheel turn or key.

Since #445 both send their input one step at a time, so a takeover can stop them
between two steps. Each step also kept the wait meant for the end of the whole
call: Scroll slept 0.5 s after every wheel turn (10 turns took 5.5 s) and Type
0.05 s after every character on top of the 0.04 s between keys.
"""

from unittest.mock import Mock

import pytest

from windows_mcp.desktop import control, service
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
    """Every wheel turn, character and wait, in order, with no real input or waiting."""
    events: list[tuple[str, object]] = []
    monkeypatch.setattr(core.time, "sleep", lambda seconds: events.append(("sleep", seconds)))
    monkeypatch.setattr(service, "sleep", lambda seconds: events.append(("sleep", seconds)))
    monkeypatch.setattr(
        core, "mouse_event", lambda flags, dx, dy, data, extra: events.append(("wheel", data))
    )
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


@pytest.mark.parametrize(
    ("scroll_type", "direction", "delta"),
    [
        ("vertical", "up", 120),
        ("vertical", "down", -120),
        ("horizontal", "left", 120),
        ("horizontal", "right", -120),
    ],
)
def test_scroll_settles_once_after_the_last_wheel_turn(
    events: list[tuple[str, object]], scroll_type: str, direction: str, delta: int
) -> None:
    desktop = Desktop.__new__(Desktop)

    desktop.scroll(type=scroll_type, direction=direction, wheel_times=10)

    wheel = [index for index, event in enumerate(events) if event == ("wheel", delta)]
    assert len(wheel) == 10
    # Between two turns only the pacing is left, and the full settle time still
    # follows the last one.
    assert _slept(events[wheel[0] : wheel[-1]]) == pytest.approx(9 * 0.05)
    assert _slept(events[wheel[-1] :]) >= 0.05 + core.OPERATION_WAIT_TIME


def test_scroll_can_still_be_stopped_between_two_wheel_turns(
    events: list[tuple[str, object]], owner: Mock
) -> None:
    owner.checkpoint_current.side_effect = [
        None,
        None,
        None,
        control.ControlBlocked("CONTROL_PREEMPTED", {"state": "user"}),
    ]
    desktop = Desktop.__new__(Desktop)

    with pytest.raises(control.ControlBlocked):
        desktop.scroll(wheel_times=10)

    assert events.count(("wheel", -120)) == 2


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
