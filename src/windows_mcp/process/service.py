import time
from typing import Literal

from windows_mcp.process.snapshot import query_processes

__all__ = ["list_processes", "kill_process"]

#: Window over which CPU usage is measured. A process only reports the CPU time
#: it has used since it started, so usage takes two readings.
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
    procs = procs[:limit]
    if not procs:
        return f"No processes found{f' matching {name}' if name else ''}."
    table = tabulate(
        [[p["pid"], p["name"], f"{p['cpu']:.1f}%", f"{p['mem_mb']:.1f} MB"] for p in procs],
        headers=["PID", "Name", "CPU%", "Memory"],
        tablefmt="simple",
    )
    return f"Processes ({len(procs)} shown):\n{table}"


def kill_process(
    name: str | None = None, pid: int | None = None, force: bool = False
) -> str:
    import psutil

    if pid is None and name is None:
        return "Error: Provide either pid or name parameter for kill mode."
    killed = []
    if pid is not None:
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
                    if force:
                        p.kill()
                    else:
                        p.terminate()
                    killed.append(f"{p.info['name']} (PID {p.info['pid']})")
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
    if not killed:
        return f'No process matching "{name}" found or access denied.'
    return f"{'Force killed' if force else 'Terminated'}: {', '.join(killed)}"
