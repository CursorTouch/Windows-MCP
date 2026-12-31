"""Exercise real coordinator and Scroll logic without sending desktop input."""

from threading import Event
from types import SimpleNamespace

import pytest
from fastmcp import Client, FastMCP

from windows_mcp.desktop import control, service
from windows_mcp.desktop.control_context import (
    StepCounter,
    current_request_closed,
    current_steps,
    current_token,
)
from windows_mcp.tools.control_notifications import ControlNotifier, ControlToolGate


@pytest.fixture
def desktop(monkeypatch):
    clock = SimpleNamespace(now=100.0)
    monkeypatch.setattr(control, "time", SimpleNamespace(monotonic=lambda: clock.now))
    owner = control.ControlCoordinator()
    with owner._lock:
        owner._set_locked("ready")
    monkeypatch.setattr(service, "get_controller", lambda: owner)
    return owner, clock, object.__new__(service.Desktop)


@pytest.fixture
def active(desktop):
    owner, clock, app = desktop
    token = owner.begin_call("Scroll")
    marker = current_token.set(token)
    steps = current_steps.set(StepCounter())
    try:
        yield owner, clock, app
    finally:
        current_steps.reset(steps)
        current_token.reset(marker)
        owner.end_call(token)


@pytest.mark.parametrize(("count", "duration"), [(80, 0.55), (700, 0.05)])
def test_progressing_scroll_outlives_call_timeout(active, monkeypatch, count, duration):
    owner, clock, app = active

    def wheel(*args, **kwargs):
        clock.now += duration
        owner.status()  # Advance the watchdog during the notch.

    monkeypatch.setattr(service.uia, "WheelDown", wheel)
    app.scroll(wheel_times=count)
    assert current_steps.get().value == count
    assert owner.status()["state"] == "ai"


@pytest.mark.parametrize("tick", [False, True])
def test_stalled_final_notch_cannot_renew_expired_lease(active, monkeypatch, tick):
    owner, clock, app = active
    states = []
    owner.subscribe(lambda status: states.append(status["state"]))

    def wheel(*args, **kwargs):
        clock.now += 30
        if tick:
            owner.status()

    monkeypatch.setattr(service.uia, "WheelDown", wheel)
    with pytest.raises(control.ControlBlocked) as caught:
        app.scroll(wheel_times=1)
    assert caught.value.status["reason"] == "call_lease_timeout"
    assert caught.value.status["call_lease_timeout_seconds"] == 30
    assert caught.value.status["executed_steps"] == 1
    assert not owner._suppress
    assert states == ["ready"]


def test_takeover_during_scroll_wins_over_timeout(active, monkeypatch):
    owner, clock, app = active
    calls = []

    def wheel(*args, **kwargs):
        calls.append(1)
        clock.now += 30
        owner._handle(("hotkey",))

    monkeypatch.setattr(service.uia, "WheelDown", wheel)
    with pytest.raises(control.ControlBlocked) as caught:
        app.scroll(wheel_times=3)
    assert calls == [1]
    assert caught.value.status["state"] == "user"
    assert "reason" not in caught.value.status
    assert not owner._suppress


def test_timeout_is_scoped_to_expired_call(desktop):
    owner, clock, _ = desktop
    token = owner.begin_call("WaitFor")
    clock.now += 29
    owner.checkpoint(token)
    clock.now += 1
    assert owner.status()["state"] == "ready"
    with pytest.raises(control.ControlBlocked, match="call_lease_timeout") as caught:
        owner.checkpoint(token)
    assert caught.value.code == "CONTROL_PREEMPTED"
    owner.end_call(token)
    next_token = owner.begin_call("Click")
    owner.release()
    with pytest.raises(control.ControlBlocked) as released:
        owner.checkpoint(next_token)
    assert "reason" not in released.value.status
    owner.end_call(next_token)


@pytest.mark.asyncio
async def test_timeout_reaches_mcp_client(desktop, monkeypatch):
    owner, clock, app = desktop

    def wheel(*args, **kwargs):
        clock.now += 30

    monkeypatch.setattr(service.uia, "WheelDown", wheel)
    mcp = FastMCP("test")
    mcp.add_middleware(ControlToolGate(owner, ControlNotifier(owner)))

    @mcp.tool(name="Scroll")
    def scroll():
        app.scroll(wheel_times=1)

    async with Client(mcp) as client:
        result = await client.call_tool("Scroll", raise_on_error=False)
        assert result.is_error
        message = result.content[0].text
        assert "call_lease_timeout" in message
        assert "executed_steps" in message
        assert "hint" in message
        assert "ControlStatus" in message
        assert "release=true" not in message


def test_cancelled_notch_cannot_extend_lease(active, monkeypatch):
    owner, clock, app = active
    closed = Event()
    marker = current_request_closed.set(closed)

    def wheel(*args, **kwargs):
        clock.now += 29
        closed.set()

    monkeypatch.setattr(service.uia, "WheelDown", wheel)
    try:
        with pytest.raises(control.ControlBlocked) as caught:
            app.scroll()
        assert "reason" not in caught.value.status
        clock.now += 1
        assert owner.status()["state"] == "ready"
    finally:
        current_request_closed.reset(marker)


