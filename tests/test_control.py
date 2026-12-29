"""State and fail-open tests for physical desktop ownership."""

import ctypes
import queue
import threading
import time
from unittest.mock import Mock

import pytest

from windows_mcp.desktop import control


def ready_controller() -> control.ControlCoordinator:
    owner = control.ControlCoordinator()
    with owner._lock:
        owner._set_locked("ready")
    return owner


def test_start_is_ready_without_physical_input(monkeypatch):
    owner = control.ControlCoordinator()
    monkeypatch.setattr(control, "_interactive_desktop", lambda: True)

    def run():
        owner._thread_beat = control.time.monotonic()
        owner._ready.set()
        owner._stop.wait()

    monkeypatch.setattr(owner, "_run", run)
    owner.start()
    try:
        assert owner.status()["state"] == "ready"
        token = owner.begin_call("Wait")
        owner.checkpoint(token)
        owner.end_call(token)
    finally:
        owner.stop()


def test_indicator_ack_precedes_suppression_and_physical_input_wins(monkeypatch):
    owner = ready_controller()
    owner.set_health_probe(lambda: True)
    observed = []
    owner.subscribe(lambda status: observed.append((status["state"], owner._suppress)))
    token = owner.begin_call("Type")
    assert observed == [("ai", False)]
    with pytest.raises(control.ControlBlocked):
        owner.checkpoint(token)

    monkeypatch.setattr(control._user32, "CallNextHookEx", lambda *args: 7)
    event = control._KeyHookData()
    event.vkCode = 0x41
    assert owner._physical_key(0, 0x100, ctypes.addressof(event)) == 7
    owner.arm_visible(token)  # A late visual acknowledgement cannot reclaim the key.
    assert not owner._suppress
    owner._handle(owner._events.get_nowait())
    assert owner.status()["state"] == "user"


def test_indicator_ack_arms_and_capture_pause_releases_physical_input(monkeypatch):
    monkeypatch.setattr(control, "_CAPTURE_PAUSE_WAIT_SECONDS", 0.05)
    owner = ready_controller()
    owner.set_health_probe(lambda: True)
    owner.subscribe(
        lambda status: owner.arm_visible(status["generation"]) if status["state"] == "ai" else None
    )
    token = owner.begin_call("Screenshot")
    owner.checkpoint(token)
    assert owner._suppress

    generation = owner.pause_for_capture()
    assert generation == token
    assert not owner._suppress
    with pytest.raises(control.ControlBlocked):
        owner.checkpoint(token)
    owner.resume_after_capture(generation, restored=True)
    owner.checkpoint(token)
    assert owner._suppress


def test_checkpoint_waits_for_capture_resume_on_same_lease():
    owner = ready_controller()
    owner.set_health_probe(lambda: True)
    owner.subscribe(
        lambda status: owner.arm_visible(status["generation"]) if status["state"] == "ai" else None
    )
    token = owner.begin_call("Type")
    generation = owner.pause_for_capture()
    assert generation == token

    entered = threading.Event()
    finished = threading.Event()
    errors: list[BaseException] = []

    def worker() -> None:
        entered.set()
        try:
            owner.checkpoint(token)
        except BaseException as exc:
            errors.append(exc)
        finally:
            finished.set()

    thread = threading.Thread(target=worker)
    thread.start()
    try:
        assert entered.wait(2)
        assert not finished.wait(0.05)
        owner.resume_after_capture(generation, restored=True)
        assert finished.wait(2)
    finally:
        owner.resume_after_capture(generation, restored=True)
        thread.join(timeout=2)
        owner.end_call(token)

    assert errors == []
    assert owner._suppress


