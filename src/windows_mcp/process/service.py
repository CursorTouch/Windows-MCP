import time
from typing import Literal


__all__ = ["list_processes", "kill_process"]

#: Window over which CPU usage is measured. psutil's ``cpu_percent()`` reports
#: usage since the previous call on the same process, and a meaningless 0.0 on
#: the first one, so a single pass shows every process idle.
CPU_SAMPLE_SECONDS = 0.25


def _filter_by_name(procs: list[dict], name: str) -> list[dict]:
    """Keep the processes whose name contains *name*, or fuzzy matches when none does.

    A fuzzy score alone lets unrelated names through ("svchost.exe" scores
    above 60 against "chrome.exe" on the shared ".exe"), and the extra rows
    push the real matches past *limit*. Fuzzy matching stays as the fallback
    for a misspelled name.
    """
    query = name.strip().lower()
    stem = query.removesuffix(".exe")
    exact = [p for p in procs if stem and stem in p["name"].lower()]
    if exact:
        return exact
    from thefuzz import fuzz

    return [p for p in procs if fuzz.partial_ratio(query, p["name"].lower()) > 60]


def list_processes(
    name: str | None = None,
    sort_by: Literal["memory", "cpu", "name"] = "memory",
    limit: int = 20,
) -> str:
    # A slice with limit 0 is empty and a negative one drops processes from the
    # end, so these said "No processes found." or left out the last few.
    if limit < 1:
        raise ValueError(f"limit must be at least 1, got {limit}")

    import psutil
    from tabulate import tabulate

    candidates = []
    for p in psutil.process_iter(["pid", "name", "memory_info"]):
        # PID 0 is the System Idle Process: its "CPU" is idle time summed over
        # every core, so it would top any CPU ranking. It is not a real process.
        if p.info["pid"] == 0:
            continue
        try:
            p.cpu_percent(None)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
        candidates.append(p)
    time.sleep(CPU_SAMPLE_SECONDS)

    procs = []
    for p in candidates:
        try:
            info = p.info
            mem_mb = info["memory_info"].rss / (1024 * 1024) if info["memory_info"] else 0
            try:
                cpu = p.cpu_percent(None)
            except psutil.AccessDenied:
                cpu = 0
            procs.append(
                {
                    "pid": info["pid"],
                    "name": info["name"] or "Unknown",
                    "cpu": cpu or 0,
                    "mem_mb": round(mem_mb, 1),
                }
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    if name:
        procs = _filter_by_name(procs, name)
    sort_key = {
        "memory": lambda x: x["mem_mb"],
        "cpu": lambda x: x["cpu"],
        "name": lambda x: x["name"].lower(),
    }
    procs.sort(key=sort_key.get(sort_by, sort_key["memory"]), reverse=(sort_by != "name"))
    procs = procs[:limit]
    if not procs:
        return f"No processes found{f' matching {name}' if name else ''}."
    table = tabulate(
        [[p["pid"], p["name"], f"{p['cpu']:.1f}%", f"{p['mem_mb']:.1f} MB"] for p in procs],
        headers=["PID", "Name", "CPU%", "Memory"],
        tablefmt="simple",
    )
    return f"Processes ({len(procs)} shown):\n{table}"


def _server_pids() -> set[int]:
    """Return the PIDs whose end would end this server.

    That is the server's own process and the launchers above it with the same
    name: a virtual environment's python.exe starts the real interpreter, also
    python.exe, and ends it when it exits.
    """
    import psutil

    pids: set[int] = set()
    try:
        server = psutil.Process()
        pids = {server.pid}
        server_name = server.name().lower()
        for parent in server.parents():
            if parent.name().lower() != server_name:
                break
            pids.add(parent.pid)
    except psutil.Error:
        pass
    return pids


def kill_process(
    name: str | None = None, pid: int | None = None, force: bool = False
) -> str:
    import psutil

    if pid is None and name is None:
        return "Error: Provide either pid or name parameter for kill mode."
    # name="python" matched the server's own python.exe, so the call ended the
    # server: no answer came back, and the processes after it were left running.
    server_pids = _server_pids()
    killed = []
    skipped = []
    if pid is not None:
        if pid in server_pids:
            return (
                f"PID {pid} runs this Windows-MCP server; ending it would end the server. "
                "Nothing was terminated."
            )
        try:
            p = psutil.Process(pid)
            pname = p.name()
            if force:
                p.kill()
            else:
                p.terminate()
            killed.append(f"{pname} (PID {pid})")
        except psutil.NoSuchProcess:
            return f"No process with PID {pid} found."
        except psutil.AccessDenied:
            return f"Access denied to kill PID {pid}. Try running as administrator."
    else:
        # psutil reports image names with their extension ("notepad.exe"). Also accept
        # the name without it ("notepad"), as Get-Process and Stop-Process take it.
        wanted = name.lower()
        targets = {wanted} if wanted.endswith(".exe") else {wanted, f"{wanted}.exe"}
        for p in psutil.process_iter(["pid", "name"]):
            try:
                if p.info["name"] and p.info["name"].lower() in targets:
                    if p.info["pid"] in server_pids:
                        skipped.append(f"{p.info['name']} (PID {p.info['pid']})")
                        continue
                    if force:
                        p.kill()
                    else:
                        p.terminate()
                    killed.append(f"{p.info['name']} (PID {p.info['pid']})")
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
    note = f"Skipped (runs this Windows-MCP server): {', '.join(skipped)}." if skipped else ""
    if not killed:
        other = "other " if skipped else ""
        missing = f'No {other}process matching "{name}" found or access denied.'
        return f"{note} {missing}" if note else missing
    result = f"{'Force killed' if force else 'Terminated'}: {', '.join(killed)}"
    return f"{result}\n{note}" if note else result
