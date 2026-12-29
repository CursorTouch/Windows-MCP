"""Background PowerShell jobs: start, poll, list and kill through the PowerShell tool."""

import asyncio
import os
import re
import subprocess
import threading
import time
from collections.abc import Callable

import pytest

from windows_mcp.powershell import jobs
from windows_mcp.tools import shell as shell_module


@pytest.fixture(autouse=True)
def isolated_jobs(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(
        jobs, "_prepare_env", lambda: {"PATH": "/bin", "SystemRoot": "C:\\Windows"}
    )
    monkeypatch.setattr(jobs, "_resolve_shell", lambda shell, env: "/bin/pwsh")
    monkeypatch.setattr(jobs, "_process_create_time", lambda pid: 1000.0)
    jobs._JOBS.clear()
    jobs._PROCESSES.clear()
    yield
    jobs._JOBS.clear()
    jobs._PROCESSES.clear()


class FakeProcess:
    def __init__(self, args, **kwargs):
        self.args = args
        self.kwargs = kwargs
        self.pid = 4242
        self.returncode = 0
        kwargs["stdout"].write(b"job-ok\n")
        kwargs["stderr"].write(b"")

    def wait(self):
        return self.returncode

    def poll(self):
        return self.returncode


class RunningProcess(FakeProcess):
    def __init__(self, args, **kwargs):
        super().__init__(args, **kwargs)
        self.returncode = None
        self._finished = threading.Event()

    def wait(self):
        self._finished.wait(5)
        return self.returncode or 0

    def poll(self):
        return self.returncode

    def finish(self, code: int) -> None:
        self.returncode = code
        self._finished.set()


@pytest.fixture
def fake_popen(monkeypatch):
    calls = []

    def popen(args, **kwargs):
        process = FakeProcess(args, **kwargs)
        calls.append(process)
        return process

    monkeypatch.setattr(jobs.subprocess, "Popen", popen)
    return calls


def _job_id(message: str) -> str:
    match = re.search(r"Started job (\w+)", message)
    assert match, message
    return match.group(1)


def test_start_job_runs_detached_and_status_reads_output(fake_popen):
    message = jobs.start_job("Write-Output 'job-ok'")

    job_id = _job_id(message)
    assert "pid 4242" in message
    assert f'job_id="{job_id}"' in message
    assert len(fake_popen) == 1
    process = fake_popen[0]
    assert process.args[0] == "/bin/pwsh"
    assert process.args[1:4] == ["-NoProfile", "-NonInteractive", "-Command"]
    assert "WINDOWS_MCP_COMMAND_$i" in process.args[4]
    assert process.kwargs["env"]["WINDOWS_MCP_COMMAND_0"] == "Write-Output 'job-ok'"
    assert process.kwargs["stdin"] is subprocess.DEVNULL
    assert process.kwargs["cwd"]
    assert (jobs._job_dir(job_id) / "meta.json").is_file()

    text = jobs.job_status(job_id)
    assert "state: exited (exit code 0)" in text
    assert "job-ok" in text
    assert "next offset 7" in text


def test_status_with_offset_returns_only_new_output(fake_popen):
    job_id = _job_id(jobs.start_job("Write-Output 'first'"))
    first = jobs.job_status(job_id)
    offset = int(re.search(r"next offset (\d+)", first).group(1))

    (jobs._job_dir(job_id) / "stdout.log").write_bytes(b"job-ok\nsecond\n")
    later = jobs.job_status(job_id, offset=offset)
    body = later.split("\n\n", 1)[1] if "\n\n" in later else ""

    assert "job-ok" not in body
    assert "second" in body
    assert "next offset 14" in later


def _record(job_id: str, **overrides):
    directory = jobs._job_dir(job_id)
    directory.mkdir(parents=True, exist_ok=True)
    record = {
        "job_id": job_id,
        "name": "",
        "command": "big",
        "cwd": ".",
        "pid": 1,
        "pid_created_at": 1000.0,
        "started_at": 0,
        "exit_code": 0,
        "finished_at": 0,
        "stdout": str(directory / "stdout.log"),
        "stderr": str(directory / "stderr.log"),
    }
    record.update(overrides)
    (directory / "stdout.log").write_bytes(b"")
    (directory / "stderr.log").write_bytes(b"")
    jobs._persist(record)
    return record


def test_status_caps_a_large_answer():
    job_id = "abcdef123456"
    record = _record(job_id)
    (jobs._job_dir(job_id) / "stdout.log").write_bytes(b"x" * 5000)
    jobs._JOBS[job_id] = record

    text = jobs.job_status(job_id, max_output=500)

    body = text.split("\n\n", 1)[1]
    assert "bytes left out" in text
    assert "Pass offset=0" in text
    assert "characters omitted" not in text
    assert "Re-run the command" not in text
    assert len(body) <= 500
    assert len(text) < 1000


def test_status_without_offset_shows_head_and_tail_of_a_long_log():
    job_id = "abcdef123459"
    record = _record(job_id)
    content = b"START\n" + b"x" * 500 + b"\nEND\n"
    (jobs._job_dir(job_id) / "stdout.log").write_bytes(content)
    jobs._JOBS[job_id] = record

    text = jobs.job_status(job_id, max_output=300)

    assert "START" in text
    assert "END" in text
    assert "bytes left out" in text
    assert "Pass offset=0" in text
    assert f"next offset {len(content)}" in text


def test_status_without_offset_shows_the_real_end_of_a_growing_log():
    job_id = "abcdef12345c"
    record = _record(job_id)
    output = jobs._job_dir(job_id) / "stdout.log"
    output.write_bytes(b"HEAD\n" + b"line\n" * 200 + b"TAIL1\n")
    jobs._JOBS[job_id] = record

    first = jobs.job_status(job_id, max_output=100)
    assert "HEAD" in first
    assert "TAIL1" in first

    output.write_bytes(output.read_bytes() + b"more\n" * 100 + b"TAIL2\n")
    second = jobs.job_status(job_id, max_output=100)
    assert "HEAD" in second
    assert "TAIL2" in second
    assert "TAIL1" not in second
    assert f"next offset {output.stat().st_size}" in second


def test_status_preview_cuts_multibyte_text_at_character_boundaries():
    job_id = "abcdef12345d"
    record = _record(job_id)
    content = "HEAD\n" + "中文🙂" * 100 + "\nEND\n"
    (jobs._job_dir(job_id) / "stdout.log").write_bytes(content.encode("utf-8"))
    jobs._JOBS[job_id] = record

    text = jobs.job_status(job_id, max_output=108)
    body = text.split("\n\n", 1)[1]

    assert "HEAD" in text
    assert "END" in text
    assert "bytes left out" in text
    assert "\ufffd" not in text
    assert len(body) <= 108
    text.encode("utf-8")


def test_read_log_preview_never_exceeds_max_output():
    job_id = "abcdef12345e"
    record = _record(job_id)
    content = b"HEAD\n" + b"x" * 5000 + b"\nEND\n"
    output = jobs._job_dir(job_id) / "stdout.log"
    output.write_bytes(content)
    jobs._JOBS[job_id] = record

    marker_len = len(
        f"\n...[{len(content):,} bytes left out. Pass offset=0 to page through the whole log.]...\n"
    )
    limits = (
        1,
        2,
        3,
        4,
        5,
        6,
        7,
        10,
        20,
        50,
        61,
        marker_len,
        marker_len + 1,
        marker_len + 2,
        marker_len + 3,
        100,
        300,
        500,
        2000,
    )
    for limit in limits:
        preview, next_offset, total = jobs._read_log_preview(output, limit)
        assert len(preview) <= limit, f"max_output={limit}: got {len(preview)} chars"
        assert next_offset == len(content)
        assert total == len(content)
        if limit < 5:
            assert preview == content[:limit].decode("utf-8")
        elif limit < marker_len + 2:
            assert "..." in preview
            assert "bytes left out" not in preview
        else:
            assert "bytes left out" in preview
            head_part, marker_part, tail_part = re.fullmatch(
                r"(.*?)(\n\.\.\.\[[\d,]+ bytes left out\. Pass offset=0 to page through the whole log\.\]\.\.\.\n)(.*)",
                preview,
                re.DOTALL,
            ).groups()
            reported = int(re.search(r"\[([\d,]+) bytes", marker_part).group(1).replace(",", ""))
            assert reported == len(content) - len(head_part.encode("utf-8")) - len(
                tail_part.encode("utf-8")
            )


def test_read_log_preview_multibyte_and_invalid_utf8_budgets():
    job_id = "abcdef12345f"
    record = _record(job_id)
    output = jobs._job_dir(job_id) / "stdout.log"
    content = ("HEAD\n" + "中文🙂" * 100 + "\nEND\n").encode("utf-8")
    output.write_bytes(content)
    jobs._JOBS[job_id] = record

    marker_len = len(
        f"\n...[{len(content):,} bytes left out. Pass offset=0 to page through the whole log.]...\n"
    )
    for limit in (1, 2, 3, 4, 5, 6, 10, 20, 61, marker_len + 1, marker_len + 2, 100, 108, 200):
        preview, next_offset, total = jobs._read_log_preview(output, limit)
        assert len(preview) <= limit, f"max_output={limit}: got {len(preview)} chars"
        assert "\ufffd" not in preview
        preview.encode("utf-8")
        assert next_offset == len(content)
        assert total == len(content)
        if limit >= marker_len + 2:
            assert "bytes left out" in preview
        elif limit >= 5:
            assert "..." in preview
            assert "bytes left out" not in preview

    invalid = b"\xffabcd" + b"x" * 100
    output.write_bytes(invalid)
    inv_marker_len = len(
        f"\n...[{len(invalid):,} bytes left out. Pass offset=0 to page through the whole log.]...\n"
    )
    preview, next_offset, total = jobs._read_log_preview(output, inv_marker_len + 2)
    assert len(preview) <= inv_marker_len + 2
    assert f"[{len(invalid) - 2:,} bytes left out." in preview
    assert next_offset == len(invalid)
    assert total == len(invalid)

    split_invalid = b"\xc3(abc" + b"x" * 100
    output.write_bytes(split_invalid)
    split_marker_len = len(
        f"\n...[{len(split_invalid):,} bytes left out. "
        "Pass offset=0 to page through the whole log.]...\n"
    )
    preview, next_offset, total = jobs._read_log_preview(output, split_marker_len + 2)
    assert len(preview) <= split_marker_len + 2
    assert f"[{len(split_invalid) - 2:,} bytes left out." in preview
    assert next_offset == len(split_invalid)
    assert total == len(split_invalid)

    for case in (b"\xc3\xffab" + b"x" * 100, b"\xc3\xc3\xa9a" + b"x" * 100):
        output.write_bytes(case)
        case_marker_len = len(
            f"\n...[{len(case):,} bytes left out. Pass offset=0 to page through the whole log.]...\n"
        )
        preview, next_offset, total = jobs._read_log_preview(output, case_marker_len + 2)
        assert len(preview) <= case_marker_len + 2
        assert f"[{len(case) - 2:,} bytes left out." in preview
        assert next_offset == len(case)
        assert total == len(case)


def test_status_without_offset_small_max_output_uses_short_marker():
    job_id = "abcdef123460"
    record = _record(job_id)
    content = b"HEAD\n" + b"x" * 500 + b"\nEND\n"
    (jobs._job_dir(job_id) / "stdout.log").write_bytes(content)
    jobs._JOBS[job_id] = record

    for limit in (1, 2, 3, 4, 5, 20, 50, 61):
        text = jobs.job_status(job_id, max_output=limit)
        body = text.split("\n\n", 1)[1]
        assert len(body) <= limit, f"max_output={limit}: got {len(body)} chars"
        if limit >= 5:
            assert "..." in body
            assert "bytes left out" not in body


def test_read_log_preview_zero_or_negative_disables_capping():
    job_id = "abcdef123461"
    record = _record(job_id)
    content = b"HEAD\n" + b"x" * 500 + b"\nEND\n"
    output = jobs._job_dir(job_id) / "stdout.log"
    output.write_bytes(content)
    jobs._JOBS[job_id] = record

    for limit in (0, -1):
        preview, next_offset, total = jobs._read_log_preview(output, limit)
        assert preview == content.decode("utf-8")
        assert next_offset == len(content)
        assert total == len(content)


def test_following_offsets_reads_every_byte_of_a_large_log():
    job_id = "abcdef123457"
    record = _record(job_id)
    content = b"".join(f"line {index}\n".encode() for index in range(1000))
    (jobs._job_dir(job_id) / "stdout.log").write_bytes(content)
    jobs._JOBS[job_id] = record

    offset = 0
    pieces = []
    while offset < len(content):
        text = jobs.job_status(job_id, offset=offset, max_output=100)
        assert "characters omitted" not in text
        header, _, body = text.partition("\n\n")
        assert body, text
        pieces.append(body)
        offset = int(re.search(r"next offset (\d+)", header).group(1))

    assert offset == len(content)
    assert "".join(pieces) == content.decode()


def test_status_reads_the_end_of_stderr():
    job_id = "abcdef12345a"
    record = _record(job_id)
    (jobs._job_dir(job_id) / "stderr.log").write_bytes(
        b"OLD ERROR\n" + b"progress\n" * 200 + b"FINAL ERROR\n"
    )
    jobs._JOBS[job_id] = record

    text = jobs.job_status(job_id, max_output=60)

    assert "FINAL ERROR" in text
    assert "OLD ERROR" not in text


def test_a_pid_created_at_another_time_is_not_the_job(monkeypatch):
    job_id = "abcdef12345b"
    record = _record(job_id, exit_code=None, pid=4242, pid_created_at=100.0)
    jobs._JOBS.clear()
    jobs._PROCESSES.clear()
    monkeypatch.setattr(jobs, "_process_create_time", lambda pid: 100.5)
    killed = []
    monkeypatch.setattr(jobs, "kill_command_tree", killed.append)

    text = jobs.job_status(job_id)

    assert "state: exited (exit code unknown)" in text
    assert "already exited" in jobs.kill_job(job_id)
    assert killed == []
    assert record["job_id"] == job_id


def test_invalid_job_ids_are_rejected():
    assert "No job" in jobs.job_status("../../escape")
    assert "No job" in jobs.kill_job("../../escape")
    assert "No job" in jobs.job_status("/absolute")


def test_status_survives_a_server_restart(fake_popen):
    job_id = _job_id(jobs.start_job("Write-Output 'kept'"))
    jobs._JOBS.clear()
    jobs._PROCESSES.clear()

    text = jobs.job_status(job_id)

    assert "kept" in text


def test_list_jobs_names_started_jobs(fake_popen):
    job_id = _job_id(jobs.start_job("Write-Output 'listed'"))

    assert job_id in jobs.list_jobs()


def test_kill_job_ends_the_process_tree(monkeypatch):
    calls = []

    def popen(args, **kwargs):
        process = RunningProcess(args, **kwargs)
        calls.append(process)
        return process

    monkeypatch.setattr(jobs.subprocess, "Popen", popen)
    job_id = _job_id(jobs.start_job("Start-Sleep -Seconds 60"))
    process = calls[0]
    killed = []
    monkeypatch.setattr(jobs, "kill_command_tree", killed.append)

    message = jobs.kill_job(job_id)
    process.finish(1)
    time.sleep(0.05)

    assert "Killed job" in message
    assert "and its child processes" not in message
    assert killed == [4242]
    assert "state: exited (exit code -1)" in jobs.job_status(job_id)


def test_a_stale_pid_is_not_reported_running_or_killed(monkeypatch):
    job_id = "abcdef123458"
    record = _record(
        job_id, exit_code=None, pid=4242, pid_created_at=100.0
    )
    jobs._JOBS.clear()
    jobs._PROCESSES.clear()
    monkeypatch.setattr(jobs, "_process_create_time", lambda pid: 999.0)
    killed = []
    monkeypatch.setattr(jobs, "kill_command_tree", killed.append)

    text = jobs.job_status(job_id)

    assert "state: exited (exit code unknown)" in text
    assert "already exited" in jobs.kill_job(job_id)
    assert killed == []
    assert record["job_id"] == job_id


def test_prune_keeps_running_jobs(monkeypatch):
    running_id, finished_old_id, finished_new_id = (
        "aaaaaaaaaaaa",
        "bbbbbbbbbbbb",
        "cccccccccccc",
    )
    records = {}
    for job_id, age in (
        (running_id, 1),
        (finished_old_id, 2),
        (finished_new_id, 3),
    ):
        record = _record(
            job_id,
            exit_code=None if job_id == running_id else 0,
            pid={"aaaaaaaaaaaa": 111, "bbbbbbbbbbbb": 222, "cccccccccccc": 333}[job_id],
        )
        records[job_id] = record
        os.utime(jobs._job_dir(job_id), (age, age))
    monkeypatch.setattr(
        jobs,
        "_process_create_time",
        lambda pid: 1000.0 if pid == 111 else None,
    )

    jobs._prune_jobs(keep=2)

    assert jobs._job_dir(running_id).is_dir()
    assert not jobs._job_dir(finished_old_id).exists()
    assert jobs._job_dir(finished_new_id).is_dir()


def test_unknown_job_is_reported_not_raised():
    assert "No job" in jobs.job_status("does-not-exist")
    assert "No job" in jobs.kill_job("does-not-exist")


class FakeMCP:
    def __init__(self) -> None:
        self.tools: dict[str, Callable] = {}

    def tool(self, *, name: str, **kwargs: object) -> Callable:
        def decorator(func: Callable) -> Callable:
            self.tools[name] = func
            return func

        return decorator


@pytest.fixture
def powershell_tool():
    mcp = FakeMCP()
    shell_module.register(mcp, get_desktop=lambda: None, get_analytics=lambda: None)
    return mcp.tools["PowerShell"]


def test_tool_background_starts_a_job(monkeypatch, powershell_tool):
    started = []
    monkeypatch.setattr(shell_module, "start_job", lambda command: started.append(command) or "Started job abc")

    result = asyncio.run(powershell_tool(command="sleep 60", background=True))

    assert result == "Started job abc"
    assert started == ["sleep 60"]


def test_tool_accepts_string_booleans(monkeypatch, powershell_tool):
    started = []
    killed = []
    monkeypatch.setattr(
        shell_module, "start_job", lambda command: started.append(command) or "started"
    )
    monkeypatch.setattr(
        shell_module, "kill_job", lambda job_id: killed.append(job_id) or "killed"
    )
    monkeypatch.setattr(shell_module, "job_status", lambda job_id, offset, max_output: "status")

    assert asyncio.run(powershell_tool(command="x", background="true")) == "started"
    assert asyncio.run(powershell_tool(job_id="abc", kill="false")) == "status"
    assert asyncio.run(powershell_tool(job_id="abc", kill="true")) == "killed"
    assert started == ["x"]
    assert killed == ["abc"]


def test_tool_job_id_polls_and_kills(monkeypatch, powershell_tool):
    calls = []
    monkeypatch.setattr(
        shell_module,
        "job_status",
        lambda job_id, offset, max_output: calls.append(("status", job_id, offset, max_output))
        or "status",
    )
    monkeypatch.setattr(
        shell_module, "kill_job", lambda job_id: calls.append(("kill", job_id)) or "killed"
    )

    assert asyncio.run(powershell_tool(job_id="abc", offset=5, max_output=100)) == "status"
    assert asyncio.run(powershell_tool(job_id="abc", kill=True)) == "killed"
    assert calls == [("status", "abc", 5, 100), ("kill", "abc")]


def test_tool_lists_jobs_without_a_command(monkeypatch, powershell_tool):
    monkeypatch.setattr(shell_module, "list_jobs", lambda: "No jobs.")
    assert asyncio.run(powershell_tool()) == "No jobs."


def test_tool_rejects_bad_background_combinations(powershell_tool):
    assert "requires command" in asyncio.run(powershell_tool(background=True))
    assert "requires job_id" in asyncio.run(powershell_tool(kill=True))
    assert "cannot be combined" in asyncio.run(
        powershell_tool(command="x", background=True, job_id="abc")
    )
