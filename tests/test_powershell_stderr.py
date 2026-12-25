"""The PowerShell tool returns what a command wrote to stderr along with its output.

``execute_command`` returned ``stdout or stderr``, so a command that had printed
anything lost its error text. The agent got "Status Code: 1" without a reason or,
when a cmdlet failed halfway through a script, status 0 and no sign of it.
"""

import subprocess
import sys

import pytest
from fastmcp import Client, FastMCP

from windows_mcp import registry
from windows_mcp.powershell import service
from windows_mcp.tools import shell as shell_module

PROGRESS_CLIXML = (
    b'#< CLIXML\r\n<Objs Version="1.1.0.1"><Obj S="progress" RefId="0">'
    b'<MS><I64 N="SourceId">1</I64></MS></Obj></Objs>'
)
PROGRESS_BAR = b"\r 10%\r 60%\r100%\r\nsaved\r\n"


@pytest.fixture
def command_writes(monkeypatch):
    """Make every command end with the given stdout, stderr and exit code (None: a timeout)."""

    def set_result(stdout: bytes, stderr: bytes, returncode: int | None = 0) -> None:
        def run(args, **kwargs):
            if returncode is None:
                raise subprocess.TimeoutExpired(args, 5, output=stdout, stderr=stderr)
            return subprocess.CompletedProcess(args, returncode, stdout, stderr)

        monkeypatch.setattr(service, "run_with_graceful_timeout", run)

    return set_result


async def _answer(command: str, **arguments: object) -> str:
    mcp = FastMCP(name="stderr-test")
    shell_module.register(mcp, get_desktop=lambda: None, get_analytics=lambda: None)
    async with Client(mcp) as client:
        result = await client.call_tool("PowerShell", {"command": command, **arguments})
    return result.content[0].text


@pytest.mark.parametrize(
    ("stdout", "stderr", "expected"),
    [
        (b"built\r\n", b"fatal: no remote\r\n", "built\n[stderr]\nfatal: no remote"),
        (b"built\r\n", b"", "built\r\n"),
        (b"", b"fatal: no remote\n", "fatal: no remote\n"),
        (b"\r\n", b"fatal: no remote\n", "fatal: no remote\n"),
        (b"built\r\n", PROGRESS_BAR, "built\n[stderr]\n100%\nsaved"),
        (b"built\r\n", PROGRESS_CLIXML, "built\r\n"),
        (
            b"built\r\n",
            "wsl: proxy ignored\r\n".encode("utf-16-le"),
            "built\n[stderr]\nwsl: proxy ignored",
        ),
    ],
    ids=[
        "both",
        "stdout-only",
        "stderr-only",
        "blank-stdout",
        "progress-bar",
        "progress-records-only",
        "utf-16-from-wsl",
    ],
)
@pytest.mark.parametrize("returncode", [0, 1])
async def test_answer_has_both_streams(command_writes, returncode, stdout, stderr, expected):
    command_writes(stdout, stderr, returncode)
    assert await _answer("build") == f"Response: {expected}\nStatus Code: {returncode}"


async def test_answer_of_a_timed_out_command_has_both_streams(command_writes):
    command_writes(b"downloading\r\n", PROGRESS_BAR, None)
    text = await _answer("download")
    assert "before the timeout:\ndownloading\n[stderr]\n100%\nsaved\nStatus Code: timed out" in text


async def test_many_errors_do_not_push_the_output_out(command_writes):
    # A search through protected folders can print more errors than results.
    found = [f"C:\\Windows\\logs\\{n:03}.log" for n in range(300)]
    errors = [f"Get-ChildItem : Access to the path '{n:03}' is denied." for n in range(1000)]
    command_writes("\r\n".join(found).encode(), "\r\n".join(errors).encode(), 1)
    text = await _answer("Get-ChildItem C:\\Windows -Recurse -Filter *.log")
    output, _, stderr = text.partition("\n[stderr]\n")
    assert output.removeprefix("Response: ").splitlines() == found
    assert errors[0] in stderr and errors[-1] in stderr
    assert "characters omitted" in stderr
    assert len(text) < 20_100


async def test_errors_are_complete_when_everything_fits(command_writes):
    # Python's logging module writes to stderr by default.
    logged = [f"INFO row {n} copied to the backup folder" for n in range(200)]
    logged[90] = "ERROR disk quota exceeded"
    command_writes(b"200 rows\r\n", "\r\n".join(logged).encode())
    _, _, stderr = (await _answer("python backup.py")).partition("\n[stderr]\n")
    assert stderr.removesuffix("\nStatus Code: 0").splitlines() == logged


@pytest.mark.parametrize("max_output", [0, -1])
async def test_errors_are_complete_when_the_limit_is_off(command_writes, max_output):
    command_writes(b"x" * 30_000, b"y" * 30_000, 1)
    text = await _answer("noisy", max_output=max_output)
    assert text == f"Response: {'x' * 30_000}\n[stderr]\n{'y' * 30_000}\nStatus Code: 1"


async def test_elevation_hint_is_given_when_the_command_printed_something(
    command_writes, monkeypatch
):
    monkeypatch.setattr(service, "is_elevated", lambda: False)
    command_writes(b"Stopping service\r\n", b"Stop-Service : Access is denied\r\n", 1)
    assert "HINT: This command may require an elevated" in await _answer("Stop-Service x")


def test_registry_value_is_read_from_stdout_alone(command_writes):
    # The tools that parse the output of their own command do not get stderr in it.
    command_writes(b"String\r\nblue\r\n", b"WARNING: slow provider\r\n")
    assert registry.get_value("HKCU:\\Software\\App", "Color").endswith("= blue")


@pytest.mark.skipif(sys.platform != "win32", reason="runs PowerShell")
async def test_cmdlet_that_fails_halfway_is_reported():
    command = "Get-Item 'C:\\windows-mcp-no-such-item'; Write-Output 'Backup done'"
    text = await _answer(command, timeout=60)
    assert text.startswith("Response: Backup done\n[stderr]\n")
    assert "C:\\windows-mcp-no-such-item" in text
    assert text.endswith("\nStatus Code: 0")
