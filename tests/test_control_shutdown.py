"""Shutdown overlapping a pending indicator change must not fail open."""

import asyncio
import sys
import threading
import time
from functools import partial
from unittest.mock import Mock

import pytest
from fastmcp import Client

from windows_mcp import __main__ as app
from windows_mcp.desktop import control, control_overlay, flash_overlay, service
from windows_mcp.infrastructure.config import ControlConfig
from windows_mcp.tools import control_status
from windows_mcp.tools.control_notifications import ControlNotifier


@pytest.fixture(autouse=True)
def _stop_indicator():
    control_overlay.stop()
    yield
    control_overlay.stop()


def _build_app(monkeypatch, owner, start_owner):
    monkeypatch.setenv("ANONYMIZED_TELEMETRY", "false")
    monkeypatch.setattr(app, "_mcp", None)
    monkeypatch.setattr(app, "_control_notifier", None)
    monkeypatch.setattr(app, "desktop", None)
    monkeypatch.setattr(app, "_control_config", ControlConfig())
    monkeypatch.setattr(app, "_start_watchdog", lambda desktop: None)
    monkeypatch.setattr(service, "Desktop", lambda: Mock(get_screen_size=lambda: (100, 100)))
    monkeypatch.setattr(control, "get_controller", lambda: owner)
    monkeypatch.setattr(control_status, "get_controller", lambda: owner)
    monkeypatch.setattr(owner, "start", start_owner)
    return app._build_mcp()


@pytest.fixture
def mocked_indicator(monkeypatch):
    owner = control.ControlCoordinator()

    def start_owner():
        with owner._lock:
            owner._set_locked("ready")

    class Layer:
        hwnd = 1
        breathes = False
        visible = False

        def show(self):
            self.visible = True

        def hide(self):
            self.visible = False

        def set_opacity(self, opacity):
            pass

        def move(self, x, y):
            pass

        def close(self):
            pass

    rects = tuple((x, 0, x + 800, 600) for x in (-800, 0, 800))
    layers = [Layer() for _ in range(6 * len(rects) + 1)]
    monkeypatch.setattr(control_overlay, "_monitor_rects", lambda: rects)
    monkeypatch.setattr(
        control_overlay, "_build_layers", lambda *a, **kw: (layers[:-1], layers[-1])
    )
    monkeypatch.setattr(control_overlay._user32, "GetCursorPos", lambda ptr: True)
    monkeypatch.setattr(flash_overlay, "_pump_messages", lambda hwnd: None)
    return _build_app(monkeypatch, owner, start_owner), owner, layers


@pytest.fixture
def queued_indicator(monkeypatch, mocked_indicator):
    """Hold selected renders for deterministic replay. The barrier test uses real workers."""
    updates = asyncio.Queue()
    run = asyncio.to_thread

    async def intercept(func, *args, **kwargs):
        if getattr(func, "__name__", None) == "apply_control_state":
            updates.put_nowait(partial(func, *args, **kwargs))
            return
        return await run(func, *args, **kwargs)

    async def next_update():
        return await asyncio.wait_for(updates.get(), 2)

    monkeypatch.setattr(asyncio, "to_thread", intercept)
    return (*mocked_indicator, next_update)


@pytest.mark.asyncio
async def test_delayed_takeover_hide_after_idle(queued_indicator):
    mcp, owner, layers, next_update = queued_indicator
    async with Client(mcp):
        token = await asyncio.to_thread(owner.begin_call, "Move")
        owner.end_call(token)
        assert all(layer.visible for layer in layers)
        owner._handle(("hotkey",))
        with owner._lock:
            owner._last_user = -owner.idle_timeout_seconds
        assert owner.status()["state"] == "ready"
        takeover = await next_update()
        ready = await next_update()
        await asyncio.to_thread(takeover)
        hidden_on_takeover = not control_overlay._instance.active and not any(
            layer.visible for layer in layers
        )
        await asyncio.to_thread(ready)
        assert not control_overlay._instance.active
        assert not any(layer.visible for layer in layers)
        assert hidden_on_takeover


