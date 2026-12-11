"""Background jobs — start a PowerShell command, poll it, kill it.

A job is a detached PowerShell process whose stdout and stderr are redirected to files
under %LOCALAPPDATA%\\windows-mcp\\jobs\\<id>\\, so a command that outlives the tool call
can still be read back. The registry is process-local; the files on disk are not, so a job
started before a server restart can still be inspected by id.
"""

from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from windows_mcp.powershell.service import _prepare_env, _resolve_shell
from windows_mcp.powershell.utils import check_pid_exists, decode_clixml, kill_command_tree

DEFAULT_MAX_OUTPUT = 20000

_JOBS: dict[str, dict[str, Any]] = {}
_PROCESSES: dict[str, subprocess.Popen] = {}
_LOCK = threading.Lock()


def _job_root() -> Path:
    base = os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()
    return Path(base) / "windows-mcp" / "jobs"


def _job_dir(job_id: str) -> Path:
    return _job_root() / job_id


def _meta_path(job_id: str) -> Path:
    return _job_dir(job_id) / "meta.json"


def _persist(record: dict[str, Any]) -> None:
    try:
        _meta_path(record["job_id"]).write_text(json.dumps(record), encoding="utf-8")
    except OSError:
        pass


def _load(job_id: str) -> dict[str, Any] | None:
    with _LOCK:
        record = _JOBS.get(job_id)
        if record is not None:
            return record
    try:
        record = json.loads(_meta_path(job_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    with _LOCK:
        _JOBS[job_id] = record
    return record


def _cap_output(text: str, max_output: int) -> str:
    """Keep the head and the tail: the tail usually holds the error and the summary."""
    if max_output <= 0 or len(text) <= max_output:
        return text
    if max_output < 5:
        return text[:max_output]
    marker = f"\n...[output truncated: {len(text) - max_output:,} characters omitted]...\n"
    budget = max_output - len(marker)
    head = max(budget * 2 // 5, 1)
    tail = budget - head
    return text[:head] + marker + text[-tail:]


def _reap(job_id: str, process: subprocess.Popen) -> None:
    code = process.wait()
    with _LOCK:
        record = _JOBS.get(job_id)
        if record is None:
            return
        record["exit_code"] = code
        record["finished_at"] = time.time()
    _persist(record)


MAX_KEPT_JOBS = 50


def _prune_jobs(keep: int = MAX_KEPT_JOBS) -> None:
    """Drop the oldest finished job directories so the log files cannot grow forever."""
    root = _job_root()
    if not root.is_dir():
        return
    directories = [child for child in root.iterdir() if child.is_dir()]
    if len(directories) <= keep:
        return
    directories.sort(key=lambda child: child.stat().st_mtime)
    for child in directories[: len(directories) - keep]:
        with _LOCK:
            _JOBS.pop(child.name, None)
            _PROCESSES.pop(child.name, None)
        shutil.rmtree(child, ignore_errors=True)


def start_job(command: str, cwd: str = "", name: str = "") -> str:
    """Launch *command* detached and return a one-line summary with its id."""
    _prune_jobs()
    job_id = uuid.uuid4().hex[:12]
    directory = _job_dir(job_id)
    directory.mkdir(parents=True, exist_ok=True)
    stdout_path = directory / "stdout.log"
    stderr_path = directory / "stderr.log"

    preamble = (
        "$OutputEncoding = [System.Text.Encoding]::UTF8; "
        "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; "
    )
    encoded = base64.b64encode((preamble + command).encode("utf-16le")).decode("ascii")
    env = _prepare_env()
    env["NO_COLOR"] = "1"
    shell = _resolve_shell(None, env)
    args = [shell, "-NoProfile"]
    if os.path.basename(shell).lower().replace(".exe", "") == "powershell":
        args.extend(["-OutputFormat", "Text"])
    args.extend(["-EncodedCommand", encoded])

    workdir = os.path.expanduser(cwd) if cwd else os.path.expanduser("~")
    creationflags = 0
    if hasattr(subprocess, "CREATE_NO_WINDOW"):
        creationflags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP

    with open(stdout_path, "wb") as out, open(stderr_path, "wb") as err:
        process = subprocess.Popen(
            args,
            cwd=workdir,
            stdin=subprocess.DEVNULL,
            stdout=out,
            stderr=err,
            env=env,
            creationflags=creationflags,
            close_fds=True,
        )

    record: dict[str, Any] = {
        "job_id": job_id,
        "name": name or "",
        "command": command,
        "cwd": workdir,
        "pid": process.pid,
        "started_at": time.time(),
        "exit_code": None,
        "finished_at": None,
        "stdout": str(stdout_path),
        "stderr": str(stderr_path),
    }
    with _LOCK:
        _JOBS[job_id] = record
        _PROCESSES[job_id] = process
    _persist(record)
    threading.Thread(target=_reap, args=(job_id, process), daemon=True).start()

    return (
        f"Started job {job_id} (pid {process.pid}) in {workdir}. "
        f"Poll it with mode=\"status\", job_id=\"{job_id}\", offset=0."
    )


def _format_state(record: dict[str, Any]) -> str:
    if record.get("exit_code") is None:
        # The reaper thread records the code, but a poll can land between the process
        # exiting and the thread waking up; ask the handle directly so a just-finished
        # job reports its code instead of "unknown".
        process = _PROCESSES.get(record["job_id"])
        if process is not None:
            code = process.poll()
            if code is not None:
                record["exit_code"] = code
                _persist(record)
    running = record.get("exit_code") is None and check_pid_exists(int(record["pid"]))
    if running:
        return "running"
    code = record.get("exit_code")
    return f"exited (exit code {code})" if code is not None else "exited (exit code unknown)"


def job_status(job_id: str, offset: int = 0, max_output: int = DEFAULT_MAX_OUTPUT) -> str:
    """Return a job's state plus the output after *offset* bytes."""
    record = _load(job_id)
    if record is None:
        return f"No job {job_id}."

    path = Path(record["stdout"])
    try:
        data = path.read_bytes()
    except OSError:
        data = b""
    offset = max(0, min(offset, len(data)))
    chunk = _cap_output(data[offset:].decode("utf-8", errors="replace"), max_output)
    next_offset = len(data)

    lines = [
        f"Job {job_id}" + (f" ({record['name']})" if record.get("name") else ""),
        f"  state: {_format_state(record)}",
        f"  pid: {record['pid']}  command: {record['command']}",
        f"  output: {len(data)} bytes total, next offset {next_offset}",
    ]
    error_path = Path(record["stderr"])
    try:
        stderr = decode_clixml(error_path.read_bytes().decode("utf-8", errors="replace")).strip()
    except OSError:
        stderr = ""
    if stderr:
        lines.append("  stderr: " + _cap_output(stderr, 2000).replace("\n", "\n    "))
    if chunk.strip():
        lines.append("")
        lines.append(chunk)
    elif len(data) == 0:
        lines.append("  (no output yet)")
    return "\n".join(lines)


def list_jobs() -> str:
    """List the jobs this server knows about, newest first."""
    with _LOCK:
        records = list(_JOBS.values())
    root = _job_root()
    if root.is_dir():
        known = {record["job_id"] for record in records}
        for child in root.iterdir():
            if child.is_dir() and child.name not in known:
                record = _load(child.name)
                if record is not None:
                    records.append(record)
    if not records:
        return "No jobs."
    records.sort(key=lambda item: item.get("started_at") or 0, reverse=True)
    lines = ["Job          State                        PID      Command"]
    for record in records:
        lines.append(
            f"{record['job_id']:<12} {_format_state(record):<28} "
            f"{str(record['pid']):<8} {record['command'][:60]}"
        )
    return "\n".join(lines)


def kill_job(job_id: str) -> str:
    """End a job and the process tree it started."""
    record = _load(job_id)
    if record is None:
        return f"No job {job_id}."
    pid = int(record["pid"])
    if record.get("exit_code") is not None or not check_pid_exists(pid):
        return f"Job {job_id} already exited."
    kill_command_tree(pid)
    record["exit_code"] = -1
    record["finished_at"] = time.time()
    _persist(record)
    return f"Killed job {job_id} (pid {pid}) and its child processes."