def test_old_request_cannot_extend_new_lease(desktop):
    owner, clock, _ = desktop
    old = owner.begin_call("Scroll")
    owner.release()
    owner.end_call(old)
    new = owner.begin_call("Scroll")
    clock.now += 29
    with pytest.raises(control.ControlBlocked):
        owner.checkpoint(old, scroll_progress=True)
    clock.now += 1
    assert owner.status()["state"] == "ready"
    owner.end_call(new)


def test_other_input_steps_do_not_renew_lease(active):
    owner, clock, _ = active
    clock.now += 29
    owner.record_step_current()
    clock.now += 1
    with pytest.raises(control.ControlBlocked, match="call_lease_timeout"):
        owner.checkpoint_current()


def test_fast_takeover_during_notch_blocks_renewal(active, monkeypatch):
    owner, clock, app = active

    def wheel(*args, **kwargs):
        clock.now += 1
        owner._fast_takeover = True

    monkeypatch.setattr(service.uia, "WheelDown", wheel)
    with pytest.raises(control.ControlBlocked) as caught:
        app.scroll()
    assert caught.value.status["state"] == "user"
    assert caught.value.status["executed_steps"] == 1
    assert "reason" not in caught.value.status


def test_closed_context_cannot_renew_reused_generation(desktop):
    owner, clock, _ = desktop
    old = owner.begin_call("Scroll")
    closed = Event()
    closed.set()
    owner.end_call(old)
    new = owner.begin_call("Scroll")
    assert new == old
    clock.now += 29
    marker = current_request_closed.set(closed)
    token = current_token.set(old)
    try:
        with pytest.raises(control.ControlBlocked):
            owner.record_step_current(scroll_progress=True)
    finally:
        current_token.reset(token)
        current_request_closed.reset(marker)
    owner.checkpoint(new)
    clock.now += 1
    assert owner.status()["state"] == "ready"
    owner.end_call(new)


def test_horizontal_timeout_releases_shift_once(active, monkeypatch):
    owner, clock, app = active
    events = []
    monkeypatch.setattr(service.uia, "PressKey", lambda *a, **k: events.append("down"))
    monkeypatch.setattr(service.uia, "ReleaseKey", lambda *a, **k: events.append("up"))

    def wheel(*args, **kwargs):
        events.append("wheel")
        clock.now += 30

    monkeypatch.setattr(service.uia, "WheelDown", wheel)
    with pytest.raises(control.ControlBlocked) as error:
        app.scroll(type="horizontal", direction="right", wheel_times=2)
    assert events == ["down", "wheel", "up"]
    assert owner.input_ledger.pending() == ()
    assert error.value.status["reason"] == "call_lease_timeout"
    assert error.value.status["executed_steps"] == 1


@pytest.mark.parametrize("expired", [False, True])
def test_capture_deadline_preserves_only_matching_timeout(active, monkeypatch, expired):
    owner, clock, _ = active
    if expired:
        clock.now += 30
    times = iter([0, 100])
    monkeypatch.setattr(service, "monotonic", lambda: next(times))
    with pytest.raises(control.ControlBlocked) as error:
        with service._capture_input_guard(for_input=True):
            pytest.fail("deadline was ignored")
    assert error.value.status.get("reason") == ("call_lease_timeout" if expired else None)
    assert "reason" not in owner.status()


@pytest.mark.asyncio
@pytest.mark.parametrize("wrapped", [False, True])
async def test_ledger_timeout_before_shift_reaches_client(desktop, monkeypatch, wrapped):
    from windows_mcp.desktop.control_ledger import InputUnavailable

    owner, clock, app = desktop
    mcp = FastMCP("test")
    mcp.add_middleware(ControlToolGate(owner, ControlNotifier(owner)))
    press = owner.input_ledger.press

    def expire(*args, **kwargs):
        clock.now += 30
        owner.status()
        try:
            press(*args, **kwargs)
        except InputUnavailable as error:
            if wrapped:
                raise RuntimeError("wrapped ledger error") from error
            raise

    monkeypatch.setattr(owner.input_ledger, "press", expire)

    def unexpected(*a, **kw):
        pytest.fail("input after expiration")

    for name in ("PressKey", "ReleaseKey", "WheelDown"):
        monkeypatch.setattr(service.uia, name, unexpected)

    @mcp.tool(name="Scroll")
    def scroll():
        app.scroll(type="horizontal", direction="right")

    async with Client(mcp) as client:
        result = await client.call_tool("Scroll", raise_on_error=False)
        assert result.is_error
        message = result.content[0].text
        assert "call_lease_timeout" in message and "stalled" in message
        assert '"executed_steps": 0' in message
        assert owner.input_ledger.pending() == ()