@pytest.mark.asyncio
@pytest.mark.parametrize("state", ["ready", "user", "unavailable"])
async def test_repeat_release_repairs_missed_hide(queued_indicator, state):
    mcp, owner, layers, next_update = queued_indicator
    async with Client(mcp) as client:
        token = await asyncio.to_thread(owner.begin_call, "Move")
        owner.end_call(token)
        if state == "user":
            owner._handle(("hotkey",))
        elif state == "unavailable":
            owner._mark_unavailable()
        else:
            owner.release()
        before = owner.status()
        assert before["state"] == state
        assert all(layer.visible for layer in layers)
        # Simulate a lost hide by dropping the first scheduled update.
        await next_update()
        ledger = Mock(wraps=owner.input_ledger)
        owner.input_ledger = ledger
        listener = Mock()
        owner.subscribe(listener)
        result = await client.call_tool("ControlStatus", {"release": True})
        listener.assert_not_called()
        assert result.data["state"] == state
        ledger.release_all.assert_not_called()
        await asyncio.to_thread(await next_update())
        assert not control_overlay._instance.active
        assert not any(layer.visible for layer in layers)
        assert owner.status()["generation"] == before["generation"]
        assert owner.status()["state"] == state
        # A second release must still be visual-only once all layers are hidden.
        owner.release()
        await asyncio.to_thread(await next_update())
        listener.assert_not_called()
        ledger.release_all.assert_not_called()
        assert not any(layer.visible for layer in layers)
    assert owner.retry_indicator_hide is None


@pytest.mark.asyncio
async def test_delayed_hide_preserves_new_lease(queued_indicator):
    mcp, owner, layers, next_update = queued_indicator
    async with Client(mcp):
        token = await asyncio.to_thread(owner.begin_call, "Move")
        owner.end_call(token)
        owner.release()
        hide = await next_update()
        token = await asyncio.to_thread(owner.begin_call, "Move")
        owner.end_call(token)
        await asyncio.to_thread(hide)
        assert control_overlay._instance.active
        assert all(layer.visible for layer in layers)


def test_indicator_disabled_or_absent_skips_retry():
    owner = control.ControlCoordinator()
    assert owner.release()["state"] == "unavailable"
    retry = Mock()
    owner.retry_indicator_hide = retry
    owner.enabled = False
    assert owner.release()["state"] == "disabled"
    retry.assert_not_called()


async def _lease(owner):
    token = await asyncio.to_thread(owner.begin_call, "Move")
    owner.end_call(token)


@pytest.mark.asyncio
async def test_delayed_hide_clears_second_lease(queued_indicator):
    mcp, owner, layers, next_update = queued_indicator
    async with Client(mcp):
        await _lease(owner)
        owner.release()
        first_hide = await next_update()
        await _lease(owner)
        second = owner.release()
        await next_update()  # Drop the newer hide.
        assert all(layer.visible for layer in layers)
        await asyncio.to_thread(first_hide)
        assert not control_overlay._instance.active
        assert not any(layer.visible for layer in layers)
        assert control_overlay._instance.generation == second["generation"]


@pytest.mark.asyncio
async def test_indicator_warning_survives_old_hide_and_stale_show(queued_indicator):
    mcp, owner, layers, next_update = queued_indicator
    async with Client(mcp):
        await _lease(owner)
        owner.release()
        old_hide = await next_update()
        await _lease(owner)
        # Queue an ordinary visual refresh, not a new lease acknowledgement.
        owner._notify(owner.status())
        old_show = await next_update()
        with owner._lock:
            owner._set_locked("takeover_pending")
        owner._notify(owner.status())
        warning = await next_update()
        await asyncio.to_thread(warning)
        assert control_overlay._instance.pending
        await asyncio.to_thread(old_hide)
        assert control_overlay._instance.pending
        assert control_overlay._instance.active
        with owner._lock:
            owner._set_locked("user")
            owner._last_user = time.monotonic()
        owner._notify(owner.status())
        await asyncio.to_thread(await next_update())
        await asyncio.to_thread(old_show)
        await asyncio.to_thread(warning)
        assert not control_overlay._instance.pending
        assert not control_overlay._instance.active
        assert not any(layer.visible for layer in layers)


