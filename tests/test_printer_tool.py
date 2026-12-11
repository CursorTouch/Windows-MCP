"""Printer: formatting, validation and dispatch, plus live spooler checks.

The unit tests replace the winspool layer; the live tests at the bottom use the
real spooler and clean up the printer they create.
"""

from __future__ import annotations

import asyncio
import os

import pytest
from fastmcp.exceptions import ToolError

from windows_mcp.printer import api, service
from windows_mcp.printer.api import DriverInfo, JobInfo, PortInfo, PrinterError, PrinterInfo
from windows_mcp.tools import printer as printer_tool


def _printer(
    name: str = "Microsoft Print to PDF",
    *,
    driver: str = "Microsoft Print To PDF",
    port: str = "PORTPROMPT:",
    status: int = 0,
    jobs: int = 0,
    comment: str = "",
    location: str = "",
    attributes: int = 0x240,
    share: str = "",
) -> PrinterInfo:
    return PrinterInfo(
        name=name,
        driver=driver,
        port=port,
        comment=comment,
        location=location,
        status=status,
        attributes=attributes,
        jobs=jobs,
        share=share,
    )


def _patch(
    monkeypatch,
    *,
    printers=None,
    default="",
    drivers=None,
    ports=None,
    jobs=None,
):
    cart = {
        "list_printers": lambda: list(printers or []),
        "default_printer": lambda: default,
        "list_drivers": lambda: list(drivers or []),
        "list_ports": lambda: list(ports or []),
        "list_jobs": lambda name: list(jobs or []),
        "add_printer": lambda *a, **k: None,
        "delete_printer": lambda name: None,
        "modify_printer": lambda *a, **k: None,
        "set_default_printer": lambda name: None,
        "set_job": lambda *a, **k: None,
    }
    for name, fake in cart.items():
        monkeypatch.setattr(service.api, name, fake)


class TestStatusWords:
    @pytest.mark.parametrize(
        ("bits", "expected"),
        [(0, "ready"), (0x1, "paused"), (0x80, "offline"), (0x8 | 0x20000, "paper jam, toner low")],
    )
    def test_printer_status_decodes(self, bits, expected):
        assert service.printer_status_words(bits) == expected

    def test_job_status_decodes(self):
        assert service.job_status_words(0) == "pending"
        assert service.job_status_words(0x10 | 0x2) == "error, printing"

    def test_attributes_decode(self):
        assert service.attribute_words(0x240) == "local, raw only"
        assert service.attribute_words(0) == "-"


class TestListAndInfo:
    def test_the_default_printer_is_marked(self, monkeypatch):
        _patch(
            monkeypatch,
            printers=[_printer(), _printer("Lab", driver="Generic", port="IP_1", jobs=2)],
            default="Microsoft Print to PDF",
        )

        out = service.run_list()

        lines = out.splitlines()
        assert lines[0] == "2 printers (default marked *)"
        assert lines[2].startswith("* Microsoft Print to PDF | Microsoft Print To PDF")
        assert lines[3].startswith("  Lab | Generic | IP_1 | ready | 2 jobs")

    def test_status_words_replace_the_number(self, monkeypatch):
        _patch(monkeypatch, printers=[_printer(status=0x8)], default="")

        assert "| paper jam" in service.run_list()

    def test_no_printers_is_a_sentence(self, monkeypatch):
        _patch(monkeypatch, printers=[])

        assert service.run_list() == "No printers are installed."

    def test_info_lists_the_fields(self, monkeypatch):
        _patch(
            monkeypatch,
            printers=[_printer(comment="front desk", location="reception", jobs=3)],
            default="Microsoft Print to PDF",
        )

        out = service.run_info("microsoft print to pdf")

        assert out.splitlines()[0].endswith("(default)")
        assert "driver: Microsoft Print To PDF" in out
        assert "status: ready" in out
        assert "comment: front desk" in out
        assert "location: reception" in out
        assert "jobs: 3" in out

    def test_an_unknown_printer_lists_the_known_ones(self, monkeypatch):
        _patch(monkeypatch, printers=[_printer("Corner")])

        with pytest.raises(ValueError) as excinfo:
            service.run_info("Nope")

        assert "Corner" in str(excinfo.value)


