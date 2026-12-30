"""Text that wsl.exe writes itself, such as the table of ``wsl -l -v``, reaches the agent readable.

wsl.exe writes it as UTF-16 unless WSL_UTF8 is 1, and read as UTF-8 that has a NUL
after every letter.
"""

import sys

import pytest

from windows_mcp.desktop.service import _repaired_process_environment
from windows_mcp.powershell import jobs, service
from windows_mcp.powershell.service import PowerShellExecutor

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows environment block")


@pytest.mark.parametrize(("inherited", "expected"), [(None, "1"), ("0", "0")])
def test_a_command_asks_wsl_for_utf8_unless_the_user_decided(monkeypatch, inherited, expected):
    monkeypatch.setattr(service, "_user_env", lambda: {})
    if inherited is None:
        monkeypatch.delenv("WSL_UTF8", raising=False)
    else:
        monkeypatch.setenv("WSL_UTF8", inherited)
    output, code = PowerShellExecutor.execute_command(
        "$env:WSL_UTF8", timeout=60, shell="powershell"
    )
    assert (output.strip(), code) == (expected, 0)


def test_the_users_own_setting_is_kept_whatever_its_case(monkeypatch):
    monkeypatch.delenv("WSL_UTF8", raising=False)
    monkeypatch.setattr(service, "_user_env", lambda: {"Wsl_Utf8": "0"})
    output, code = PowerShellExecutor.execute_command(
        "$env:WSL_UTF8", timeout=60, shell="powershell"
    )
    assert (output.strip(), code) == ("0", 0)


def test_a_background_job_asks_wsl_for_utf8(monkeypatch, tmp_path):
    class Started(Exception):
        pass

    def popen(args, **kwargs):
        raise Started(kwargs["env"].get("WSL_UTF8"))

    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.delenv("WSL_UTF8", raising=False)
    monkeypatch.setattr(service, "_user_env", lambda: {})
    monkeypatch.setattr(jobs.subprocess, "Popen", popen)
    with pytest.raises(Started, match="^1$"):
        jobs.start_job("wsl -l -v")


def test_a_started_app_keeps_the_default(monkeypatch):
    """An app that reads the output of wsl.exe itself may expect UTF-16."""
    monkeypatch.delenv("WSL_UTF8", raising=False)
    monkeypatch.setattr(service, "_user_env", lambda: {})
    changed = []
    monkeypatch.setattr(
        "windows_mcp.desktop.service.win32api.SetEnvironmentVariable",
        lambda name, value: changed.append(name),
    )
    with _repaired_process_environment():
        pass
    assert "WSL_UTF8" not in changed