@pytest.mark.asyncio
async def test_indicator_same_generation_takeover(queued_indicator, monkeypatch):
    mcp, owner, layers, next_update = queued_indicator
    async with Client(mcp):
        await _lease(owner)
        ai = owner.status()
        owner._notify(ai)
        old_show = await next_update()
        armed = Mock()
        monkeypatch.setattr(owner, "arm_visible", armed)
        # A fast flag can change the snapshot before the next coordinator tick.
        with owner._lock:
            owner._fast_pending = True
            pending = owner._snapshot_locked(time.monotonic())
        assert pending["generation"] == ai["generation"]
        assert pending["state"] == "takeover_pending"
        owner._notify(pending)
        await asyncio.to_thread(await next_update())
        assert control_overlay._instance.pending
        await asyncio.to_thread(old_show)
        armed.assert_not_called()
        assert control_overlay._instance.pending


@pytest.mark.asyncio
async def test_indicator_worker_races_new_lease(mocked_indicator, monkeypatch):
    mcp, owner, layers = mocked_indicator
    async with Client(mcp):
        await _lease(owner)
        entered, resume, done = threading.Event(), threading.Event(), threading.Event()
        render = control_overlay.set_active
        results = []

        def delayed(active, **kwargs):
            if active:
                return render(active, **kwargs)
            # Pause the actual worker after the ownership read, outside the lock.
            entered.set()
            try:
                if not resume.wait(5):
                    raise TimeoutError("old hide was not resumed")
                results.append(render(active, **kwargs))
                return results[-1]
            finally:
                done.set()

        monkeypatch.setattr(control_overlay, "set_active", delayed)
        owner.release()
        try:
            assert await asyncio.to_thread(entered.wait, 2)
            await asyncio.wait_for(_lease(owner), 2)
        finally:
            resume.set()
        assert await asyncio.to_thread(done.wait, 2)
        assert results == [False]
        assert owner.status()["state"] == "ai"
        assert all(layer.visible for layer in layers)


@pytest.mark.asyncio
async def test_indicator_read_does_not_tick_idle_timer(queued_indicator, monkeypatch):
    mcp, owner, layers, next_update = queued_indicator
    async with Client(mcp):
        await _lease(owner)
        owner._handle(("hotkey",))
        hide = await next_update()
        with owner._lock:
            owner._last_user = -owner.idle_timeout_seconds
        tick = Mock(wraps=owner._tick_locked)
        monkeypatch.setattr(owner, "_tick_locked", tick)
        await asyncio.to_thread(hide)
        tick.assert_not_called()
        assert not any(layer.visible for layer in layers)
        assert owner.status()["state"] == "ready"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("recovery", "expected"),
    [
        ("armed", "ai"),
        ("unhealthy", "unavailable"),
        ("unarmed", "unavailable"),
        ("same_generation", "unavailable"),
        ("probe_error", "unavailable"),
    ],
)
async def test_stale_indicator_fault_after_hide(queued_indicator, monkeypatch, recovery, expected):
    mcp, owner, layers, next_update = queued_indicator
    async with Client(mcp):
        await _lease(owner)
        released = owner.release()
        hide = await next_update()
        entered, resume = threading.Event(), threading.Event()
        render = control_overlay.set_active

        def delayed_fault(active, **kwargs):
            if active:
                return render(active, **kwargs)
            # Delay delivery of a failed hide until the next lease has rendered.
            entered.set()
            if not resume.wait(5):
                raise TimeoutError("hide fault not resumed")
            raise RuntimeError("old indicator timeout")

        monkeypatch.setattr(control_overlay, "set_active", delayed_fault)
        task = asyncio.create_task(asyncio.to_thread(hide))
        try:
            assert await asyncio.to_thread(entered.wait, 2)
            if recovery != "same_generation":
                if recovery == "unarmed":
                    monkeypatch.setattr(owner, "arm_visible", lambda generation: None)
                await asyncio.wait_for(_lease(owner), 2)
                assert owner.status()["generation"] > released["generation"]
                assert owner._visual_armed == (recovery != "unarmed")
                assert all(layer.visible for layer in layers)
            if recovery == "unhealthy":
                owner.set_health_probe(lambda: False)
            elif recovery == "probe_error":
                owner.set_health_probe(Mock(side_effect=OSError))
        finally:
            resume.set()
            await task
        assert owner.status()["state"] == expected
        if expected == "ai":
            assert owner._visual_armed
            assert all(layer.visible for layer in layers)
        else:
            assert not owner._suppress


