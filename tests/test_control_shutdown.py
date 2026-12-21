"""Shutdown overlapping a pending indicator change must not fail open."""

import asyncio
import sys
import threading
import time
from unittest.mock import Mock

import pytest
from fastmcp import Client

from windows_mcp import __main__ as app
from windows_mcp.desktop import control, control_overlay, service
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
