"""Format session state and dispatch lock/minimize."""

from __future__ import annotations

from windows_mcp.session import api

MODES = {"status", "lock", "minimize_all"}
ALIASES = {
    "minimize": "minimize_all",
    "minimise": "minimize_all",
    "minimiseall": "minimize_all",
    "minimizeall": "minimize_all",
    "lock_screen": "lock",
    "lockscreen": "lock",
}


def run_status() -> str:
    state = api.status()
    return "\n".join(
        [
            f"session: {state.session_id}",
            f"user: {state.user or '-'}",
            f"state: {state.state}",
            f"desktop: {state.desktop or '-'}",
            f"interactive: {'yes' if state.interactive else 'no'}",
        ]
    )


def run_lock() -> str:
    try:
        api.lock_screen()
    except api.SessionError as exc:
        if exc.code == 5:
            raise api.SessionError(
                f"{exc} (the session must be interactive; a locked or disconnected "
                "session cannot be locked again from here)",
                5,
            ) from exc
        raise
    return "Locked the workstation. The user's password is required to unlock it."


def run_minimize_all() -> str:
    count = api.minimize_all()
    if not count:
        return "No windows to minimize."
    return f"Minimized {count} window{'s' if count != 1 else ''}."


def run(mode: str = "status") -> str:
    normalized = (mode or "status").strip().lower().replace("-", "_")
    normalized = ALIASES.get(normalized, normalized)
    if normalized not in MODES:
        raise ValueError("mode must be one of: status, lock, minimize_all")
    if normalized == "lock":
        return run_lock()
    if normalized == "minimize_all":
        return run_minimize_all()
    return run_status()