def test_stale_indicator_fault_rechecks_lease_after_probe():
    owner = control.ControlCoordinator()
    with owner._lock:
        owner._set_locked("ready")
    old = owner.status()["generation"]

    def lose_lease():
        # A probe must run outside the controller lock.
        if not owner._lock.acquire(timeout=1):
            return False
        try:
            owner._set_locked("user")
        finally:
            owner._lock.release()
        return True

    owner.set_health_probe(lose_lease)
    with owner._lock:
        owner._set_locked("ai")
        owner._visual_armed = True
    assert not owner.newer_indicator_recovered(old)
    assert owner._state == "user"


@pytest.mark.asyncio
async def test_overtaken_ai_refresh_preserves_warning(queued_indicator, monkeypatch):
    mcp, owner, layers, next_update = queued_indicator
    async with Client(mcp):
        await _lease(owner)
        ai = owner.status()
        owner._notify(ai)
        refresh = await next_update()
        entered, resume = threading.Event(), threading.Event()
        render = control_overlay.set_active
        armed = Mock(wraps=owner.arm_visible)
        monkeypatch.setattr(owner, "arm_visible", armed)

        def pause_show(active, **kwargs):
            if active and kwargs["generation"] == ai["generation"]:
                entered.set()
                if not resume.wait(5):
                    raise TimeoutError("AI refresh not resumed")
            return render(active, **kwargs)

        monkeypatch.setattr(control_overlay, "set_active", pause_show)
        task = asyncio.create_task(asyncio.to_thread(refresh))
        try:
            assert await asyncio.to_thread(entered.wait, 2)
            with owner._lock:
                owner._fast_pending = True
                warning = owner._snapshot_locked(time.monotonic())
            assert warning["generation"] == ai["generation"]
            owner._notify(warning)
            await asyncio.to_thread(await next_update())
            assert control_overlay._instance.pending
        finally:
            resume.set()
            await task
        assert control_overlay._instance.pending
        armed.assert_not_called()
        # Only the stale show loses. A hide and a genuinely newer lease still work.
        owner.release()
        await asyncio.to_thread(await next_update())
        assert not any(layer.visible for layer in layers)
        await _lease(owner)
        assert all(layer.visible for layer in layers)
        assert not control_overlay._instance.pending


@pytest.mark.asyncio
@pytest.mark.parametrize("ack_before_stop", [False, True])
async def test_shutdown_settles_pending_indicator_hide(monkeypatch, ack_before_stop):
    owner = control.ControlCoordinator()
    hidden_requested = threading.Event()
    hide_complete = threading.Event()
    errors = []
    trace = []
    results = []
    hide_generation = []

    def start_owner():
        with owner._lock:
            owner._set_locked("ready")

    def renderer(self):
        self.started.set()
        with self.condition:
            while True:
                self.condition.wait_for(lambda: self.stopping or self.version > self.applied)
                if self.stopping:
                    return
                if not self.active:
                    hide_generation.append(self.generation)
                    hidden_requested.set()
                    if not ack_before_stop:
                        self.condition.wait_for(lambda: self.stopping)
                        return
                self.applied = self.version
                self.condition.notify_all()

    original_set = control_overlay.set_active

    def observe_set(active, *, generation=None, epoch=None):
        is_hide = not active
        try:
            result = original_set(active, generation=generation, epoch=epoch)
        except BaseException:
            if is_hide:
                trace.append("hide failed")
                hide_complete.set()
            raise
        if is_hide:
            # Delay the worker so only teardown awaiting it can set the event
            # before the client context exits.
            time.sleep(0.2)
            results.append(result)
            trace.append("hide settled")
            hide_complete.set()
        return result

    def log_failure(*args, **kwargs):
        error = str(sys.exception())
        errors.append(error)
        trace.append(error)

    async def wait(event):
        assert await asyncio.to_thread(event.wait, 5), trace

    monkeypatch.setattr(app.logger, "exception", log_failure)
    mcp = _build_app(monkeypatch, owner, start_owner)
    monkeypatch.setattr(control_overlay._Indicator, "_run", renderer)
    monkeypatch.setattr(control_overlay, "set_active", observe_set)

    async with Client(mcp) as client:
        token = await asyncio.to_thread(owner.begin_call, "Move")
        try:
            owner.checkpoint(token)
        finally:
            owner.end_call(token)
        await client.call_tool("ControlStatus", {"release": True})
        assert owner.status()["state"] == "ready" and not owner._suppress
        await wait(hidden_requested)
        assert hide_generation == [owner.status()["generation"]]
        if ack_before_stop:
            await wait(hide_complete)
        trace.append("exit client")

    assert hide_complete.is_set(), trace
    assert not errors, errors
    assert not owner._emergency
    assert not owner._suppress and owner.input_ledger._blocked
    assert control_overlay._instance is None
    assert results == ([True] if ack_before_stop else [False])


