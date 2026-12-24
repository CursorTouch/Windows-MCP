"""A command that is too long for a command line runs like a short one.

PowerShell gets the command as an argument, and Windows limits a command line to 32,767
characters. A command of more than about 12,100 characters failed with "FileNotFoundError:
[WinError 206] The filename or extension is too long", for example one that writes a file
of a few hundred lines with a here-string.
"""

import operator
import subprocess
import sys

import pytest

from windows_mcp.powershell import service
from windows_mcp.powershell.service import PowerShellExecutor
from windows_mcp.powershell.utils import ps_quote

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows command lines")

both_shells = pytest.mark.parametrize(
    "shell", [None, "powershell"], ids=["default-shell", "windows-powershell"]
)

# A comment that makes any command too long for a command line.
PADDING = "\n#" + "x" * 13_000


def _run(command: str, shell: str | None) -> tuple[str, int]:
    return PowerShellExecutor.execute_command(
        command, timeout=60, shell=shell, combine=operator.add
    )


@both_shells
def test_long_text_is_written_unchanged(tmp_path, shell):
    target = tmp_path / "notes.txt"
    text = "\n".join(f"{n}: caf\u00e9 \u4e16\u754c \U0001f389 'quoted' $name" for n in range(1_000))
    command = f"[IO.File]::WriteAllText({ps_quote(str(target))}, @'\n{text}\n'@)"
    assert _run(command, shell) == ("", 0)
    assert target.read_bytes().decode("utf-8") == text


@both_shells
@pytest.mark.parametrize(
    ("command", "status"),
    [
        ("[pscustomobject]@{Name = 'a'}; cmd /c exit 5", 1),
        ("'a'\nGet-Item C:\\no-such-item\nreturn", 1),
        ("if ($MyInvocation.InvocationName -ne '.') { 'main'; exit 5 }", 5),
        ("$ErrorActionPreference = 'Stop'\n[int]::Parse('x')\n'not reached'", 1),
        ("'a'\nif ($true) { 'b' } }", 1),
        ("cmd /c set WINDOWS_MCP_COMMAND", 1),
    ],
    ids=[
        "program-that-fails",
        "return-after-an-error",
        "exit-code",
        "terminating-error",
        "syntax-error",
        "environment-of-a-program",
    ],
)
def test_long_command_ends_like_a_short_one(command, status, shell):
    short = _run(command, shell)
    assert short[1] == status
    assert _run(command + PADDING, shell) == short


def test_commands_that_fit_stay_on_the_command_line(monkeypatch):
    calls = []

    def run(args, **kwargs):
        calls.append((len(subprocess.list2cmdline(args)), kwargs["env"]))
        return subprocess.CompletedProcess(args, 0, b"", b"")

    monkeypatch.setattr(service, "run_with_graceful_timeout", run)
    for length in range(12_000, 12_300):
        PowerShellExecutor.execute_command("x" * length)

    fitting = [length for length, env in calls if "WINDOWS_MCP_COMMAND_0" not in env]
    assert 0 < len(fitting) < len(calls)
    assert 32_760 < max(fitting) < 32_767
    assert max(length for length, _ in calls) < 32_767


def test_variables_stay_within_their_limit():
    command = "\U0001f389" * 50_000  # two UTF-16 code units each
    variables = service._command_variables(command)
    assert "".join(variables.values()) == command
    assert max(len(value.encode("utf-16-le")) // 2 for value in variables.values()) < 32_700
