"""Scripts that begin with "using", "param" or "[CmdletBinding()]" run.

PowerShell only accepts these before any other statement. The statements that make the output
UTF-8 were put in front of the command, so "using namespace" and "[CmdletBinding()]" were
syntax errors and "param" was looked up as a command.
"""

import operator
import sys

import pytest

from windows_mcp.powershell import service
from windows_mcp.powershell.service import PowerShellExecutor

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="PowerShell")

both_shells = pytest.mark.parametrize(
    "shell", [None, "powershell"], ids=["default-shell", "windows-powershell"]
)

# A comment that makes any command too long for a command line.
PADDING = "\n#" + "x" * 13_000

USING = "using namespace System.IO\n"
BINDING = "[CmdletBinding(SupportsShouldProcess)]\nparam([string]$Name = 'caf\u00e9')\n"


@both_shells
@pytest.mark.parametrize("padding", ["", PADDING], ids=["short", "long"])
@pytest.mark.parametrize(
    ("command", "expected", "status"),
    [
        (USING + "[Path]::GetFileName('C:\\a\\caf\u00e9.txt')", "caf\u00e9.txt", 0),
        ("using namespace System.IO; [Path]::GetFileName('C:\\a\\b')", "b", 0),
        ("param([string]$Name = 'x')\n\"name=$Name\"", "name=x", 0),
        (BINDING + '"name=$Name"', "name=caf\u00e9", 0),
        (
            "<# help #>\n# more\n" + USING + BINDING + "[Path]::Combine('a', $Name)",
            "a\\caf\u00e9",
            0,
        ),
        (BINDING + "begin { 'b' }\nprocess { 'p' }\nend { 'e' }", "b p e", 0),
        (BINDING + "$Name\nexit 5", "caf\u00e9", 5),
        (BINDING + "$Name\ncmd /c exit 5", "caf\u00e9", 1),
    ],
    ids=[
        "using",
        "using-on-one-line",
        "param",
        "cmdletbinding",
        "comments-using-and-param",
        "named-blocks",
        "exit-code",
        "program-that-fails",
    ],
)
def test_script_header_is_accepted(command, expected, status, padding, shell):
    output, returned = PowerShellExecutor.execute_command(
        command + padding, timeout=60, shell=shell, combine=operator.add
    )
    assert (output.split(), returned) == (expected.split(), status)


@both_shells
def test_syntax_error_after_a_header_is_reported(shell):
    output, status = PowerShellExecutor.execute_command(
        USING + "if ($true) { 'b' } }", timeout=60, shell=shell, combine=operator.add
    )
    assert status == 1
    assert "Unexpected token '}'" in output


@both_shells
@pytest.mark.parametrize("header", [USING, "param($a)\n"], ids=["using", "param"])
def test_error_gives_the_line_in_the_script(header, shell):
    output, status = PowerShellExecutor.execute_command(
        header + "'a'\nGet-Item C:\\no-such-item", timeout=60, shell=shell, combine=operator.add
    )
    assert status == 1
    assert "At line:3 " in output or "   3 | " in output


@pytest.mark.parametrize(
    ("command", "header"),
    [
        ("Using  module Foo", True),
        ("\r\n  param ($a)", True),
        ("[OutputType([string])] [CmdletBinding()] param()", True),
        ("[Console]::WriteLine('a')", False),
        ("Get-Item . # using namespace", False),
        ("parameters", False),
        ("<# param()", False),
        ("#" * 50_000, False),
        ("", False),
    ],
)
def test_header_detection(command, header):
    assert bool(service._SCRIPT_HEADER.match(command)) is header