@pytest.mark.asyncio
async def test_shutdown_waits_for_scheduled_indicator_updates(monkeypatch):
    owner = control.ControlCoordinator()

    def start_owner():
        with owner._lock:
            owner._set_locked("ready")

    started = threading.Event()
    release = threading.Event()

    def blocking_set_active(active, *, generation=None, epoch=None):
        started.set()
        assert release.wait(5)
        return True

    monkeypatch.setattr(control_overlay, "start", lambda: None)
    monkeypatch.setattr(control_overlay, "stop", lambda: None)
    monkeypatch.setattr(control_overlay, "is_healthy", lambda: True)
    monkeypatch.setattr(control_overlay, "set_active", blocking_set_active)
    mcp = _build_app(monkeypatch, owner, start_owner)

    cm = mcp._lifespan(mcp)
    await cm.__aenter__()
    exit_task = None
    exited = False
    try:
        with owner._lock:
            owner._set_locked("ai")
        owner._notify(owner.status())
        assert await asyncio.to_thread(started.wait, 2)
        exit_task = asyncio.create_task(cm.__aexit__(None, None, None))
        await asyncio.sleep(0.05)
        assert not exit_task.done()
        release.set()
        await asyncio.wait_for(exit_task, 2)
        exit_task = None
        exited = True
    finally:
        release.set()
        if exit_task is not None:
            await exit_task
            exited = True
        if not exited:
            await cm.__aexit__(None, None, None)


@pytest.mark.asyncio
async def test_indicator_fault_during_notifier_close_still_fails_open(monkeypatch):
    owner = control.ControlCoordinator()

    def start_owner():
        with owner._lock:
            owner._set_locked("ready")

    close_entered = asyncio.Event()
    release_close = asyncio.Event()
    original_close = ControlNotifier.close

    async def slow_close(self):
        close_entered.set()
        await release_close.wait()
        await original_close(self)

    fail_indicator = threading.Event()
    fault_logged = threading.Event()
    errors = []

    def fake_set_active(active, *, generation=None, epoch=None):
        if fail_indicator.is_set():
            raise RuntimeError("renderer failed")
        return True

    def log_failure(*args, **kwargs):
        errors.append(str(sys.exception()))
        fault_logged.set()

    monkeypatch.setattr(ControlNotifier, "close", slow_close)
    monkeypatch.setattr(control_overlay, "start", lambda: None)
    monkeypatch.setattr(control_overlay, "stop", lambda: None)
    monkeypatch.setattr(control_overlay, "is_healthy", lambda: True)
    monkeypatch.setattr(control_overlay, "set_active", fake_set_active)
    monkeypatch.setattr(app.logger, "exception", log_failure)
    mcp = _build_app(monkeypatch, owner, start_owner)

    cm = mcp._lifespan(mcp)
    await cm.__aenter__()
    exit_task = None
    try:
        token = await asyncio.to_thread(owner.begin_call, "Move")
        try:
            assert owner._suppress
            fail_indicator.set()
            exit_task = asyncio.create_task(cm.__aexit__(None, None, None))
            await asyncio.wait_for(close_entered.wait(), 2)
            assert owner._suppress
            owner._notify(owner.status())
            assert await asyncio.to_thread(fault_logged.wait, 2), errors
            assert errors and "renderer failed" in errors[0]
            assert owner._emergency
            assert not owner._suppress and owner.input_ledger._blocked
        finally:
            owner.end_call(token)
    finally:
        release_close.set()
        if exit_task is not None:
            await exit_task
        else:
            await cm.__aexit__(None, None, None)


