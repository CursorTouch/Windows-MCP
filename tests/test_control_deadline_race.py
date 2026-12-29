"""A hook can run while another thread ends or starts AI control.

Hooks read _suppress and then _deadline without the coordinator's lock. A change between
the two reads must not look like an expired deadline, which fails open: control becomes
unavailable and the desktop then counts as in use by the person.
"""

import ctypes
import time
from collections.abc import Callable
from types import SimpleNamespace

import pytest

from windows_mcp.desktop import control, control_worker


class InterleavedCoordinator(control.ControlCoordinator):
    """Runs one action right after _suppress is read, or right after it is set to True."""

    after_read: Callable[[], object] | None = None
    after_arm: Callable[[], object] | None = None

    @property
    def _suppress(self) -> bool:
        value = self._suppress_value
        action, self.after_read = self.after_read, None
        if action:
            action()
        return value

    @_suppress.setter
    def _suppress(self, value: bool) -> None:
        self._suppress_value = value
        if value and self.after_arm:
            action, self.after_arm = self.after_arm, None
            action()


def _mouse(owner: control.ControlCoordinator) -> int:
    data = control._MouseHookData()
    data.pt.x = 5
    return owner._physical_mouse(0, 0x200, ctypes.addressof(data))


def _key(owner: control.ControlCoordinator) -> int:
    data = control._KeyHookData()
    data.vkCode = 0x41
    return owner._physical_key(0, 0x100, ctypes.addressof(data))


@pytest.fixture
def owner(monkeypatch: pytest.MonkeyPatch) -> InterleavedCoordinator:
    monkeypatch.setattr(control._user32, "CallNextHookEx", lambda *args: 0)
    owner = InterleavedCoordinator()
    with owner._lock:
        owner._set_locked("ready")
    return owner


def _give_ai_control(owner: InterleavedCoordinator) -> None:
    owner.set_health_probe(lambda: True)
    token = owner.begin_call("Click")
    owner.arm_visible(token)
    owner.checkpoint(token)


def _take_over(owner: InterleavedCoordinator) -> None:
    with owner._lock:
        owner._set_locked("user")


def _expire_call_lease(owner: InterleavedCoordinator) -> None:
    with owner._lock:
        owner._active_call_since -= owner.call_lease_timeout_seconds
        assert owner._tick_locked(time.monotonic())


def _withdraw_refresh(owner: InterleavedCoordinator) -> None:
    # The refresh publishes suppression, then finds that the server is stopping.
    answers = iter([False, True])
    owner._stop = SimpleNamespace(is_set=lambda: next(answers))
    control_worker.refresh_deadline(owner, time.monotonic())


@pytest.mark.parametrize("hook", [_mouse, _key], ids=["mouse", "key"])
@pytest.mark.parametrize(
    "end",
    [
        control.ControlCoordinator.release,
        _take_over,
        _expire_call_lease,
        control.ControlCoordinator.stop,
        _withdraw_refresh,
    ],
    ids=["release", "takeover", "call-lease", "stop", "withdrawn-refresh"],
)
def test_control_ending_during_a_hook_is_not_a_fault(
    owner: InterleavedCoordinator,
    hook: Callable[[control.ControlCoordinator], int],
    end: Callable[[InterleavedCoordinator], object],
) -> None:
    _give_ai_control(owner)
    fault = owner._fault_token
    owner.after_read = lambda: end(owner)

    hook(owner)

    assert not owner._suppress
    assert not owner._emergency
    assert owner._fault_token is fault


def test_hook_during_the_start_of_control_is_not_a_fault(owner: InterleavedCoordinator) -> None:
    # Without a visual indicator, suppression starts together with the "ai" state.
    owner.after_arm = lambda: _mouse(owner)

    owner.begin_call("Click")

    assert owner._suppress
    assert not owner._emergency


@pytest.mark.parametrize("hook", [_mouse, _key], ids=["mouse", "key"])
def test_expired_deadline_still_fails_open(
    owner: InterleavedCoordinator, hook: Callable[[control.ControlCoordinator], int]
) -> None:
    _give_ai_control(owner)
    owner._deadline = time.monotonic() - 0.1

    assert hook(owner) == 0

    assert owner._emergency
    assert not owner._suppress
