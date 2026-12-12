"""Starting the server while the workstation is locked (#710).

The lifespan used to raise when there was no input desktop, which killed the
stdio connection and made every retry fail until someone unlocked the machine.
Control now starts unavailable, keeps working, and recovers on unlock.
"""

import threading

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


def test_ensure_monitor_failure_stays_unavailable(monkeypatch):
    owner = control.ControlCoordinator()

    def fail():
        raise RuntimeError("Physical input monitor could not start")

    monkeypatch.setattr(owner, "_start_monitor", fail)

    assert owner._ensure_monitor() is False
    assert "monitor" in (owner._fail_reason or "")
    assert owner._emergency is True
