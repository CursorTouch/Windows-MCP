"""Format service state and drive the SCM.

Reads are one line per service; the list is capped and filterable because a
Windows install has hundreds of services and nobody needs all of them at once.
"""

from __future__ import annotations

from windows_mcp.service import api

MODES = {"list", "info", "start", "stop", "restart", "pause", "resume", "install", "uninstall", "set"}
ALIASES = {"services": "list", "status": "info", "create": "install", "delete": "uninstall"}

STATE_FILTERS = {
    "running": {4},
    "stopped": {1},
    "paused": {7},
    "pending": {2, 3, 5, 6},
    "all": {1, 2, 3, 4, 5, 6, 7},
}

#: Errors whose default text does not tell the caller what to do.
HINTS = {
    5: "access denied; starting, stopping, installing or changing a service needs the admin endpoint",
    1051: "other services depend on it; stop them first",
    1058: "the service is disabled; enable it with mode=set start_type=demand first",
    1060: "there is no service with that name; mode=list shows them",
    1061: "the service does not accept that control",
    1062: "the service is already stopped",
    1072: "the service is already marked for deletion; it disappears when it stops",
    1073: "a service with that name already exists",
    1057: "the account name or password was rejected",
}

DEFAULT_MAX = 100


def _hint(error: api.ServiceError) -> api.ServiceError:
    hint = HINTS.get(error.code or -1)
    if not hint:
        return error
    return api.ServiceError(f"{error} ({hint})", error.code)


def state_name(value: int) -> str:
    return api.STATE_NAMES.get(value, f"state {value}")


def start_name(value: int, delayed: bool = False) -> str:
    if value < 0:
        return "-"
    name = api.START_TYPE_NAMES.get(value, f"start {value}")
    return "auto (delayed)" if name == "auto" and delayed else name


def _service(name: str) -> api.ServiceConfig:
    if not name.strip():
        raise ValueError('name is required for this mode; mode="list" shows the services')
    try:
        return api.get_service(name.strip())
    except api.ServiceError as exc:
        raise _hint(exc) from exc


def run_list(filter_text: str = "", state: str = "all", limit: int = DEFAULT_MAX) -> str:
    wanted = state.strip().lower() or "all"
    if wanted not in STATE_FILTERS:
        raise ValueError(f"state must be one of: {', '.join(STATE_FILTERS)}")
    services = api.list_services()
    running = sum(1 for service in services if service.state == 4)
    needle = filter_text.strip().casefold()
    matched = [
        service
        for service in services
        if service.state in STATE_FILTERS[wanted]
        and (
            not needle
            or needle in service.name.casefold()
            or needle in service.display.casefold()
        )
    ]
    matched.sort(key=lambda service: service.name.casefold())
    if not matched:
        suffix = f" matching {filter_text!r}" if filter_text.strip() else ""
        return f"No services{suffix} in state {wanted}."
    header = f"{len(services)} services ({running} running, {len(services) - running} not)"
    if len(matched) != len(services) or wanted != "all":
        header += f"; {len(matched)} match"
    if len(matched) > limit:
        header += f"; showing {limit}, filter with filter="
    rows = [
        f"{service.name} | {service.display or '-'} | {state_name(service.state)}"
        for service in matched[:limit]
    ]
    return "\n".join([header, *rows])


def run_info(name: str) -> str:
    service = _service(name)
    rows = [
        service.name,
        f"display: {service.display or '-'}",
        f"state: {state_name(service.state)}"
        + (f" (pid {service.pid})" if service.pid and service.state == 4 else ""),
        f"start: {start_name(service.start_type, service.delayed)}",
        f"binary: {service.binary or '-'}",
        f"account: {service.account or '-'}",
        f"dependencies: {', '.join(service.dependencies) or '-'}",
        f"description: {service.description or '-'}",
    ]
    return "\n".join(rows)


def _state_after(name: str, action: str, state: int) -> str:
    return f"{action} '{name}': {state_name(state)}."


def run_start(name: str) -> str:
    service = _service(name)
    try:
        state = api.start_service(service.name)
    except api.ServiceError as exc:
        raise _hint(exc) from exc
    return _state_after(service.name, "Started", state)


def run_stop(name: str) -> str:
    service = _service(name)
    if service.state == 1:
        return f"'{service.name}' is already stopped."
    try:
        state = api.control_service(service.name, 1)
    except api.ServiceError as exc:
        raise _hint(exc) from exc
    return _state_after(service.name, "Stopped", state)