class TestJobs:
    def test_an_empty_queue_is_one_line(self, monkeypatch):
        _patch(monkeypatch, printers=[_printer()], jobs=[])

        assert service.run_jobs("Microsoft Print to PDF") == "Microsoft Print to PDF: 0 jobs"

    def test_rows_are_one_line_each(self, monkeypatch):
        _patch(
            monkeypatch,
            printers=[_printer()],
            jobs=[
                JobInfo(3, "report.pdf", "alice", 0x10, 10, 4, "2026-12-11T18:02:11"),
                JobInfo(4, "invoice.pdf", "bob", 0x1, 2, 0, "2026-12-11T18:03:40"),
            ],
        )

        out = service.run_jobs("Microsoft Print to PDF")

        lines = out.splitlines()
        assert lines[0] == "Microsoft Print to PDF: 2 jobs"
        assert lines[1] == "3 | report.pdf | alice | printing | 4/10 | 2026-12-11T18:02:11"
        assert lines[2].split(" | ")[3] == "paused"

    def test_a_cap_says_how_many_were_shown(self, monkeypatch):
        _patch(
            monkeypatch,
            printers=[_printer()],
            jobs=[JobInfo(i, f"doc{i}", "u", 0, 1, 0, "") for i in range(5)],
        )

        out = service.run_jobs("Microsoft Print to PDF", max_jobs=2)

        assert "showing 2" in out.splitlines()[0]
        assert len(out.splitlines()) == 3

    @pytest.mark.parametrize(
        ("action", "command"), [("cancel", 3), ("pause", 1), ("resume", 2), ("restart", 4)]
    )
    def test_a_job_action_maps_to_a_set_job_command(self, monkeypatch, action, command):
        seen = {}
        _patch(monkeypatch, printers=[_printer()])
        monkeypatch.setattr(
            service.api, "set_job", lambda printer, job, verb: seen.update(verb=verb, job=job)
        )

        out = service.run_job("Microsoft Print to PDF", 7, action)

        assert seen == {"verb": action, "job": 7}
        assert out.endswith("job 7 on 'Microsoft Print to PDF'.")

    def test_an_unknown_action_is_rejected(self, monkeypatch):
        _patch(monkeypatch, printers=[_printer()])

        with pytest.raises(ValueError):
            service.run_job("Microsoft Print to PDF", 7, "print")

    def test_a_job_id_is_required(self, monkeypatch):
        _patch(monkeypatch, printers=[_printer()])

        with pytest.raises(ValueError):
            service.run_job("Microsoft Print to PDF", 0, "cancel")


class TestDriversAndPorts:
    def test_drivers_list_name_environment_and_version(self, monkeypatch):
        _patch(
            monkeypatch,
            drivers=[DriverInfo("Microsoft Print To PDF", "Windows x64", 3)],
        )

        assert service.run_drivers() == (
            "1 driver\nMicrosoft Print To PDF | Windows x64 | v3"
        )

    def test_ports_list_name_and_monitor(self, monkeypatch):
        _patch(monkeypatch, ports=[PortInfo("PORTPROMPT:", "Local Monitor")])

        assert service.run_ports() == "1 port\nPORTPROMPT: | Local Monitor"


class TestAddModifyDelete:
    def _inventory(self, monkeypatch):
        _patch(
            monkeypatch,
            printers=[_printer()],
            drivers=[DriverInfo("Microsoft Print To PDF", "Windows x64", 3)],
            ports=[PortInfo("PORTPROMPT:", "Local Monitor")],
        )

    def test_add_validates_driver_and_port(self, monkeypatch):
        self._inventory(monkeypatch)
        seen = {}
        monkeypatch.setattr(
            service.api,
            "add_printer",
            lambda name, driver, port, **kw: seen.update(name=name, driver=driver, port=port, **kw),
        )

        out = service.run_add("WMC", "microsoft print to pdf", "portprompt:", comment="lab")

        assert seen["driver"] == "Microsoft Print To PDF"
        assert seen["port"] == "PORTPROMPT:"
        assert seen["comment"] == "lab"
        assert out == "Added printer 'WMC' (driver 'Microsoft Print To PDF', port 'PORTPROMPT:')."

    def test_add_keeps_the_previous_default(self, monkeypatch):
        self._inventory(monkeypatch)
        state = {"default": "Microsoft Print to PDF"}
        monkeypatch.setattr(service.api, "default_printer", lambda: state["default"])
        monkeypatch.setattr(
            service.api,
            "add_printer",
            lambda *a, **k: state.update(default="WMC"),
        )
        restored = []
        monkeypatch.setattr(service.api, "set_default_printer", restored.append)

        out = service.run_add("WMC", "Microsoft Print To PDF", "PORTPROMPT:")

        assert restored == ["Microsoft Print to PDF"]
        assert "Default printer kept as 'Microsoft Print to PDF'." in out

    def test_add_rejects_an_unknown_driver(self, monkeypatch):
        self._inventory(monkeypatch)

        with pytest.raises(ValueError) as excinfo:
            service.run_add("WMC", "Nope", "PORTPROMPT:")

        assert "Microsoft Print To PDF" in str(excinfo.value)

    def test_add_rejects_an_unknown_port(self, monkeypatch):
        self._inventory(monkeypatch)

        with pytest.raises(ValueError) as excinfo:
            service.run_add("WMC", "Microsoft Print To PDF", "IP_9")

        assert "PORTPROMPT:" in str(excinfo.value)

    def test_add_rejects_a_duplicate_name(self, monkeypatch):
        self._inventory(monkeypatch)

        with pytest.raises(ValueError):
            service.run_add("microsoft print to pdf", "Microsoft Print To PDF", "PORTPROMPT:")

    def test_add_requires_a_driver_and_port(self, monkeypatch):
        self._inventory(monkeypatch)

        with pytest.raises(ValueError):
            service.run_add("WMC", "", "")

    def test_modify_reports_the_changes(self, monkeypatch):
        self._inventory(monkeypatch)
        seen = {}
        monkeypatch.setattr(
            service.api,
            "modify_printer",
            lambda name, **kw: seen.update(name=name, **kw),
        )

        out = service.run_modify("Microsoft Print to PDF", comment="lab", port="PORTPROMPT:")

        assert seen == {"name": "Microsoft Print to PDF", "comment": "lab", "location": None,
                        "port": "PORTPROMPT:"}
        assert "comment='lab'" in out and "port='PORTPROMPT:'" in out

    def test_modify_needs_a_field(self, monkeypatch):
        self._inventory(monkeypatch)

        with pytest.raises(ValueError):
            service.run_modify("Microsoft Print to PDF")

    def test_delete_uses_the_exact_name(self, monkeypatch):
        self._inventory(monkeypatch)
        deleted = []
        monkeypatch.setattr(service.api, "delete_printer", deleted.append)

        out = service.run_delete("microsoft print to pdf")

        assert deleted == ["Microsoft Print to PDF"]
        assert out == "Deleted printer 'Microsoft Print to PDF'."


