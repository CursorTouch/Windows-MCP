"""Service: formatting, validation and dispatch, plus live SCM reads.

Unit tests replace the SCM layer; the live tests read the real service table
and skip the install round trip when the suite is not elevated.
"""

from __future__ import annotations

import asyncio
import os

import pytest
from fastmcp.exceptions import ToolError

from windows_mcp.service import api
from windows_mcp.service import service as svc
from windows_mcp.service.api import ServiceConfig, ServiceError, ServiceInfo
from windows_mcp.tools import service as service_tool


def _info(**overrides) -> ServiceConfig:
    fields = dict(
        name="Spooler",
        display="Print Spooler",
        state=4,
        start_type=2,
        delayed=False,
        pid=1234,
        binary=r"C:\Windows\System32\spoolsv.exe",
        account="LocalSystem",
        description="Loads files to memory for later printing",
        dependencies=("RPCSS", "http"),
    )
    fields.update(overrides)
    return ServiceConfig(**fields)


def _patch(monkeypatch, *, services=None, info=None):
    monkeypatch.setattr(svc.api, "list_services", lambda: list(services or []))
    monkeypatch.setattr(svc.api, "get_service", lambda name: info or _info())


class TestNames:
    @pytest.mark.parametrize(
        ("value", "name"),
        [(1, "stopped"), (2, "start pending"), (4, "running"), (7, "paused")],
    )
    def test_states_decode(self, value, name):
        assert svc.state_name(value) == name

    @pytest.mark.parametrize(
        ("value", "delayed", "name"),
        [(2, False, "auto"), (2, True, "auto (delayed)"), (3, False, "demand"), (4, False, "disabled"), (-1, False, "-")],
    )
    def test_start_types_decode(self, value, delayed, name):
        assert svc.start_name(value, delayed) == name


class TestList:
    def test_header_counts_running_and_rows_are_sorted(self, monkeypatch):
        _patch(
            monkeypatch,
            services=[
                ServiceInfo("Zeta", "Zeta", 4, -1),
                ServiceInfo("Alpha", "Alpha", 1, -1),
            ],
        )

        lines = svc.run_list().splitlines()

        assert lines[0] == "2 services (1 running, 1 not)"
        assert lines[1] == "Alpha | Alpha | stopped"
        assert lines[2] == "Zeta | Zeta | running"

    def test_filter_matches_name_or_display(self, monkeypatch):
        _patch(
            monkeypatch,
            services=[
                ServiceInfo("Spooler", "Print Spooler", 4, -1),
                ServiceInfo("W32Time", "Windows Time", 1, -1),
            ],
        )

        assert "Spooler" in svc.run_list(filter_text="print")
        assert "W32Time" in svc.run_list(filter_text="windows time")
        assert "No services" in svc.run_list(filter_text="nope")

    def test_state_filter(self, monkeypatch):
        _patch(
            monkeypatch,
            services=[
                ServiceInfo("A", "A", 4, -1),
                ServiceInfo("B", "B", 1, -1),
            ],
        )

        out = svc.run_list(state="stopped")

        assert "B |" in out and "A |" not in out

    def test_a_cap_says_how_many_were_shown(self, monkeypatch):
        _patch(
            monkeypatch,
            services=[ServiceInfo(f"S{i:03d}", f"S{i:03d}", 4, -1) for i in range(5)],
        )

        out = svc.run_list(limit=2)

        assert "showing 2, filter with filter=" in out.splitlines()[0]
        assert len(out.splitlines()) == 3

    def test_an_unknown_state_is_rejected(self, monkeypatch):
        _patch(monkeypatch, services=[])

        with pytest.raises(ValueError):
            svc.run_list(state="sleeping")


class TestInfo:
    def test_fields_are_listed(self, monkeypatch):
        _patch(monkeypatch, info=_info())

        out = svc.run_info("spooler")

        assert out.splitlines()[0] == "Spooler"
        assert "state: running (pid 1234)" in out
        assert "start: auto" in out
        assert r"binary: C:\Windows\System32\spoolsv.exe" in out
        assert "account: LocalSystem" in out
        assert "dependencies: RPCSS, http" in out
        assert "description: Loads files" in out

    def test_delayed_auto_is_named(self, monkeypatch):
        _patch(monkeypatch, info=_info(delayed=True))

        assert "start: auto (delayed)" in svc.run_info("Spooler")

    def test_a_missing_name_is_reported(self, monkeypatch):
        _patch(monkeypatch)

        with pytest.raises(ValueError):
            svc.run_info("")

    def test_not_found_is_explained(self, monkeypatch):
        def missing(name):
            raise ServiceError("Could not open service 'Nope': The specified service does not exist.", 1060)

        _patch(monkeypatch)
        monkeypatch.setattr(svc.api, "get_service", missing)

        with pytest.raises(ServiceError) as excinfo:
            svc.run_info("Nope")

        assert "mode=list" in str(excinfo.value)


