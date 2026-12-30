"""Background PowerShell jobs: start a command, poll it, kill it.

A job is a detached PowerShell process whose stdout and stderr are redirected to files
under %LOCALAPPDATA%\\windows-mcp\\jobs\\<id>\\, so a command that outlives the tool call
can still be read back. The registry is process-local; the files on disk are not, so a job
started before a server restart can still be inspected by id.
"""

from __future__ import annotations

import codecs
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from pathlib import Path
from typing import Any

import psutil

from windows_mcp.powershell.output import cap_output
from windows_mcp.powershell.service import (
    _prepare_env,
    _resolve_shell,
    _set_output_env,
    build_background_command_args,
)
from windows_mcp.powershell.utils import decode_clixml, kill_command_tree

DEFAULT_MAX_OUTPUT = 20000
MAX_KEPT_JOBS = 50
_JOB_ID = re.compile(r"^[0-9a-f]{12}$")
_STDERR_MAX_OUTPUT = 2000
_COMMAND_PREVIEW = 200

_JOBS: dict[str, dict[str, Any]] = {}
_PROCESSES: dict[str, subprocess.Popen] = {}
_LOCK = threading.Lock()
_PERSIST_LOCK = threading.Lock()


def _valid_job_id(job_id: str) -> bool:
    return isinstance(job_id, str) and _JOB_ID.fullmatch(job_id) is not None


def _job_root() -> Path:
    base = os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()
    return Path(base) / "windows-mcp" / "jobs"


def _job_dir(job_id: str) -> Path:
    if not _valid_job_id(job_id):
        raise ValueError("invalid job id")
    return _job_root() / job_id


def _meta_path(job_id: str) -> Path:
    return _job_dir(job_id) / "meta.json"


def _persist(record: dict[str, Any]) -> None:
    job_id = record["job_id"]
    if not _valid_job_id(job_id):
        return
    path = _meta_path(job_id)
    temporary = path.with_name(
        f"{path.name}.{threading.get_ident()}.{uuid.uuid4().hex[:8]}.tmp"
    )
    with _PERSIST_LOCK:
        try:
            temporary.write_text(json.dumps(record), encoding="utf-8")
            os.replace(temporary, path)
        except OSError:
            try:
                temporary.unlink()
            except OSError:
                pass


