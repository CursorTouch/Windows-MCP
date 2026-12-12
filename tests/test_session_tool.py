"""Session: status formatting, lock/minimize dispatch, and the live session."""

import asyncio
import os

import pytest
from fastmcp.exceptions import ToolError

from windows_mcp.session import api
from windows_mcp.session import service as svc
from windows_mcp.session.api import SessionError, SessionStatus
from windows_mcp.tools import session as session_tool


def _status(**overrides) -> SessionStatus:
    fields = dict(
        session_id=1,
        user="SHINOBI-WIN\\bob",
        connect_state=0,
        desktop="Default",
    )
    fields.update(overrides)
    return SessionStatus(**fields)


class TestStatus:
    def test_fields_are_listed(self, monkeypatch):
        monkeypatch.setattr(svc.api, "status", lambda: _status())

        out = svc.run_status()

        assert "session: 1" in out
        assert "user: SHINOBI-WIN\\bob" in out
        assert "state: active" in out
        assert "desktop: Default" in out
        assert "interactive: yes" in out

    def test_a_winlogon_desktop_is_not_interactive(self, monkeypatch):
        monkeypatch.setattr(svc.api, "status", lambda: _status(desktop="Winlogon"))

        assert "interactive: no" in svc.run_status()

    def test_missing_values_use_a_dash(self, monkeypatch):
        monkeypatch.setattr(svc.api, "status", lambda: _status(user="", desktop=""))

        out = svc.run_status()

        assert "user: -" in out
        assert "desktop: -" in out
        assert "interactive: no" in out

    @pytest.mark.parametrize(
        ("code", "name"), [(4, "disconnected"), (5, "idle"), (99, "state 99")]
    )
    def test_connect_states_decode(self, code, name):
        assert _status(connect_state=code).state == name


class TestLock:
    def test_lock_reports_that_a_password_is_needed(self, monkeypatch):
        called = []
        monkeypatch.setattr(svc.api, "lock_screen", lambda: called.append(True))

        out = svc.run_lock()

        assert called == [True]
        assert "password is required" in out

    def test_access_denied_is_explained(self, monkeypatch):
        def denied():
            raise SessionError("Could not lock the workstation: Access is denied.", 5)

        monkeypatch.setattr(svc.api, "lock_screen", denied)

        with pytest.raises(SessionError) as excinfo:
            svc.run_lock()

        assert "interactive" in str(excinfo.value)


class TestMinimize:
    @pytest.mark.parametrize(
        ("count", "message"),
        [(3, "Minimized 3 windows."), (1, "Minimized 1 window."), (0, "No windows to minimize.")],
    )
    def test_minimize_reports_how_many(self, monkeypatch, count, message):
        monkeypatch.setattr(svc.api, "minimize_all", lambda: count)

        assert svc.run_minimize_all() == message

    def test_a_window_error_is_a_session_error(self, monkeypatch):
        def broken():
            raise SessionError("Could not minimize the windows")

        monkeypatch.setattr(svc.api, "minimize_all", broken)

        with pytest.raises(SessionError):
            svc.run_minimize_all()


class TestDispatch:
    @pytest.mark.parametrize(
        ("alias", "expected"),
        [
            ("minimize", "Minimized 2 windows."),
            ("minimiseall", "Minimized 2 windows."),
            ("lock_screen", "Locked the workstation."),
            ("status", "session: 1"),
        ],
    )
    def test_aliases(self, monkeypatch, alias, expected):
        monkeypatch.setattr(svc.api, "status", lambda: _status())
        monkeypatch.setattr(svc.api, "lock_screen", lambda: None)
        monkeypatch.setattr(svc.api, "minimize_all", lambda: 2)

        assert svc.run(mode=alias).startswith(expected)

    def test_unknown_mode_is_rejected(self):
        with pytest.raises(ValueError):
            svc.run(mode="hibernate")


class TestTool:
    def test_a_session_error_becomes_a_tool_error(self, monkeypatch):
        def boom(**kwargs):
            raise SessionError("Could not lock the workstation: Access is denied.", 5)

        monkeypatch.setattr(session_tool.service, "run", boom)

        class FakeMCP:
            def __init__(self):
                self.tools = {}

            def tool(self, *, name, **kwargs):
                def decorator(func):
                    self.tools[name] = func
                    return func

                return decorator

        mcp = FakeMCP()
        session_tool.register(mcp, get_desktop=lambda: None, get_analytics=lambda: None)

        with pytest.raises(ToolError):
            asyncio.run(mcp.tools["Session"](mode="lock"))


@pytest.mark.skipif(os.name != "nt", reason="reads the real session")
class TestLive:
    def test_status_reads_the_live_session(self):
        state = api.status()

        assert state.session_id >= 0
        assert state.user
        assert state.desktop
        assert svc.run_status().startswith("session: ")