class TestDefaultAndDispatch:
    def test_default_reports_the_current_printer(self, monkeypatch):
        _patch(monkeypatch, default="Microsoft Print to PDF")

        assert service.run_default() == "Default printer: Microsoft Print to PDF"

    def test_default_can_be_set(self, monkeypatch):
        _patch(monkeypatch, printers=[_printer()])
        seen = []
        monkeypatch.setattr(service.api, "set_default_printer", seen.append)

        assert service.run_default("microsoft print to pdf") == (
            "Default printer is now 'Microsoft Print to PDF'."
        )
        assert seen == ["Microsoft Print to PDF"]

    def test_an_alias_is_accepted(self, monkeypatch):
        _patch(monkeypatch, printers=[])

        assert service.run(mode="printers") == "No printers are installed."

    def test_an_unknown_mode_is_rejected(self):
        with pytest.raises(ValueError):
            service.run(mode="format")

    def test_job_bounds_are_enforced(self, monkeypatch):
        _patch(monkeypatch, printers=[_printer()])

        with pytest.raises(ValueError):
            service.run(mode="jobs", name="Microsoft Print to PDF", max_jobs=0)


class TestTool:
    def test_a_spooler_error_becomes_a_tool_error(self, monkeypatch):
        def boom(**kwargs):
            raise PrinterError("Could not delete printer 'X': Access is denied.", 5)

        monkeypatch.setattr(printer_tool.service, "run", boom)

        class FakeMCP:
            def __init__(self):
                self.tools = {}

            def tool(self, *, name, **kwargs):
                def decorator(func):
                    self.tools[name] = func
                    return func

                return decorator

        mcp = FakeMCP()
        printer_tool.register(mcp, get_desktop=lambda: None, get_analytics=lambda: None)

        with pytest.raises(ToolError):
            asyncio.run(mcp.tools["Printer"](mode="delete", name="X"))


def _live_ready() -> bool:
    return os.name == "nt"


@pytest.mark.skipif(not _live_ready(), reason="reads the real spooler")
class TestLive:
    def test_list_and_discovery(self):
        printers = api.list_printers()
        assert printers, "expected at least one printer"

        out = service.run_list()
        assert "printer" in out.splitlines()[0]
        assert service.run_drivers().splitlines()[0].endswith("driver") or "drivers" in (
            service.run_drivers().splitlines()[0]
        )
        assert service.run_ports().splitlines()[0].endswith(("port", "ports"))

    def test_info_and_jobs_of_the_first_printer(self):
        printer = api.list_printers()[0]

        assert f"driver: {printer.driver}" in service.run_info(printer.name)
        assert service.run_jobs(printer.name).startswith(printer.name + ":")

    def test_unknown_job_fails(self):
        printer = api.list_printers()[0]

        with pytest.raises(PrinterError):
            api.set_job(printer.name, 999_999, "cancel")

    def test_add_modify_delete_round_trip(self):
        drivers = [driver.name for driver in api.list_drivers()]
        ports = [port.name for port in api.list_ports()]
        if "Microsoft Print To PDF" not in drivers or "PORTPROMPT:" not in ports:
            pytest.skip("needs the Print to PDF driver and its port")

        name = "WMC Test Printer"
        for printer in api.list_printers():
            if printer.name == name:
                api.delete_printer(name)
        try:
            service.run("add", name=name, driver="Microsoft Print To PDF", port="PORTPROMPT:")
        except PrinterError as exc:
            if exc.code == 5:
                pytest.skip("creating printers needs an administrator")
            raise

        try:
            assert any(printer.name == name for printer in api.list_printers())
            service.run("modify", name=name, comment="probe", location="lab")
            updated = api.get_printer(name)
            assert updated.comment == "probe"
            assert updated.location == "lab"
            service.run("delete", name=name)
            assert not any(printer.name == name for printer in api.list_printers())
        finally:
            try:
                api.delete_printer(name)
            except PrinterError:
                pass
