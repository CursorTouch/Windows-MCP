"""Visual acknowledgement races at consent, retry, and screenshot restore."""

import ctypes
from types import SimpleNamespace

import pytest
from fastmcp import Client, FastMCP

from windows_mcp.desktop import control
from windows_mcp.desktop.control_ledger import InputUnavailable
from windows_mcp.tools.control_notifications import ControlNotifier, ControlToolGate


@pytest.fixture
def clock(monkeypatch):
    # Keep asyncio's own monotonic clock running during the FastMCP test.
    timer = SimpleNamespace(now=100.0)
    timer.monotonic = lambda: timer.now
    monkeypatch.setattr(control, "time", timer)
    monkeypatch.setattr(control.control_hooks, "time", timer)
    monkeypatch.setattr(control._user32, "CallNextHookEx", lambda *args: 0)
    return timer


@pytest.fixture
def owner(clock):
    controller = control.ControlCoordinator()
    controller.set_health_probe(lambda: True)
    with controller._lock:
        controller._set_locked("ready")
    return controller


def _move(owner, x=1):
    # Stamp and queue a real displacement without running the worker yet.
    data = control._MouseHookData()
    data.pt.x = x
    owner._physical_mouse(0, 0x200, ctypes.addressof(data))


def _assert_preempted(owner, token):
    with pytest.raises(control.ControlBlocked, match="CONTROL_PREEMPTED") as exc:
        owner.checkpoint(token)
    assert exc.value.status["executed_steps"] == 0
    assert not owner._suppress and not owner._visual_armed


def test_motion_during_allow_grace_does_not_prevent_visual_ack(owner, clock):
    assert owner.open_consent()
    owner.close_consent("allow")
    token = owner.begin_call("Shortcut")
    try:
        clock.now += 0.25
        _move(owner)
        owner.arm_visible(token)
        owner.checkpoint(token)
        assert owner._visual_armed and owner._suppress
    finally:
        owner.end_call(token)


@pytest.mark.parametrize("answer", ["allow", "timeout"])
def test_queued_motion_at_input_floor_preempts_and_notifies_before_retry(owner, clock, answer):
    assert owner.open_consent()
    owner.close_consent(answer)
    states = []
    owner.subscribe(lambda status: states.append(status["state"]))
    token = owner.begin_call("Click")
    try:
        if answer == "allow":
            clock.now += control._CONSENT_GRACE_SECONDS
        _move(owner)
        owner.arm_visible(token)
        _assert_preempted(owner, token)
    finally:
        owner.end_call(token)

    # No intervening status() or worker tick to process the queued event.
    with pytest.raises(control.ControlBlocked, match="USER_CONTROL") as exc:
        owner.begin_call("Click")
    assert exc.value.status["state"] == "user"
    assert states == ["ai", "user"]
    assert not owner.would_ask()


def test_transient_held_button_requires_fresh_ack_on_retry(owner):
    assert owner.open_consent()
    owner.close_consent("allow")
    acknowledgements = []

    def acknowledge(status):
        if status["state"] == "ai" and owner.visible_ack_required():
            acknowledgements.append(status["generation"])
            owner.arm_visible(status["generation"])

    data = control._MouseHookData()
    token = owner.begin_call("Click")
    try:
        owner._physical_mouse(0, 0x201, ctypes.addressof(data))
        owner.arm_visible(token)
        _assert_preempted(owner, token)
        owner._physical_mouse(0, 0x202, ctypes.addressof(data))
    finally:
        owner.end_call(token)

    owner.subscribe(acknowledge)
    retry = owner.begin_call("Click")
    try:
        assert acknowledgements == [retry]
        owner.checkpoint(retry)
    finally:
        owner.end_call(retry)


def test_hotkey_during_allow_grace_prevents_visual_ack(owner):
    assert owner.open_consent()
    owner.close_consent("allow")
    token = owner.begin_call("Shortcut")
    try:
        owner._fast_takeover = True
        owner.arm_visible(token)
        _assert_preempted(owner, token)
    finally:
        owner.end_call(token)