@pytest.mark.asyncio
async def test_cancelled_shutdown_during_notifier_close_still_stops_controller(monkeypatch):
    owner = control.ControlCoordinator()

    def start_owner():
        with owner._lock:
            owner._set_locked("ready")

    close_entered = asyncio.Event()
    original_close = ControlNotifier.close

    async def blocked_close(self):
        close_entered.set()
        await asyncio.Event().wait()

    stopped = []
    monkeypatch.setattr(ControlNotifier, "close", blocked_close)
    monkeypatch.setattr(control_overlay, "start", lambda: None)
    monkeypatch.setattr(control_overlay, "stop", lambda: stopped.append(True))
    monkeypatch.setattr(control_overlay, "is_healthy", lambda: True)
    monkeypatch.setattr(
        control_overlay,
        "set_active",
        lambda active, *, generation=None, epoch=None: True,
    )
    mcp = _build_app(monkeypatch, owner, start_owner)

    cm = mcp._lifespan(mcp)
    await cm.__aenter__()
    notifier = app._control_notifier
    exit_task = None
    try:
        token = await asyncio.to_thread(owner.begin_call, "Move")
        try:
            assert owner._suppress
            exit_task = asyncio.create_task(cm.__aexit__(None, None, None))
            await asyncio.wait_for(close_entered.wait(), 2)
            exit_task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await exit_task
            exit_task = None
            assert stopped == [True]
            assert owner._stop.is_set()
            assert not owner._suppress and owner.input_ledger._blocked
            assert owner.status()["state"] == "unavailable"
        finally:
            owner.end_call(token)
    finally:
        if exit_task is not None:
            exit_task.cancel()
            try:
                await exit_task
            except asyncio.CancelledError:
                pass
        await original_close(notifier)


@pytest.mark.asyncio
async def test_fail_open_is_atomic_with_shutdown_transition(monkeypatch):
    owner = control.ControlCoordinator()

    def start_owner():
        owner._stop.clear()
        owner._emergency = False
        with owner._lock:
            owner._set_locked("ready")

    fault_entered = threading.Event()
    release_fault = threading.Event()
    fault_released = threading.Event()
    original_fail_open = owner.fail_open_with_reason

    def slow_fail_open(reason):
        fault_entered.set()
        assert release_fault.wait(5)
        fault_released.set()
        original_fail_open(reason)

    fail_indicator = threading.Event()

    def fake_set_active(active, *, generation=None, epoch=None):
        if fail_indicator.is_set():
            raise RuntimeError("renderer failed")
        return True

    errors = []
    fault_logged = threading.Event()
    stop_called = threading.Event()
    exit_done = threading.Event()
    transition_blocked = threading.Event()
    original_stop = owner.stop

    def log_failure(*args, **kwargs):
        errors.append(str(sys.exception()))
        fault_logged.set()

    def stop_owner():
        stop_called.set()
        original_stop()

    def watch_transition():
        assert stop_called.wait(5)
        if not exit_done.wait(0.3):
            transition_blocked.set()
        release_fault.set()

    monkeypatch.setattr(owner, "fail_open_with_reason", slow_fail_open)
    monkeypatch.setattr(owner, "stop", stop_owner)
    monkeypatch.setattr(app, "_CONTROL_INDICATOR_SHUTDOWN_TIMEOUT", 0.05)
    monkeypatch.setattr(control_overlay, "start", lambda: None)
    monkeypatch.setattr(control_overlay, "stop", lambda: None)
    monkeypatch.setattr(control_overlay, "is_healthy", lambda: True)
    monkeypatch.setattr(control_overlay, "set_active", fake_set_active)
    monkeypatch.setattr(app.logger, "exception", log_failure)
    mcp = _build_app(monkeypatch, owner, start_owner)

    old_cm = mcp._lifespan(mcp)
    await old_cm.__aenter__()
    old_exit_task = None
    old_exited = False
    watcher = None
    new_cm = None
    new_exited = False
    try:
        token = await asyncio.to_thread(owner.begin_call, "Move")
        try:
            assert owner._suppress
            fail_indicator.set()
            owner._notify(owner.status())
            assert await asyncio.to_thread(fault_entered.wait, 2)
            watcher = threading.Thread(target=watch_transition, daemon=True)
            watcher.start()
            old_exit_task = asyncio.create_task(old_cm.__aexit__(None, None, None))
            old_exit_task.add_done_callback(lambda _: exit_done.set())
            await asyncio.wait_for(old_exit_task, 2)
            assert transition_blocked.is_set()
            assert fault_released.is_set()
            assert await asyncio.to_thread(fault_logged.wait, 2)
            assert len(errors) == 1 and "renderer failed" in errors[0]
            old_exit_task = None
            old_exited = True
        finally:
            owner.end_call(token)
        new_cm = mcp._lifespan(mcp)
        await new_cm.__aenter__()
        assert not owner._emergency
        await new_cm.__aexit__(None, None, None)
        new_exited = True
    finally:
        release_fault.set()
        if old_exit_task is not None:
            await old_exit_task
            old_exited = True
        if not old_exited:
            await old_cm.__aexit__(None, None, None)
        if new_cm is not None and not new_exited:
            await new_cm.__aexit__(None, None, None)
        if watcher is not None:
            watcher.join(timeout=1)


