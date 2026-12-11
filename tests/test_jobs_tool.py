"""Background jobs: start a command, read it later, kill it."""

import asyncio
import re
import time
from collections.abc import Callable

import pytest

from windows_mcp.jobs import service
from windows_mcp.tools import job as job_tool


class FakeMCP:
    def __init__(self) -> None:
        self.tools: dict[str, Callable] = {}

    def tool(self, *, name: str, **kwargs: object) -> Callable:
        def decorator(func: Callable) -> Callable:
            self.tools[name] = func
            return func

        return decorator


def _start(command: str) -> str:
    message = service.start_job(command)
    return re.search(r"Started job (\w+)", message).group(1)


def _wait_for_exit(job_id: str, timeout: float = 30.0) -> str:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        text = service.job_status(job_id)
        if "state: exited" in text:
            return text
        time.sleep(0.1)
    raise AssertionError("job did not exit: " + service.job_status(job_id))


def test_a_job_runs_and_reports_its_output_and_exit_code() -> None:
    job_id = _start("Write-Output 'job-ok'")

    text = _wait_for_exit(job_id)

    assert "exit code 0" in text
    assert "job-ok" in text


def test_status_with_an_offset_returns_only_what_is_new() -> None:
    job_id = _start(
        "Write-Output 'first'; Start-Sleep -Milliseconds 900; Write-Output 'second'"
    )
    deadline = time.monotonic() + 20
    offset = 0
    while time.monotonic() < deadline:
        first = service.job_status(job_id)
        match = re.search(r"next offset (\d+)", first)
        if match and int(match.group(1)) > 0:
            offset = int(match.group(1))
            break
        time.sleep(0.05)
    assert offset > 0, "the job produced no output to read: " + first
    _wait_for_exit(job_id)

    later = service.job_status(job_id, offset=offset)
    body = later.split("\n\n", 1)[1] if "\n\n" in later else ""

    assert "second" in body
    assert "first" not in body


def test_kill_ends_a_long_running_job() -> None:
    job_id = _start("Start-Sleep -Seconds 60")

    message = service.kill_job(job_id)

    assert "Killed job" in message
    assert "state: exited" in service.job_status(job_id)


def test_list_jobs_names_the_jobs_this_server_started() -> None:
    job_id = _start("Write-Output 'listed'")
    _wait_for_exit(job_id)

    assert job_id in service.list_jobs()


def test_an_unknown_job_is_reported_not_raised() -> None:
    assert "No job" in service.job_status("does-not-exist")
    assert "No job" in service.kill_job("does-not-exist")


def test_start_requires_a_command_through_the_tool() -> None:
    mcp = FakeMCP()
    job_tool.register(mcp, get_desktop=lambda: None, get_analytics=lambda: None)

    with pytest.raises(ValueError, match="needs command"):
        asyncio.run(mcp.tools["Job"](mode="start"))
