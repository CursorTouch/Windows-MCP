"""Turn spooler state into compact lines a model can read.

Reads are one line per printer, driver, port or job. Status is decoded into
words: ``8`` is a paper jam, not a magic number, and that difference is the
whole point of the tool.
"""

from __future__ import annotations

from windows_mcp.printer import api

#: PRINTER_STATUS_* bits.
PRINTER_STATUS = {
    0x1: "paused",
    0x2: "error",
    0x4: "pending deletion",
    0x8: "paper jam",
    0x10: "paper out",
    0x20: "manual feed",
    0x40: "paper problem",
    0x80: "offline",
    0x100: "io active",
    0x200: "busy",
    0x400: "printing",
    0x800: "output bin full",
    0x1000: "not available",
    0x2000: "waiting",
    0x4000: "processing",
    0x8000: "initializing",
    0x10000: "warming up",
    0x20000: "toner low",
    0x40000: "no toner",
    0x80000: "page punt",
    0x100000: "user intervention",
    0x200000: "out of memory",
    0x400000: "door open",
    0x800000: "server unknown",
    0x1000000: "power save",
}

#: JOB_STATUS_* bits.
JOB_STATUS = {
    0x1: "paused",
    0x2: "error",
    0x4: "deleting",
    0x8: "spooling",
    0x10: "printing",
    0x20: "offline",
    0x40: "paper out",
    0x80: "printed",
    0x100: "deleted",
    0x200: "blocked",
    0x400: "user intervention",
    0x800: "restart",
    0x1000: "complete",
    0x2000: "retained",
}

#: PRINTER_ATTRIBUTE_* bits worth showing.
ATTRIBUTES = {0x1: "queued", 0x2: "direct", 0x8: "shared", 0x10: "network", 0x20: "hidden",
              0x40: "local", 0x200: "raw only"}

MODE_ALIASES = {"printers": "list", "queue": "jobs", "queues": "jobs"}
MODES = {"list", "info", "jobs", "job", "drivers", "ports", "add", "delete", "modify", "default"}
JOB_ACTIONS_PAST = {"cancel": "Cancelled", "pause": "Paused", "resume": "Resumed", "restart": "Restarted"}


def _words(bits: int, table: dict[int, str], when_zero: str) -> str:
    found = [label for bit, label in table.items() if bits & bit]
    return ", ".join(found) if found else when_zero


def printer_status_words(status: int) -> str:
    return _words(status, PRINTER_STATUS, "ready")


def job_status_words(status: int) -> str:
    return _words(status, JOB_STATUS, "pending")


def attribute_words(attributes: int) -> str:
    return _words(attributes, ATTRIBUTES, "-")


def _printers() -> list[api.PrinterInfo]:
    return api.list_printers()


def _require_printer(name: str, printers: list[api.PrinterInfo] | None = None) -> api.PrinterInfo:
    wanted = name.strip().casefold()
    if not wanted:
        raise ValueError('name is required for this mode; use mode="list" to see printers')
    printers = _printers() if printers is None else printers
    for printer in printers:
        if printer.name.casefold() == wanted:
            return printer
    known = ", ".join(printer.name for printer in printers[:10]) or "none"
    raise ValueError(f"There is no printer named '{name}'. Printers: {known}")


def run_list() -> str:
    printers = _printers()
    if not printers:
        return "No printers are installed."
    default = api.default_printer()
    default_key = default.casefold()
    lines = []
    for printer in printers:
        row = [
            f"{'*' if printer.name.casefold() == default_key else ' '} {printer.name}",
            printer.driver,
            printer.port,
            printer_status_words(printer.status),
        ]
        if printer.jobs:
            row.append(f"{printer.jobs} job{'s' if printer.jobs != 1 else ''}")
        lines.append(" | ".join(row))
    header = f"{len(printers)} printer{'s' if len(printers) != 1 else ''} (default marked *)"
    return "\n".join([header, "", *lines])


def run_info(name: str) -> str:
    printer = _require_printer(name)
    default = api.default_printer()
    rows = [
        printer.name + (" (default)" if default.casefold() == printer.name.casefold() else ""),
        f"driver: {printer.driver}",
        f"port: {printer.port}",
        f"status: {printer_status_words(printer.status)}",
        f"attributes: {attribute_words(printer.attributes)}",
        f"comment: {printer.comment or '-'}",
        f"location: {printer.location or '-'}",
        f"jobs: {printer.jobs}",
    ]
    if printer.share:
        rows.append(f"share: {printer.share}")
    return "\n".join(rows)


def run_jobs(name: str, max_jobs: int = 50) -> str:
    printer = _require_printer(name)
    jobs = api.list_jobs(printer.name)
    if not jobs:
        return f"{printer.name}: 0 jobs"
    header = f"{printer.name}: {len(jobs)} job{'s' if len(jobs) != 1 else ''}"
    if len(jobs) > max_jobs:
        header += f"; showing {max_jobs}"
    rows = [
        " | ".join(
            [
                str(job.id),
                job.document or "-",
                job.user or "-",
                job_status_words(job.status),
                f"{job.pages_printed}/{job.pages_total}",
                job.submitted or "-",
            ]
        )
        for job in jobs[:max_jobs]
    ]
    return "\n".join([header, *rows])