def run_pause(name: str, resume: bool = False) -> str:
    service = _service(name)
    try:
        state = api.control_service(service.name, 3 if resume else 2)
    except api.ServiceError as exc:
        raise _hint(exc) from exc
    return _state_after(service.name, "Resumed" if resume else "Paused", state)


def run_restart(name: str) -> str:
    service = _service(name)
    try:
        if service.state != 1:
            api.control_service(service.name, 1)
        state = api.start_service(service.name)
    except api.ServiceError as exc:
        raise _hint(exc) from exc
    return _state_after(service.name, "Restarted", state)


def run_install(
    name: str,
    binary_path: str,
    display_name: str = "",
    start_type: str = "demand",
    account: str = "",
    password: str = "",
    description: str = "",
) -> str:
    service_name = name.strip()
    binary = binary_path.strip()
    if not service_name:
        raise ValueError('name is required for mode="install"')
    if not binary:
        raise ValueError('binary_path is required for mode="install"')
    start = start_type.strip().lower() or "demand"
    if start not in api.START_TYPES:
        raise ValueError(f"start_type must be one of: {', '.join(sorted(api.START_TYPES))}")
    try:
        api.install_service(
            service_name,
            binary,
            display_name=display_name.strip(),
            start_type=api.START_TYPES[start],
            account=account.strip(),
            password=password,
            description=description.strip(),
        )
    except api.ServiceError as exc:
        raise _hint(exc) from exc
    return (
        f"Installed service '{service_name}' ({start}, '{binary}')"
        + (f" as {account.strip()}" if account.strip() else "")
        + "."
    )


def run_uninstall(name: str) -> str:
    service = _service(name)
    try:
        state = api.delete_service(service.name)
    except api.ServiceError as exc:
        raise _hint(exc) from exc
    note = ""
    if state != 1:
        note = " It was running and disappears once it stops."
    return f"Deleted service '{service.name}'.{note}"


def run_set(
    name: str,
    start_type: str = "",
    display_name: str | None = None,
    description: str | None = None,
) -> str:
    service = _service(name)
    start = start_type.strip().lower()
    if start and start not in api.START_TYPES:
        raise ValueError(f"start_type must be one of: {', '.join(sorted(api.START_TYPES))}")
    if not start and display_name is None and description is None:
        raise ValueError('mode="set" needs start_type, display_name or description')
    try:
        api.change_service(
            service.name,
            start_type=api.START_TYPES[start] if start else None,
            display_name=display_name,
            description=description,
        )
    except api.ServiceError as exc:
        raise _hint(exc) from exc
    changed = []
    if start:
        changed.append(f"start={start}")
    if display_name is not None:
        changed.append(f"display='{display_name}'")
    if description is not None:
        changed.append("description set")
    return f"Changed '{service.name}': " + ", ".join(changed) + "."


def run(
    mode: str = "list",
    name: str = "",
    filter_text: str = "",
    state: str = "all",
    limit: int = DEFAULT_MAX,
    binary_path: str = "",
    display_name: str = "",
    start_type: str = "",
    account: str = "",
    password: str = "",
    description: str = "",
) -> str:
    """Dispatch a tool call. Raises ValueError or api.ServiceError."""
    normalized = (mode or "list").strip().lower().replace("-", "_")
    normalized = ALIASES.get(normalized, normalized)
    if normalized not in MODES:
        raise ValueError(
            "mode must be one of: list, info, start, stop, restart, pause, resume, "
            "install, uninstall, set"
        )
    if normalized == "list":
        try:
            capped = int(limit)
        except (TypeError, ValueError) as exc:
            raise ValueError("max must be an integer") from exc
        if capped < 1 or capped > 500:
            raise ValueError("max must be between 1 and 500")
        return run_list(filter_text, state, capped)
    if normalized == "info":
        return run_info(name)
    if normalized == "start":
        return run_start(name)
    if normalized == "stop":
        return run_stop(name)
    if normalized == "restart":
        return run_restart(name)
    if normalized == "pause":
        return run_pause(name)
    if normalized == "resume":
        return run_pause(name, resume=True)
    if normalized == "install":
        return run_install(
            name,
            binary_path,
            display_name=display_name,
            start_type=start_type,
            account=account,
            password=password,
            description=description,
        )
    if normalized == "uninstall":
        return run_uninstall(name)
    return run_set(
        name,
        start_type=start_type,
        display_name=display_name or None,
        description=description or None,
    )