@pytest.mark.parametrize("reason", ["takeover", "restore_failed", "released", "cancelled"])
def test_checkpoint_wakes_and_preempts_on_capture_pause_interruption(monkeypatch, reason):
    owner = ready_controller()
    owner.set_health_probe(lambda: True)
    owner.subscribe(
        lambda status: owner.arm_visible(status["generation"]) if status["state"] == "ai" else None
    )
    token = owner.begin_call("Type")
    generation = owner.pause_for_capture()
    assert generation == token

    entered = threading.Event()
    finished = threading.Event()
    closed = threading.Event()
    errors: list[BaseException] = []

    def worker() -> None:
        marker = control.current_request_closed.set(closed)
        entered.set()
        try:
            owner.checkpoint(token)
        except BaseException as exc:
            errors.append(exc)
        finally:
            control.current_request_closed.reset(marker)
            finished.set()

    thread = threading.Thread(target=worker)
    thread.start()
    try:
        assert entered.wait(2)
        assert not finished.wait(0.05)
        if reason == "takeover":
            monkeypatch.setattr(control._user32, "CallNextHookEx", lambda *args: 0)
            key = control._KeyHookData()
            key.vkCode = 0x41
            owner._physical_key(0, 0x100, ctypes.addressof(key))
        elif reason == "restore_failed":
            owner.resume_after_capture(generation, restored=False)
        elif reason == "released":
            owner.release()
        else:
            closed.set()
        assert finished.wait(2)
    finally:
        owner.resume_after_capture(generation, restored=True)
        thread.join(timeout=2)
        owner.end_call(token)

    assert len(errors) == 1
    assert isinstance(errors[0], control.ControlBlocked)
    assert errors[0].code == "CONTROL_PREEMPTED"


def test_begin_call_waits_for_capture_resume():
    owner = ready_controller()
    owner.set_health_probe(lambda: True)
    owner.subscribe(
        lambda status: owner.arm_visible(status["generation"]) if status["state"] == "ai" else None
    )
    first = owner.begin_call("Click")
    owner.end_call(first)
    generation = owner.pause_for_capture()
    assert generation == first

    entered = threading.Event()
    finished = threading.Event()
    tokens: list[int] = []
    errors: list[BaseException] = []

    def worker() -> None:
        entered.set()
        try:
            tokens.append(owner.begin_call("Type"))
        except BaseException as exc:
            errors.append(exc)
        finally:
            finished.set()

    thread = threading.Thread(target=worker)
    thread.start()
    try:
        assert entered.wait(2)
        assert not finished.wait(0.05)
        owner.resume_after_capture(generation, restored=True)
        assert finished.wait(2)
    finally:
        owner.resume_after_capture(generation, restored=True)
        thread.join(timeout=2)
        for token in tokens:
            owner.end_call(token)

    assert errors == []
    assert tokens == [first]
    assert owner._suppress


@pytest.mark.parametrize("outcome", ["takeover", "restore_failed", "timeout"])
def test_begin_call_fails_closed_when_capture_pause_does_not_rearm(monkeypatch, outcome):
    if outcome == "timeout":
        monkeypatch.setattr(control, "_CAPTURE_PAUSE_WAIT_SECONDS", 0.05)
    owner = ready_controller()
    owner.set_health_probe(lambda: True)
    owner.subscribe(
        lambda status: owner.arm_visible(status["generation"]) if status["state"] == "ai" else None
    )
    first = owner.begin_call("Click")
    owner.end_call(first)
    generation = owner.pause_for_capture()
    assert generation == first

    if outcome == "takeover":
        # Wait briefly in a background thread, then simulate physical input.
        entered = threading.Event()
        finished = threading.Event()
        errors: list[BaseException] = []

        def worker() -> None:
            entered.set()
            try:
                owner.begin_call("Type")
            except BaseException as exc:
                errors.append(exc)
            finally:
                finished.set()

        thread = threading.Thread(target=worker)
        thread.start()
        try:
            assert entered.wait(2)
            assert not finished.wait(0.05)
            owner._last_physical_event = time.monotonic()
            assert finished.wait(2)
        finally:
            owner.resume_after_capture(generation, restored=True)
            thread.join(timeout=2)
        assert len(errors) == 1
        assert isinstance(errors[0], control.ControlBlocked)
        assert errors[0].code == "USER_CONTROL"
        assert owner.status()["state"] == "user"
    elif outcome == "restore_failed":
        entered = threading.Event()
        finished = threading.Event()
        errors: list[BaseException] = []

        def worker() -> None:
            entered.set()
            try:
                owner.begin_call("Type")
            except BaseException as exc:
                errors.append(exc)
            finally:
                finished.set()

        thread = threading.Thread(target=worker)
        thread.start()
        try:
            assert entered.wait(2)
            assert not finished.wait(0.05)
            owner.resume_after_capture(generation, restored=False)
            assert finished.wait(2)
        finally:
            owner.resume_after_capture(generation, restored=True)
            thread.join(timeout=2)
        assert len(errors) == 1
        assert isinstance(errors[0], control.ControlBlocked)
        assert errors[0].code == "CONTROL_UNAVAILABLE"
    else:
        with pytest.raises(control.ControlBlocked) as exc_info:
            owner.begin_call("Type")
        assert exc_info.value.code == "CONTROL_UNAVAILABLE"


