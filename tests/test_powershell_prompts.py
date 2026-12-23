"""A command that asks for input fails at once instead of waiting or guessing.

Commands run in a hidden console with an empty stdin, so nobody can answer a prompt.
PowerShell asked anyway: a confirmation failed with "Object reference not set to an
instance of an object", Read-Host returned an empty answer, and a password prompt
waited until the timeout.
"""

import sys

import pytest

from windows_mcp.powershell.service import PowerShellExecutor
from windows_mcp.powershell.utils import ps_quote


@pytest.mark.skipif(sys.platform != "win32", reason="runs PowerShell")
@pytest.mark.parametrize("shell", [None, "powershell"], ids=["default-shell", "windows-powershell"])
@pytest.mark.parametrize(
    "prompting",
    [
        # Asks before it deletes a folder that is not empty.
        "Remove-Item -LiteralPath {folder} -ErrorAction Stop",
        "Read-Host 'Environment'",
        "Read-Host 'Password' -AsSecureString",
    ],
    ids=["confirmation", "question", "password"],
)
def test_prompt_fails_at_once(tmp_path, prompting, shell):
    (tmp_path / "app.py").write_text("print()")
    command = prompting.format(folder=ps_quote(str(tmp_path)))
    # The type of the error, because its message is in the language of Windows.
    output, status = PowerShellExecutor.execute_command(
        f"try {{ {command}; 'answered' }} catch {{ $_.Exception.GetType().Name }}",
        timeout=60,
        shell=shell,
    )
    assert (output.strip(), status) == ("PSInvalidOperationException", 0)
    assert (tmp_path / "app.py").exists()
