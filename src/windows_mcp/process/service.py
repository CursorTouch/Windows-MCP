import time
from typing import Literal

from windows_mcp.process.snapshot import query_processes

__all__ = ["list_processes", "kill_process"]

#: Window over which CPU usage is measured. A process only reports the CPU time
#: it has used since it started, so usage takes two readings.
CPU_SAMPLE_SECONDS = 0.25


def _filter_by_name(procs: list[dict], name: str) -> list[dict]:
    """Keep the processes whose name contains *name* (optionally without ".exe")."""
    query = name.strip().lower()
    stem = query.removesuffix(".exe")
    return [p for p in procs if stem and stem in p["name"].lower()]


def list_processes(
    name: str | None = None,
    sort_by: Literal["memory", "cpu", "name"] = "memory",
    limit: int = 20,
) -> str:
    # A slice with limit 0 is empty and a negative one drops processes from the
    # end, so these said "No processes found." or left out the last few.
    if limit < 1:
        raise ValueError(f"limit must be at least 1, got {limit}")

    from tabulate import tabulate

    before = query_processes()
    started_at = time.perf_counter()
    time.sleep(CPU_SAMPLE_SECONDS)
    after = query_processes()
    elapsed = time.perf_counter() - started_at

    procs = []
    for pid, p in after.items():
        # PID 0 is the System Idle Process: its "CPU" is idle time summed over
        # every core, so it would top any CPU ranking. It is not a real process.
        if pid == 0:
            continue
        # Skip a process that started in between, also one that reused a PID.
        earlier = before.get(pid)
        if earlier is None or earlier.create_time != p.create_time:
            continue
        procs.append(
            {
                "pid": pid,
                "name": p.name or "Unknown",
                "cpu": max(0.0, p.cpu_seconds - earlier.cpu_seconds) / elapsed * 100,
                "mem_mb": round(p.rss / (1024 * 1024), 1),
            }
        )
    if name:
        procs = _filter_by_name(procs, name)
    sort_key = {
        "memory": lambda x: x["mem_mb"],
        "cpu": lambda x: x["cpu"],
        "name": lambda x: x["name"].lower(),
    }
    procs.sort(key=sort_key.get(sort_by, sort_key["memory"]), reverse=(sort_by != "name"))
    total = len(procs)
    procs = procs[:limit]
    if not procs:
        return f"No processes found{f' matching {name}' if name else ''}."
    table = tabulate(
        [[p["pid"], p["name"], f"{p['cpu']:.1f}%", f"{p['mem_mb']:.1f} MB"] for p in procs],
        headers=["PID", "Name", "CPU%", "Memory"],
        tablefmt="simple",
    )
    if len(procs) < total:
        shown = f"{len(procs)} of {total} shown, raise limit to see more"
    else:
        shown = f"{total} shown"
    return f"Processes ({shown}):\n{table}"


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
    denied = []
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
        # process_iter() remembers the processes of the previous call. When Windows had given
        # the PID of one of them to a new program, that program was looked up under the old
        # name, or taken for one that had ended, and kept running.
        psutil.process_iter.cache_clear()
        for p in psutil.process_iter(["pid", "name"]):
            if not p.info["name"] or p.info["name"].lower() not in targets:
                continue
            process = f"{p.info['name']} (PID {p.info['pid']})"
            if p.info["pid"] in server_pids:
                skipped.append(process)
                continue
            try:
                if force:
                    p.kill()
                else:
                    p.terminate()
                killed.append(process)
            except psutil.NoSuchProcess:
                continue
            except psutil.AccessDenied:
                denied.append(process)
    note = f"Skipped (runs this Windows-MCP server): {', '.join(skipped)}." if skipped else ""
    if not killed and not denied:
        other = "other " if skipped else ""
        missing = f'No {other}process matching "{name}" found.'
        return f"{note} {missing}" if note else missing
    lines = []
    if killed:
        lines.append(f"{'Force killed' if force else 'Terminated'}: {', '.join(killed)}")
    if denied:
        lines.append(f"Access denied to kill {', '.join(denied)}. Try running as administrator.")
    if note:
        lines.append(note)
    return "\n".join(lines)