@pytest.mark.parametrize("event", ["key", "fail_open"])
def test_visual_ack_rolls_back_if_interrupted_during_enable(owner, monkeypatch, event):
    assert owner.open_consent()
    owner.close_consent("allow")
    token = owner.begin_call("Click")
    enable = owner.input_ledger.enable

    def interrupted_enable():
        enable()
        if event == "key":
            data = control._KeyHookData()
            data.vkCode = 0x41
            owner._physical_key(0, 0x100, ctypes.addressof(data))
        else:
            owner._fail_open()

    monkeypatch.setattr(owner.input_ledger, "enable", interrupted_enable)
    try:
        owner.arm_visible(token)
        _assert_preempted(owner, token)
        with pytest.raises(InputUnavailable):
            owner.input_ledger.press(
                "test", lambda: pytest.fail("late down"), lambda: None, lambda: False
            )
    finally:
        owner.end_call(token)


def test_capture_restore_distinguishes_grace_motion_from_takeover(owner, clock):
    assert owner.open_consent()
    owner.close_consent("allow")
    token = owner.begin_call("Click")
    try:
        owner.arm_visible(token)
        assert owner.pause_for_capture() == token
        clock.now += 0.25
        _move(owner)
        owner.resume_after_capture(token, restored=True)
        owner.checkpoint(token)
        assert owner.pause_for_capture() == token
        clock.now += control._CONSENT_GRACE_SECONDS
        _move(owner, x=2)
        owner.resume_after_capture(token, restored=True)
        _assert_preempted(owner, token)
    finally:
        owner.end_call(token)


@pytest.mark.asyncio
async def test_gate_runs_consecutive_calls_after_motion_during_allow_ack(owner, clock):
    asked, effects = [], []

    def acknowledge(status):
        if status["state"] == "ai" and owner.visible_ack_required():
            clock.now += 0.25
            _move(owner)
            owner.arm_visible(status["generation"])

    owner.subscribe(acknowledge)
    mcp = FastMCP("consent")
    mcp.add_middleware(
        ControlToolGate(
            owner, ControlNotifier(owner), ask_consent=lambda s: asked.append(s) or "allow"
        )
    )

    @mcp.tool(name="Click")
    def click():
        effects.append("clicked")

    async with Client(mcp) as client:
        await client.call_tool("Click")
        await client.call_tool("Click")
    assert asked == [owner.consent_countdown_seconds]
    assert effects == ["clicked", "clicked"]


def test_motion_during_first_ledger_enable_is_not_the_visual_baseline(owner, monkeypatch):
    enable = owner.input_ledger.enable

    def interrupted_enable():
        enable()
        if owner._state == "ready":
            _move(owner)

    monkeypatch.setattr(owner.input_ledger, "enable", interrupted_enable)
    token = owner.begin_call("Click")
    try:
        owner.arm_visible(token)
        _assert_preempted(owner, token)
    finally:
        owner.end_call(token)
    assert owner.status()["state"] == "user"


def test_fail_open_before_first_enable_does_not_reopen_ledger(owner, monkeypatch):
    enable = owner.input_ledger.enable

    def interrupted_enable():
        owner._fail_open()
        enable()

    monkeypatch.setattr(owner.input_ledger, "enable", interrupted_enable)
    with pytest.raises(control.ControlBlocked, match="CONTROL_UNAVAILABLE"):
        owner.begin_call("Click")
    assert owner.input_ledger._blocked
    assert not owner._suppress


@pytest.mark.parametrize("device", ["keyboard", "mouse"])
def test_reentrant_release_during_forwarded_down_allows_next_call(owner, monkeypatch, device):
    assert owner.open_consent()
    owner.close_consent("allow")
    if device == "keyboard":
        data = control._KeyHookData()
        data.vkCode = 0x87  # F24
        hook, down, up = owner._physical_key, 0x100, 0x101
    else:
        data = control._MouseHookData()
        hook, down, up = owner._physical_mouse, 0x201, 0x202

    def forward(handle, code, message, pointer):
        # Windows can dispatch the release while a downstream hook handles the press.
        if message == down:
            assert hook(code, up, pointer) == 0
        return 0

    monkeypatch.setattr(control._user32, "CallNextHookEx", forward)
    assert hook(0, down, ctypes.addressof(data)) == 0
    assert not owner._pressed and not owner._mouse_down
    token = owner.begin_call("Click")
    try:
        owner.arm_visible(token)
        owner.checkpoint(token)
        assert not owner._delivered_keys and not owner._delivered_mouse
    finally:
        owner.end_call(token)


