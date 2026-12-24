"""Starting the server while the workstation is locked (#710).

The lifespan used to raise when there was no input desktop, which killed the
stdio connection and made every retry fail until someone unlocked the machine.
Control now starts unavailable, keeps working, and recovers on unlock.
"""

import threading
import time

import pytest

from windows_mcp.desktop import control


def _locked_owner(monkeypatch):
    owner = control.ControlCoordinator()
    monkeypatch.setattr(control, "_interactive_desktop", lambda: False)
    started = []
    monkeypatch.setattr(owner, "_start_monitor", lambda: started.append("monitor"))
    monkeypatch.setattr(owner, "_watch", lambda: owner._stop.wait())
    return owner, started


def test_start_keeps_the_server_up_when_the_desktop_is_locked(monkeypatch):
    owner, started = _locked_owner(monkeypatch)

    owner.start()
    try:
        status = owner.status()
        assert status["state"] == "unavailable"
        assert "desktop" in status["reason"]
        # No hooks are installed until a desktop exists.
        assert started == []
    finally:
        owner.stop()


def test_a_gated_call_is_refused_with_the_reason(monkeypatch):
    owner, _ = _locked_owner(monkeypatch)

    owner.start()
    try:
        with pytest.raises(control.ControlBlocked) as excinfo:
            token = owner.begin_call("Click")
            owner.checkpoint(token)
        assert excinfo.value.status["state"] == "unavailable"
        assert "desktop" in excinfo.value.status["reason"]
    finally:
        owner.stop()


def test_ensure_monitor_starts_the_input_thread(monkeypatch):
    owner = control.ControlCoordinator()

    def fake_start():
        thread = threading.Thread(target=lambda: None)
        thread.start()
        thread.join()
        owner._thread = thread

    monkeypatch.setattr(owner, "_start_monitor", fake_start)
    owner._fault_token = object()

    assert owner._ensure_monitor() is True
    assert owner._rehook_completed is owner._fault_token


def test_start_unavailable_sets_the_state_before_the_watchdog(monkeypatch):
    owner = control.ControlCoordinator()
    seen = []
    monkeypatch.setattr(owner, "_start_watchdog", lambda: seen.append(owner._state))

    owner._start_unavailable()

    assert seen == ["unavailable"]


def test_stop_joins_the_watchdog_before_the_monitor_thread():
    owner = control.ControlCoordinator()
    joins = []

    class FakeThread:
        def __init__(self, name, on_join=None):
            self.name = name
            self.started = False
            self.alive = True
            self.on_join = on_join

        def start(self):
            self.started = True

        def join(self, timeout=None):
            assert self.started, "joined a thread that had not been started"
            if self.on_join is not None:
                self.on_join()
            joins.append(self.name)
            self.alive = False

        def is_alive(self):
            return self.alive

    monitor = FakeThread("monitor")
    watchdog = FakeThread("watchdog", on_join=monitor.start)
    watchdog.start()
    owner._thread = monitor
    owner._watchdog = watchdog

    owner.stop()

    assert joins == ["watchdog", "monitor"]


def test_lock_unlock_then_stop_with_a_fake_hook(monkeypatch):
    owner = control.ControlCoordinator()
    desktop_available = [False]
    runs = []
    monkeypatch.setattr(control, "_interactive_desktop", lambda: desktop_available[0])

    def fake_monitor(coordinator):
        runs.append(True)
        coordinator._ready.set()
        while not coordinator._stop.is_set():
            coordinator._thread_beat = control.time.monotonic()
            time.sleep(0.005)

    monkeypatch.setattr(control, "run_input_monitor", fake_monitor)
    owner.start()
    try:
        assert owner.status()["state"] == "unavailable"
        assert runs == []

        desktop_available[0] = True
        deadline = time.monotonic() + 4.0
        while not runs and time.monotonic() < deadline:
            time.sleep(0.01)
        assert runs, "the monitor was not started after the desktop returned"

        deadline = time.monotonic() + 4.0
        while owner.status()["state"] != "user" and time.monotonic() < deadline:
            time.sleep(0.01)
        assert owner.status()["state"] == "user"
    finally:
        owner.stop()

    assert owner._thread is None
    assert owner._watchdog is None
    assert owner.status()["state"] == "unavailable"


def test_ensure_monitor_failure_stays_unavailable(monkeypatch):
    owner = control.ControlCoordinator()

    def fail():
        raise RuntimeError("Physical input monitor could not start")

    monkeypatch.setattr(owner, "_start_monitor", fail)

    assert owner._ensure_monitor() is False
    assert "monitor" in (owner._fail_reason or "")
    assert owner._emergency is True