@pytest.mark.asyncio
@pytest.mark.parametrize("fault_after_restart", [False, True])
async def test_stale_indicator_update_ignored_after_restart(monkeypatch, fault_after_restart):
    owner = control.ControlCoordinator()

    def start_owner():
        owner._stop.clear()
        owner._emergency = False
        with owner._lock:
            owner._set_locked("ready")

    def renderer(self):
        self.started.set()
        with self.condition:
            while True:
                self.condition.wait_for(lambda: self.stopping or self.version > self.applied)
                if self.stopping:
                    return
                self.applied = self.version
                self.condition.notify_all()

    hold_worker = threading.Event()
    release_worker = threading.Event()
    worker_entered = threading.Event()
    worker_done = threading.Event()
    stale_results = []
    first_call = True
    original_set = control_overlay.set_active
    original_to_thread = asyncio.to_thread

    def tracked_to_thread(func, /, *args, **kwargs):
        if getattr(func, "__name__", "") == "apply_control_state":

            def run(*a, **k):
                try:
                    return func(*a, **k)
                finally:
                    worker_done.set()

            return original_to_thread(run, *args, **kwargs)
        return original_to_thread(func, *args, **kwargs)

    def set_active(active, *, generation=None, epoch=None):
        nonlocal first_call
        if first_call and hold_worker.is_set():
            first_call = False
            worker_entered.set()
            assert release_worker.wait(5)
            if fault_after_restart:
                raise RuntimeError("stale renderer failed")
            result = original_set(active, generation=generation, epoch=epoch)
            stale_results.append(result)
            return result
        return original_set(active, generation=generation, epoch=epoch)

    errors = []

    def log_failure(*args, **kwargs):
        errors.append(str(sys.exception()))

    monkeypatch.setattr(app, "_CONTROL_INDICATOR_SHUTDOWN_TIMEOUT", 0.05)
    monkeypatch.setattr(app.logger, "exception", log_failure)
    monkeypatch.setattr(asyncio, "to_thread", tracked_to_thread)
    mcp = _build_app(monkeypatch, owner, start_owner)
    monkeypatch.setattr(control_overlay._Indicator, "_run", renderer)
    monkeypatch.setattr(control_overlay, "set_active", set_active)

    old_cm = mcp._lifespan(mcp)
    await old_cm.__aenter__()
    old_exit_task = None
    old_exited = False
    new_cm = None
    new_exited = False
    try:
        old_indicator = control_overlay._instance
        assert old_indicator is not None
        with owner._lock:
            owner._set_locked("ai")
        hold_worker.set()
        owner._notify(owner.status())
        assert await asyncio.to_thread(worker_entered.wait, 2)
        old_exit_task = asyncio.create_task(old_cm.__aexit__(None, None, None))
        await asyncio.wait_for(old_exit_task, 2)
        old_exit_task = None
        old_exited = True
        assert control_overlay._instance is None
        assert not worker_done.is_set()

        new_cm = mcp._lifespan(mcp)
        await new_cm.__aenter__()
        new_indicator = control_overlay._instance
        assert new_indicator is not None and new_indicator is not old_indicator
        release_worker.set()
        assert await asyncio.to_thread(worker_done.wait, 2)
        assert stale_results == ([] if fault_after_restart else [False])
        assert new_indicator.active is False
        assert new_indicator.version == 0
        assert new_indicator.applied == 0
        assert control_overlay._instance is new_indicator
        assert not errors and not owner._emergency
        await new_cm.__aexit__(None, None, None)
        new_exited = True
    finally:
        release_worker.set()
        if old_exit_task is not None:
            await old_exit_task
        elif not old_exited:
            await old_cm.__aexit__(None, None, None)
        if new_cm is not None and not new_exited:
            await new_cm.__aexit__(None, None, None)