def run_job(name: str, job_id: int, action: str) -> str:
    verb = action.strip().lower()
    if verb not in api.JOB_ACTIONS:
        raise ValueError(f"action must be one of: {', '.join(api.JOB_ACTIONS)}")
    printer = _require_printer(name)
    if job_id <= 0:
        raise ValueError("job_id must be the id mode=\"jobs\" shows")
    api.set_job(printer.name, job_id, verb)
    return f"{JOB_ACTIONS_PAST[verb]} job {job_id} on '{printer.name}'."


def run_drivers() -> str:
    drivers = api.list_drivers()
    if not drivers:
        return "No printer drivers are installed."
    header = f"{len(drivers)} driver{'s' if len(drivers) != 1 else ''}"
    rows = [f"{driver.name} | {driver.environment} | v{driver.version}" for driver in drivers]
    return "\n".join([header, *rows])


def run_ports() -> str:
    ports = api.list_ports()
    if not ports:
        return "No printer ports are configured."
    header = f"{len(ports)} port{'s' if len(ports) != 1 else ''}"
    rows = [f"{port.name} | {port.monitor or '-'}" for port in ports]
    return "\n".join([header, *rows])


def _installed(names: list[str], wanted: str, kind: str) -> str:
    for name in names:
        if name.casefold() == wanted.casefold():
            return name
    known = ", ".join(sorted(names)[:10]) or "none"
    raise ValueError(f"There is no installed {kind} named '{wanted}'. Available: {known}")


def run_add(
    name: str,
    driver: str,
    port: str,
    comment: str | None = None,
    location: str | None = None,
) -> str:
    if not name.strip():
        raise ValueError("name is required for mode=\"add\"")
    if not driver.strip() or not port.strip():
        raise ValueError(
            'driver and port are required for mode="add"; mode="drivers" and mode="ports" list them'
        )
    existing = _printers()
    if any(printer.name.casefold() == name.strip().casefold() for printer in existing):
        raise ValueError(f"A printer named '{name}' already exists.")
    driver_name = _installed([d.name for d in api.list_drivers()], driver.strip(), "driver")
    port_name = _installed([p.name for p in api.list_ports()], port.strip(), "port")
    # AddPrinter makes the new printer the user's default. Adding a printer should
    # not silently redirect printing, so put the previous default back.
    previous_default = api.default_printer()
    api.add_printer(
        name.strip(), driver_name, port_name, comment=comment or "", location=location or ""
    )
    kept = ""
    added = name.strip()
    if previous_default and previous_default.casefold() != added.casefold():
        if api.default_printer().casefold() == added.casefold():
            api.set_default_printer(previous_default)
            kept = f" Default printer kept as '{previous_default}'."
    return f"Added printer '{added}' (driver '{driver_name}', port '{port_name}').{kept}"


def run_modify(
    name: str,
    comment: str | None = None,
    location: str | None = None,
    port: str | None = None,
) -> str:
    printer = _require_printer(name)
    if comment is None and location is None and port is None:
        raise ValueError('mode="modify" needs comment, location or port')
    port_name = None
    if port is not None:
        port_name = _installed([p.name for p in api.list_ports()], port.strip(), "port")
    api.modify_printer(printer.name, comment=comment, location=location, port=port_name)
    changed = []
    if comment is not None:
        changed.append(f"comment='{comment}'")
    if location is not None:
        changed.append(f"location='{location}'")
    if port_name is not None:
        changed.append(f"port='{port_name}'")
    return f"Modified '{printer.name}': " + ", ".join(changed) + "."


def run_delete(name: str) -> str:
    printer = _require_printer(name)
    api.delete_printer(printer.name)
    return f"Deleted printer '{printer.name}'."


def run_default(name: str = "") -> str:
    if not name.strip():
        current = api.default_printer()
        return f"Default printer: {current}" if current else "No default printer is set."
    printer = _require_printer(name)
    api.set_default_printer(printer.name)
    return f"Default printer is now '{printer.name}'."


def run(
    mode: str = "list",
    name: str = "",
    driver: str = "",
    port: str = "",
    comment: str | None = None,
    location: str | None = None,
    job_id: int = 0,
    action: str = "",
    max_jobs: int = 50,
) -> str:
    """Dispatch a tool call. Raises ValueError or api.PrinterError."""
    normalized = (mode or "list").strip().lower().replace("-", "_")
    normalized = MODE_ALIASES.get(normalized, normalized)
    if normalized not in MODES:
        raise ValueError(
            "mode must be one of: list, info, jobs, job, drivers, ports, add, delete, modify, default"
        )
    if normalized == "list":
        return run_list()
    if normalized == "drivers":
        return run_drivers()
    if normalized == "ports":
        return run_ports()
    if normalized == "default":
        return run_default(name)
    if normalized == "add":
        return run_add(name, driver, port, comment=comment, location=location)
    if normalized == "delete":
        return run_delete(name)
    if normalized == "modify":
        return run_modify(name, comment=comment, location=location, port=port or None)
    if normalized == "info":
        return run_info(name)
    if normalized == "jobs":
        try:
            limit = int(max_jobs)
        except (TypeError, ValueError) as exc:
            raise ValueError("max must be an integer") from exc
        if limit < 1 or limit > 500:
            raise ValueError("max must be between 1 and 500")
        return run_jobs(name, limit)
    try:
        job_number = int(job_id)
    except (TypeError, ValueError) as exc:
        raise ValueError("job_id must be an integer") from exc
    return run_job(name, job_number, action)
