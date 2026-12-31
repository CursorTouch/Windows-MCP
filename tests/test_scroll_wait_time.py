"""Scroll must only apply the trailing OPERATION_WAIT_TIME once, not per notch.

uia.WheelUp / uia.WheelDown already sleep `interval` (0.05 s) after each notch
and then sleep `waitTime` (default OPERATION_WAIT_TIME = 0.5 s) once at the end.
Calling WheelUp(1) / WheelDown(1) inside a loop without waitTime=0.0 turned a
single 0.5 s settle into a 0.5 s sleep on every notch (~11 s for 20 notches).
"""

from __future__ import annotations

from unittest.mock import Mock

import pytest

from windows_mcp.desktop import service
from windows_mcp.desktop.control_ledger import InputLedger
from windows_mcp.desktop.service import Desktop


class _StubOwner:
    def __init__(self, fail_on_checkpoint: int | None = None) -> None:
        self.input_ledger = InputLedger()
        self.checkpoints = 0
        self.steps = 0
        self._fail_on_checkpoint = fail_on_checkpoint

    def checkpoint_current(self) -> None:
        self.checkpoints += 1
        if self._fail_on_checkpoint is not None and self.checkpoints == self._fail_on_checkpoint:
            raise RuntimeError("CONTROL_PREEMPTED")

    def record_step_current(self, *, scroll_progress: bool) -> None:
        assert scroll_progress
        self.steps += 1

    def physical_key_down(self, _vk: int) -> bool:
        return False


def _make_desktop(
    monkeypatch: pytest.MonkeyPatch,
    owner: _StubOwner,
) -> tuple[Desktop, list[tuple[str, tuple, dict]]]:
    calls: list[tuple[str, tuple, dict]] = []

    for name in ("WheelUp", "WheelDown", "PressKey", "ReleaseKey"):
        def _record(
            *args: object, _name: str = name, **kwargs: object
        ) -> None:
            calls.append((_name, args, kwargs))

        monkeypatch.setattr(service.uia, name, _record)

    monkeypatch.setattr(service, "get_controller", lambda: owner)
    desktop = object.__new__(Desktop)
    desktop.move = Mock()
    return desktop, calls


@pytest.mark.parametrize(
    ("scroll_type", "direction", "expected_helper"),
    [
        ("vertical", "up", "WheelUp"),
        ("vertical", "down", "WheelDown"),
        ("horizontal", "left", "WheelUp"),
        ("horizontal", "right", "WheelDown"),
    ],
)
def test_scroll_applies_trailing_wait_only_on_final_notch(
    monkeypatch: pytest.MonkeyPatch,
    scroll_type: str,
    direction: str,
    expected_helper: str,
) -> None:
    owner = _StubOwner()
    desktop, calls = _make_desktop(monkeypatch, owner)

    desktop.scroll(type=scroll_type, direction=direction, wheel_times=4)

    wheel_calls = [c for c in calls if c[0] in ("WheelUp", "WheelDown")]
    assert len(wheel_calls) == 4
    assert [c[0] for c in wheel_calls] == [expected_helper] * 4
    assert [c[1] for c in wheel_calls] == [(1,)] * 4
    assert [c[2]["waitTime"] for c in wheel_calls] == [
        0.0,
        0.0,
        0.0,
        service.uia.OPERATION_WAIT_TIME,
    ]
    # Horizontal scrolling checks again inside the capture guard before pressing Shift.
    assert owner.checkpoints == (6 if scroll_type == "horizontal" else 5)
    assert owner.steps == 4


def test_scroll_single_notch_preserves_default_trailing_wait(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner = _StubOwner()
    desktop, calls = _make_desktop(monkeypatch, owner)

    desktop.scroll(type="vertical", direction="down", wheel_times=1)

    assert calls == [
        ("WheelDown", (1,), {"waitTime": service.uia.OPERATION_WAIT_TIME})
    ]
    assert owner.checkpoints == 2
    assert owner.steps == 1


def test_horizontal_scroll_releases_shift_when_preempted_mid_loop(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Entry, guard, first notch, then preemption before the second notch.
    owner = _StubOwner(fail_on_checkpoint=4)
    desktop, calls = _make_desktop(monkeypatch, owner)

    with pytest.raises(RuntimeError, match="CONTROL_PREEMPTED"):
        desktop.scroll(type="horizontal", direction="right", wheel_times=5)

    assert [c[0] for c in calls] == ["PressKey", "WheelDown", "ReleaseKey"]
    assert calls[1][2]["waitTime"] == 0.0
    assert owner.steps == 1