class TestControl:
    def test_start_reports_the_resulting_state(self, monkeypatch):
        _patch(monkeypatch)
        monkeypatch.setattr(svc.api, "start_service", lambda name: 4)

        assert svc.run_start("Spooler") == "Started 'Spooler': running."

    def test_stop_of_a_stopped_service_does_nothing(self, monkeypatch):
        _patch(monkeypatch, info=_info(state=1))
        called = []
        monkeypatch.setattr(svc.api, "control_service", lambda *a: called.append(a))

        assert svc.run_stop("Spooler") == "'Spooler' is already stopped."
        assert called == []

    def test_restart_stops_then_starts(self, monkeypatch):
        _patch(monkeypatch)
        events = []
        monkeypatch.setattr(svc.api, "control_service", lambda name, c: events.append(("stop", c)) or 1)
        monkeypatch.setattr(svc.api, "start_service", lambda name: events.append(("start", None)) or 4)

        assert svc.run_restart("Spooler") == "Restarted 'Spooler': running."
        assert events == [("stop", 1), ("start", None)]

    @pytest.mark.parametrize(("resume", "word"), [(False, "Paused"), (True, "Resumed")])
    def test_pause_and_resume(self, monkeypatch, resume, word):
        _patch(monkeypatch)
        monkeypatch.setattr(svc.api, "control_service", lambda name, c: 7 if c == 2 else 4)

        assert svc.run_pause("Spooler", resume=resume).startswith(f"{word} 'Spooler'")

    def test_access_denied_points_at_the_admin_endpoint(self, monkeypatch):
        _patch(monkeypatch)

        def denied(name):
            raise ServiceError("Could not start service 'X': Access is denied.", 5)

        monkeypatch.setattr(svc.api, "start_service", denied)

        with pytest.raises(ServiceError) as excinfo:
            svc.run_start("Spooler")

        assert "admin endpoint" in str(excinfo.value)


class TestInstallUninstallSet:
    def test_install_validates_and_reports(self, monkeypatch):
        _patch(monkeypatch)
        seen = {}
        monkeypatch.setattr(
            svc.api,
            "install_service",
            lambda name, binary, **kw: seen.update(name=name, binary=binary, **kw),
        )

        out = svc.run_install(
            "Probe", r"C:\probe.exe", display_name="Probe", start_type="auto", account="SYSTEM"
        )

        assert seen["start_type"] == 2
        assert seen["display_name"] == "Probe"
        assert out == r"Installed service 'Probe' (auto, 'C:\probe.exe') as SYSTEM."

    def test_install_requires_a_binary(self, monkeypatch):
        _patch(monkeypatch)

        with pytest.raises(ValueError):
            svc.run_install("Probe", "")

    def test_install_rejects_an_unknown_start_type(self, monkeypatch):
        _patch(monkeypatch)

        with pytest.raises(ValueError):
            svc.run_install("Probe", r"C:\probe.exe", start_type="sometimes")

    def test_uninstall_notes_a_running_service(self, monkeypatch):
        _patch(monkeypatch)
        monkeypatch.setattr(svc.api, "delete_service", lambda name: 4)

        assert svc.run_uninstall("Spooler") == (
            "Deleted service 'Spooler'. It was running and disappears once it stops."
        )

    def test_set_requires_a_change(self, monkeypatch):
        _patch(monkeypatch)

        with pytest.raises(ValueError):
            svc.run_set("Spooler")

    def test_set_reports_what_changed(self, monkeypatch):
        _patch(monkeypatch)
        seen = {}
        monkeypatch.setattr(svc.api, "change_service", lambda name, **kw: seen.update(name=name, **kw))

        out = svc.run_set("Spooler", start_type="disabled", description="off")

        assert seen == {"name": "Spooler", "start_type": 4, "display_name": None, "description": "off"}
        assert "start=disabled" in out and "description set" in out


class TestDispatch:
    @pytest.mark.parametrize(("alias", "expected"), [("services", "No services"), ("status", "Spooler")])
    def test_aliases(self, monkeypatch, alias, expected):
        _patch(monkeypatch)

        assert svc.run(mode=alias, name="Spooler").startswith(expected)

    def test_unknown_mode_is_rejected(self):
        with pytest.raises(ValueError):
            svc.run(mode="reboot")

    def test_max_bounds(self, monkeypatch):
        _patch(monkeypatch)

        with pytest.raises(ValueError):
            svc.run(mode="list", limit=0)


class TestTool:
    def test_a_service_error_becomes_a_tool_error(self, monkeypatch):
        def boom(**kwargs):
            raise ServiceError("Could not start service 'X': Access is denied.", 5)

        monkeypatch.setattr(service_tool.service, "run", boom)

        class FakeMCP:
            def __init__(self):
                self.tools = {}

            def tool(self, *, name, **kwargs):
                def decorator(func):
                    self.tools[name] = func
                    return func

                return decorator

        mcp = FakeMCP()
        service_tool.register(mcp, get_desktop=lambda: None, get_analytics=lambda: None)

        with pytest.raises(ToolError):
            asyncio.run(mcp.tools["Service"](mode="start", name="X"))


@pytest.mark.skipif(os.name != "nt", reason="reads the real service table")
class TestLive:
    def test_list_and_info(self):
        services = api.list_services()
        assert services, "expected at least one service"

        out = svc.run_list(filter_text="spooler")
        assert "services (" in out.splitlines()[0]

        target = next((s for s in services if s.name == "Spooler"), services[0])
        text = svc.run_info(target.name)
        assert text.startswith(target.name)
        assert "state: " in text and "start: " in text

    def test_install_uninstall_round_trip(self):
        name = "WMC Test Service"
        try:
            api.get_service(name)
            api.delete_service(name)
        except ServiceError:
            pass
        try:
            api.install_service(name, r"C:\Windows\System32\cmd.exe /c exit", start_type=3)
        except ServiceError as exc:
            if exc.code == 5:
                pytest.skip("installing a service needs an administrator")
            raise
        try:
            assert api.get_service(name).start_type == 3
            api.change_service(name, start_type=4)
            assert api.get_service(name).start_type == 4
            api.delete_service(name)
        finally:
            try:
                api.delete_service(name)
            except ServiceError:
                pass