def test_capture_restore_failure_never_rearms():
    owner = ready_controller()
    owner.set_health_probe(lambda: True)
    owner.subscribe(
        lambda status: owner.arm_visible(status["generation"]) if status["state"] == "ai" else None
    )
    owner.begin_call("Screenshot")
    generation = owner.pause_for_capture()
    owner.resume_after_capture(generation, restored=False)
    assert owner._emergency and not owner._suppress


def test_capture_with_a_remaining_input_hold_fails_open():
    owner = ready_controller()
    owner.set_health_probe(lambda: True)
    owner.subscribe(
        lambda status: owner.arm_visible(status["generation"]) if status["state"] == "ai" else None
    )
    owner.begin_call("Scroll")
    release = Mock()
    owner.input_ledger.press("key:shift", lambda: None, release, lambda: False)

    generation = owner.pause_for_capture()
    owner.resume_after_capture(generation, restored=True)

    assert owner.status()["state"] == "unavailable"
    assert not owner._suppress
    assert owner.input_ledger.pending() == ()
    release.assert_called_once_with()


def test_stale_capture_generation_never_rearms_after_takeover():
    owner = ready_controller()
    owner.set_health_probe(lambda: True)
    owner.subscribe(
        lambda status: owner.arm_visible(status["generation"]) if status["state"] == "ai" else None
    )
    owner.begin_call("Screenshot")
    generation = owner.pause_for_capture()
    owner._handle(("key",))
    assert owner.status()["state"] == "user"
    owner.resume_after_capture(generation, restored=True)
    assert not owner._suppress


def test_watchdog_does_not_rearm_hidden_indicator(monkeypatch):
    from windows_mcp.desktop.control_worker import refresh_deadline

    owner = ready_controller()
    owner.set_health_probe(lambda: True)
    owner.subscribe(
        lambda status: owner.arm_visible(status["generation"]) if status["state"] == "ai" else None
    )
    owner.begin_call("Screenshot")
    owner.pause_for_capture()
    owner._thread = Mock()
    owner._thread.is_alive.return_value = True
    owner._thread_beat = control.time.monotonic()
    refresh_deadline(owner, control.time.monotonic())
    assert not owner._suppress