@pytest.mark.parametrize("device", ["keyboard", "mouse"])
def test_wait_for_forwarded_release_before_suppressing(owner, monkeypatch, device):
    assert owner.open_consent()
    owner.close_consent("allow")
    token = owner.begin_call("Click")
    try:
        if device == "keyboard":
            data = control._KeyHookData()
            data.vkCode = 0x41
            hook, down, up = owner._physical_key, 0x100, 0x101
        else:
            data = control._MouseHookData()
            hook, down, up = owner._physical_mouse, 0x201, 0x202
        hook(0, down, ctypes.addressof(data))
        # The hook has cleared the held set but has not forwarded the up yet.
        monkeypatch.setattr(owner, "_queue", lambda event: owner.arm_visible(token))
        assert hook(0, up, ctypes.addressof(data)) == 0
        _assert_preempted(owner, token)
        owner.arm_visible(token)
        owner.checkpoint(token)
    finally:
        owner.end_call(token)


@pytest.mark.parametrize("device", ["keyboard", "mouse"])
def test_release_of_delivered_down_passes_during_suppression_publish(owner, monkeypatch, device):
    assert owner.open_consent()
    owner.close_consent("allow")
    token = owner.begin_call("Click")
    if device == "keyboard":
        data = control._KeyHookData()
        data.vkCode = 0x41
        hook, down, up = owner._physical_key, 0x100, 0x101
    else:
        data = control._MouseHookData()
        hook, down, up = owner._physical_mouse, 0x201, 0x202
    enable = owner.input_ledger.enable
    blocked = owner._arming_blocked_locked
    results = []

    def enable_with_down():
        enable()
        results.append(hook(0, down, ctypes.addressof(data)))

    def check_with_up():
        # The up arrives after publication but before the rollback check.
        if owner._suppress:
            results.append(hook(0, up, ctypes.addressof(data)))
        return blocked()

    try:
        with monkeypatch.context() as patch:
            patch.setattr(owner.input_ledger, "enable", enable_with_down)
            patch.setattr(owner, "_arming_blocked_locked", check_with_up)
            owner.arm_visible(token)
        assert results == [0, 0]
        assert not owner._delivered_keys and not owner._delivered_mouse
        if not owner._visual_armed:
            owner.arm_visible(token)
        owner.checkpoint(token)
    finally:
        owner.end_call(token)


def test_chord_forwards_release_of_modifier_delivered_before_suppression(owner, monkeypatch):
    assert owner.open_consent()
    owner.close_consent("allow")
    token = owner.begin_call("Click")
    enable = owner.input_ledger.enable
    blocked = owner._arming_blocked_locked
    events = []

    def send(vk, message):
        data = control._KeyHookData()
        data.vkCode = vk
        events.append(owner._physical_key(0, message, ctypes.addressof(data)))

    def enable_with_ctrl():
        enable()
        send(0x11, 0x100)

    def complete_chord():
        if owner._suppress:
            for vk in (0x12, 0x10, 0x08):
                send(vk, 0x100)
            for vk in (0x08, 0x10, 0x12, 0x11):
                send(vk, 0x101)
        return blocked()

    try:
        monkeypatch.setattr(owner.input_ledger, "enable", enable_with_ctrl)
        monkeypatch.setattr(owner, "_arming_blocked_locked", complete_chord)
        owner.arm_visible(token)
        assert events == [0, 1, 1, 1, 1, 1, 1, 0]
        assert not owner._delivered_keys and not owner._quarantine
        assert owner._fast_takeover
        _assert_preempted(owner, token)
        owner._handle(("hotkey",))
        assert owner.status()["state"] == "user"
    finally:
        owner.end_call(token)