def _load(job_id: str) -> dict[str, Any] | None:
    if not _valid_job_id(job_id):
        return None
    with _LOCK:
        record = _JOBS.get(job_id)
        if record is not None:
            return record
    try:
        record = json.loads(_meta_path(job_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(record, dict) or record.get("job_id") != job_id:
        return None
    directory = _job_dir(job_id)
    for key in ("stdout", "stderr"):
        try:
            if Path(str(record[key])).parent != directory:
                return None
        except (KeyError, OSError):
            return None
    with _LOCK:
        _JOBS[job_id] = record
    return record


def _process_create_time(pid: int) -> float | None:
    try:
        return psutil.Process(pid).create_time()
    except (psutil.Error, ValueError):
        return None


def _job_is_running(record: dict[str, Any]) -> bool:
    with _LOCK:
        process = _PROCESSES.get(record.get("job_id"))
    if process is not None:
        return process.poll() is None
    try:
        pid = int(record["pid"])
        expected = record.get("pid_created_at")
    except (KeyError, TypeError, ValueError):
        return False
    if expected is None:
        return False
    try:
        expected = float(expected)
    except (TypeError, ValueError):
        return False
    actual = _process_create_time(pid)
    return actual is not None and actual == expected


def _refresh_exit_code(record: dict[str, Any]) -> int | None:
    with _LOCK:
        if record.get("exit_code") is not None:
            return record["exit_code"]
        process = _PROCESSES.get(record.get("job_id"))
    if process is None:
        return record.get("exit_code")
    code = process.poll()
    if code is None:
        return None
    with _LOCK:
        if record.get("exit_code") is None:
            record["exit_code"] = code
            record["finished_at"] = time.time()
            changed = True
        else:
            changed = False
    if changed:
        _persist(record)
    return record.get("exit_code")


def _reap(job_id: str, process: subprocess.Popen) -> None:
    code = process.wait()
    with _LOCK:
        record = _JOBS.get(job_id)
        if record is None or record.get("exit_code") is not None:
            return
        record["exit_code"] = code
        record["finished_at"] = time.time()
    _persist(record)


def _prune_jobs(keep: int = MAX_KEPT_JOBS) -> None:
    """Drop the oldest finished job directories so the log files cannot grow forever."""
    root = _job_root()
    if not root.is_dir():
        return
    directories = [child for child in root.iterdir() if child.is_dir()]
    if len(directories) <= keep:
        return
    finished = []
    for child in directories:
        record = _load(child.name)
        if record is None or not _job_is_running(record):
            finished.append(child)
    finished.sort(key=lambda child: child.stat().st_mtime)
    for child in finished[: len(directories) - keep]:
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

    env = _prepare_env()
    _set_output_env(env)
    shell = _resolve_shell(None, env)
    args = build_background_command_args(command, shell, env)

    workdir = os.path.expanduser(cwd) if cwd else os.path.expanduser("~")
    creationflags = 0
    if hasattr(subprocess, "CREATE_NO_WINDOW"):
        creationflags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP

    try:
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
    except BaseException:
        shutil.rmtree(directory, ignore_errors=True)
        raise

    record: dict[str, Any] = {
        "job_id": job_id,
        "name": name or "",
        "command": command,
        "cwd": workdir,
        "pid": process.pid,
        "pid_created_at": _process_create_time(process.pid),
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
        f'Poll it with job_id="{job_id}", offset=0; '
        f'end it with job_id="{job_id}", kill=True.'
    )


def _format_state(record: dict[str, Any]) -> str:
    code = _refresh_exit_code(record)
    if code is not None:
        return f"exited (exit code {code})"
    if _job_is_running(record):
        return "running"
    return "exited (exit code unknown)"


def _read_log_window(path: Path, offset: int, max_output: int) -> tuple[str, int, int]:
    """Read a bounded page of a job log from *offset*, returning text, next offset and total bytes."""
    try:
        total = path.stat().st_size
    except OSError:
        return "", offset, 0
    offset = max(0, min(offset, total))
    if offset >= total:
        return "", total, total
    if max_output <= 0:
        with open(path, "rb") as f:
            f.seek(offset)
            data = f.read()
    else:
        # Read at most max_output bytes, so the next offset follows everything
        # in this page. Reading more and cutting the middle out with cap_output
        # would skip that middle on the next offset.
        with open(path, "rb") as f:
            f.seek(offset)
            data = f.read(max(max_output, 4))
    final = offset + len(data) >= total
    decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
    text = decoder.decode(data, final=final)
    pending, _ = decoder.getstate()
    consumed = len(data) - len(pending)
    return text, offset + consumed, total


def _read_log_preview(path: Path, max_output: int) -> tuple[str, int, int]:
    """Return a first look at a job log: its beginning and its end, and the offset after it."""
    try:
        total = path.stat().st_size
    except OSError:
        return "", 0, 0
    if max_output <= 0 or total <= max_output:
        return _read_log_window(path, 0, max_output)
    if max_output < 5:
        head, _, _ = _read_log_window(path, 0, max_output)
        return head[:max_output], total, total

    def make_marker(left_out: int) -> str:
        return (
            f"\n...[{left_out:,} bytes left out. Pass offset=0 to page through the whole log.]...\n"
        )

    # Using the largest possible omission count gives an upper bound on the
    # marker length; the final marker can only be shorter.
    marker = make_marker(total)
    if len(marker) + 2 > max_output:
        marker = "..."
    budget = max_output - len(marker)
    head_budget = max(budget * 2 // 5, 1)
    tail_budget = budget - head_budget
    head, skipped, _ = _read_log_window(path, 0, head_budget)
    if len(head) > head_budget:
        # _read_log_window reads at least 4 bytes to avoid splitting a UTF-8
        # character; trim back to head_budget and align skipped with the bytes
        # that produced those characters.
        head = head[:head_budget]
        if marker != "...":
            with open(path, "rb") as f:
                raw = f.read(4)
            decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
            seen = 0
            skipped = 0
            for index, byte in enumerate(raw):
                piece = decoder.decode(bytes((byte,)), final=False)
                if not piece:
                    continue
                seen += len(piece)
                if seen > head_budget:
                    skipped = index
                    break
                pending, _ = decoder.getstate()
                skipped = index + 1 - len(pending)
                if seen == head_budget:
                    break
    tail = _read_tail(path, tail_budget)
    left_out = max(total - skipped - len(tail), 0)
    if marker != "...":
        marker = make_marker(left_out)
    return head + marker + tail.decode("utf-8", errors="replace"), total, total


def _read_tail(path: Path, byte_limit: int) -> bytes:
    """Read at most *byte_limit* bytes from the end of a file."""
    with open(path, "rb") as f:
        if byte_limit <= 0:
            return f.read()
        f.seek(0, os.SEEK_END)
        total = f.tell()
        start = max(0, total - byte_limit)
        f.seek(start)
        data = f.read()
    if start > 0:
        # Drop a partial UTF-8 character at the start of the tail slice.
        index = 0
        while index < len(data) and (data[index] & 0xC0) == 0x80:
            index += 1
        data = data[index:]
    return data


def job_status(
    job_id: str, offset: int | None = None, max_output: int = DEFAULT_MAX_OUTPUT
) -> str:
    """Return a job's state plus output; no *offset* gives a head-and-tail preview."""
    record = _load(job_id)
    if record is None:
        return f"No job {job_id}."

    output_path = Path(record["stdout"])
    if offset is None:
        chunk, next_offset, total = _read_log_preview(output_path, max_output)
    else:
        chunk, next_offset, total = _read_log_window(output_path, offset, max_output)
    command = str(record.get("command", ""))
    if len(command) > _COMMAND_PREVIEW:
        command = command[: _COMMAND_PREVIEW - 3] + "..."

    lines = [
        f"Job {job_id}" + (f" ({record['name']})" if record.get("name") else ""),
        f"  state: {_format_state(record)}",
        f"  pid: {record['pid']}  command: {command}",
        f"  output: {total} bytes total, next offset {next_offset}",
    ]
    error_path = Path(record["stderr"])
    try:
        stderr_limit = min(max_output, _STDERR_MAX_OUTPUT)
        raw = _read_tail(error_path, 0 if stderr_limit <= 0 else stderr_limit * 4 + 4)
        stderr = decode_clixml(raw.decode("utf-8", errors="replace")).strip()
    except OSError:
        stderr = ""
    if stderr:
        stderr_limit = min(max_output, _STDERR_MAX_OUTPUT)
        lines.append(
            "  stderr: " + cap_output(stderr, stderr_limit).replace("\n", "\n    ")
        )
    if chunk.strip():
        lines.append("")
        lines.append(chunk)
    elif total == 0:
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
    """End a running job and its console process tree."""
    record = _load(job_id)
    if record is None:
        return f"No job {job_id}."
    if _refresh_exit_code(record) is not None:
        return f"Job {job_id} already exited."
    if not _job_is_running(record):
        return f"Job {job_id} already exited."
    pid = int(record["pid"])
    kill_command_tree(pid)
    with _LOCK:
        if record.get("exit_code") is None:
            record["exit_code"] = -1
            record["finished_at"] = time.time()
    _persist(record)
    return f"Killed job {job_id} (pid {pid})."