@pytest.mark.parametrize("left,right", [(0xA0, 0xA1), (0xA2, 0xA3), (0xA4, 0xA5)])
def test_opposite_modifier_release_does_not_clear_held_key(monkeypatch, left, right):
    clock = [100.0]
    monkeypatch.setattr(control.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(control._user32, "CallNextHookEx", lambda *args: 7)
    owner = ready_controller()
    owner._handle(("key",))

    def send(vk, message):
        data = control._KeyHookData()
        data.vkCode = vk
        return owner._physical_key(0, message, ctypes.addressof(data))

    send(left, 0x100)
    send(right, 0x100)
    send(left, 0x101)  # Releasing one side must not clear the other.
    assert owner._pressed == {right}
    clock[0] = 120.0
    assert owner.status()["state"] == "user"
    send(right, 0x101)
    clock[0] = 130.0
    assert owner.status()["state"] == "ready"


@pytest.mark.parametrize("generic,side", [(0x10, 0xA0), (0x11, 0xA3), (0x12, 0xA4)])
def test_delivered_modifier_lookup_never_iterates_live_hook_set(generic, side):
    class NoIteration(set):
        def __iter__(self):
            raise AssertionError("hook-owned set must not be iterated")

    owner = ready_controller()
    owner._delivered_keys = NoIteration({side})
    assert owner.physical_key_down(generic)
    assert owner.physical_key_down(side)
    assert not owner.physical_key_down(0x41)


def test_start_preserves_cooldown_after_real_physical_input(monkeypatch):
    owner = control.ControlCoordinator()
    monkeypatch.setattr(control, "_interactive_desktop", lambda: True)

    def run():
        owner._thread_beat = control.time.monotonic()
        owner._last_physical_event = control.time.monotonic()
        owner._ready.set()
        owner._stop.wait()

    monkeypatch.setattr(owner, "_run", run)
    owner.start()
    try:
        assert owner.status()["state"] == "user"
        with pytest.raises(control.ControlBlocked, match="USER_CONTROL"):
            owner.begin_call("Wait")
    finally:
        owner.stop()


def test_screen_coordinates_never_trigger_mouse_takeover():
    owner = ready_controller()
    owner.begin_call("Click")
    owner._handle(("point", 100, 100, 0x200))
    owner._handle(("point", 219, 100, 0x200))
    owner._handle(("point", 20000, 100, 0x200))
    assert owner.status()["state"] == "ai"
    assert owner._suppress


def test_raw_mouse_is_per_device_and_relative():
    owner = ready_controller()
    owner.begin_call("Move")
    owner._handle(("raw", 1, 499, 0))
    owner._handle(("raw", 2, 499, 0))
    assert owner.status()["state"] == "ai"
    owner._handle(("raw", 2, 1, 0))
    assert owner.status()["state"] == "user"


def test_raw_device_switch_resets_previous_candidate():
    owner = ready_controller()
    owner.begin_call("Move")
    owner._handle(("raw", 1, 400, 0))
    owner._handle(("raw", 2, 400, 0))
    owner._handle(("raw", 1, 400, 0))
    assert owner.status()["state"] == "ai"
    owner._handle(("raw", 1, 100, 0))
    assert owner.status()["state"] == "user"


def test_user_idle_resumes_at_ten_seconds(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(control.time, "monotonic", lambda: clock[0])
    owner = ready_controller()
    owner._handle(("key",))
    assert owner.status()["state"] == "user"
    clock[0] = 109.999
    assert owner.status()["state"] == "user"
    owner._handle(("key",))
    clock[0] = 119.998
    assert owner.status()["state"] == "user"
    clock[0] = 119.999
    assert owner.status()["state"] == "ready"


def test_user_idle_waits_until_held_mouse_is_released(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(control.time, "monotonic", lambda: clock[0])
    owner = ready_controller()
    owner._handle(("key",))
    owner._mouse_down.add(1)
    clock[0] = 111.0
    assert owner.status()["state"] == "user"
    owner._mouse_down.clear()
    owner._handle(("point", 10, 10, 0x202))
    clock[0] = 120.999
    assert owner.status()["state"] == "user"
    clock[0] = 121.0
    assert owner.status()["state"] == "ready"


def test_user_idle_counts_physical_up_before_queue_consumption(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(control.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(control._user32, "CallNextHookEx", lambda *args: 7)
    owner = ready_controller()
    owner._handle(("key",))
    owner._pressed.add(0x41)
    clock[0] = 111.0
    event = control._KeyHookData()
    event.vkCode = 0x41
    assert owner._physical_key(0, 0x101, ctypes.addressof(event)) == 7
    # The event remains queued, but the hook timestamp already blocks resume.
    assert owner.status()["state"] == "user"
    clock[0] = 120.999
    assert owner.status()["state"] == "user"
    clock[0] = 121.0
    assert owner.status()["state"] == "ready"


def test_small_movement_does_not_change_owner_while_button_held(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(control.time, "monotonic", lambda: clock[0])
    owner = ready_controller()
    owner.begin_call("Click")
    owner._handle(("point", 10, 10, 0x200))
    owner._mouse_down.add(1)
    clock[0] = 101.0
    assert owner.status()["state"] == "ai"
    owner._mouse_down.clear()
    assert owner.status()["state"] == "ai"


def test_small_movement_preserves_current_call(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(control.time, "monotonic", lambda: clock[0])
    owner = ready_controller()
    token = owner.begin_call("Type")
    owner._handle(("point", 10, 10, 0x200))
    owner.checkpoint(token)
    owner.end_call(token)
    clock[0] = 100.501
    assert owner.status()["state"] == "ai"
    owner.checkpoint(token)


@pytest.mark.parametrize("press_order", [(0x11, 0x12, 0x10, 0x08), (0x10, 0x12, 0x11, 0x08)])
def test_hotkey_fast_path_releases_before_coordinator_and_quarantines_up(monkeypatch, press_order):
    owner = ready_controller()
    owner.begin_call("Type")
    owner._deadline = control.time.monotonic() + 1
    monkeypatch.setattr(control._user32, "CallNextHookEx", lambda *args: 7)

    def send(vk, message):
        data = control._KeyHookData()
        data.vkCode = vk
        return owner._physical_key(0, message, ctypes.addressof(data))

    for vk in press_order:
        assert send(vk, 0x100) == 1
    assert not owner._suppress
    assert owner._fast_takeover
    assert send(0x08, 0x100) == 1  # Repeated Backspace is still swallowed.
    for vk in (0x08, 0x10, 0x12, 0x11):
        assert send(vk, 0x101) == 1
    assert not owner._quarantine
    owner._handle(("hotkey",))
    assert owner.status()["state"] == "user"
    assert send(0x41, 0x100) == 7


def test_backspace_repeat_after_modifiers_does_not_trigger_hotkey(monkeypatch):
    owner = ready_controller()
    owner.begin_call("Type")
    monkeypatch.setattr(control._user32, "CallNextHookEx", lambda *args: 7)

    def down(vk):
        data = control._KeyHookData()
        data.vkCode = vk
        return owner._physical_key(0, 0x100, ctypes.addressof(data))

    for vk in (0x08, 0x11, 0x12, 0x10, 0x08):
        assert down(vk) == 1
    assert not owner._fast_takeover
    assert owner._suppress


def test_injected_key_passes_and_queue_full_fails_open(monkeypatch):
    owner = ready_controller()
    owner.begin_call("Type")
    monkeypatch.setattr(control._user32, "CallNextHookEx", lambda *args: 7)
    injected = control._KeyHookData()
    injected.vkCode = 0x41
    injected.flags = 0x10
    assert owner._physical_key(0, 0x100, ctypes.addressof(injected)) == 7
    owner._events = queue.Queue(maxsize=1)
    owner._queue(("first",))
    owner._queue(("overflow",))
    assert owner._emergency and not owner._suppress
    assert owner._physical_key(-1, 0x100, ctypes.addressof(injected)) == 7


def test_physical_move_does_not_pause_ai_before_or_after_queue_processing(monkeypatch):
    owner = ready_controller()
    token = owner.begin_call("Move")
    monkeypatch.setattr(control._user32, "CallNextHookEx", lambda *args: 7)
    data = control._MouseHookData()
    data.pt.x, data.pt.y = 10, 20
    assert owner._physical_mouse(0, 0x200, ctypes.addressof(data)) == 1
    owner.checkpoint(token)
    owner._handle(owner._events.get_nowait())
    assert owner.status()["state"] == "ai"
    owner.checkpoint(token)


def test_swallowed_physical_down_does_not_skip_ai_release(monkeypatch):
    owner = ready_controller()
    owner.begin_call("Drag")
    monkeypatch.setattr(control._user32, "CallNextHookEx", lambda *args: 7)
    data = control._MouseHookData()
    assert owner._physical_mouse(0, 0x201, ctypes.addressof(data)) == 1
    assert not owner.physical_mouse_down("left")
    owner._handle(("hotkey",))
    # Zero means downstream hooks allowed the event to reach the application.
    monkeypatch.setattr(control._user32, "CallNextHookEx", lambda *args: 0)
    assert owner._physical_mouse(0, 0x201, ctypes.addressof(data)) == 0
    assert owner.physical_mouse_down("left")
    assert owner._physical_mouse(0, 0x202, ctypes.addressof(data)) == 0
    assert not owner.physical_mouse_down("left")


def test_fail_open_updates_status_and_notifies_without_input_thread():
    owner = ready_controller()
    owner.begin_call("Type")
    events = []
    owner.subscribe(events.append)
    owner._fail_open()
    assert owner.status()["state"] == "unavailable"
    assert events[-1]["state"] == "unavailable"


def test_stop_rejects_still_running_hook_thread():
    owner = ready_controller()
    owner._thread = Mock()
    owner._thread.is_alive.return_value = True
    owner._watchdog = None
    with pytest.raises(RuntimeError, match="did not stop cleanly"):
        owner.stop()
    with pytest.raises(RuntimeError, match="has not stopped"):
        owner.start()


def test_watchdog_cannot_refresh_if_coordinator_lock_is_held(monkeypatch):
    from windows_mcp.desktop.control_worker import refresh_deadline

    owner = ready_controller()
    owner.begin_call("Type")
    owner._thread = Mock()
    owner._thread.is_alive.return_value = True
    owner._thread_beat = control.time.monotonic()
    owner._lock.acquire()
    try:
        refresh_deadline(owner, control.time.monotonic())
    finally:
        owner._lock.release()
    assert owner._emergency and not owner._suppress