@pytest.mark.asyncio
@pytest.mark.parametrize("state", ["ready", "user", "unavailable"])
async def test_watchdog_repairs_lost_hide_without_release(queued_indicator, state):
    mcp, owner, layers, next_update = queued_indicator
    async with Client(mcp):
        await _lease(owner)
        if state == "ready":
            owner.release()
        elif state == "user":
            owner._handle(("hotkey",))
        else:
            owner._mark_unavailable()
        await next_update()  # Discard the only scheduled hide.
        before = owner.indicator_snapshot()
        assert before["state"] == state and all(layer.visible for layer in layers)
        listener = Mock()
        owner.subscribe(listener)
        ledger = Mock(wraps=owner.input_ledger)
        owner.input_ledger = ledger
        owner._handle(("tick",))
        ind = control_overlay._instance
        assert not ind.active
        with ind.condition:
            assert ind.condition.wait_for(lambda: ind.applied >= ind.version, timeout=2)
        assert not any(layer.visible for layer in layers)
        version = ind.version
        owner._handle(("tick",))
        assert ind.version == version
        assert owner.indicator_snapshot()["generation"] == before["generation"]
        listener.assert_not_called()
        ledger.release_all.assert_not_called()
    assert owner.reconcile_indicator_hide is None


@pytest.mark.asyncio
async def test_watchdog_skips_new_lease_and_warning(queued_indicator):
    mcp, owner, layers, next_update = queued_indicator
    async with Client(mcp):
        await _lease(owner)
        owner.release()
        await next_update()
        old = owner.indicator_snapshot()["generation"]
        await _lease(owner)
        ind = control_overlay._instance
        owner._handle(("tick",))
        owner.reconcile_indicator_hide(old)
        assert ind.active and all(layer.visible for layer in layers)
        owner._fast_pending = True
        await asyncio.to_thread(control_overlay.set_pending, True, generation=ind.generation)
        owner._handle(("tick",))
        owner.reconcile_indicator_hide(old)
        assert ind.active and ind.pending


def test_watchdog_hide_skips_contention_and_shutdown():
    ind = control_overlay._Indicator()
    ind.active = True
    ind.generation = 4
    with ind.condition:
        t = threading.Thread(target=ind.reconcile_hide, args=(5,), daemon=True)
        t.start()
        t.join(timeout=1)
        assert not t.is_alive()
    assert ind.active
    ind.stopping = True
    ind.reconcile_hide(5)
    assert ind.active


def test_watchdog_preserves_inflight_change_consent_and_capture():
    ind = control_overlay._Indicator()
    ind.active = ind.pending = ind.consent = True
    ind.suspended = ind.version = 1
    ind.generation = 3
    ind.reconcile_hide(4)
    assert ind.active and ind.pending and ind.version == 1
    ind.applied = 1
    ind.reconcile_hide(4)
    assert not ind.active and not ind.pending
    assert ind.consent and ind.suspended == 1
    assert ind.generation == 4 and ind.version == 2
