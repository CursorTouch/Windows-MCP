"""PowerShell commands get the user's variables that the client didn't pass on to the server.

Reading them from the registry missed those that Windows sets itself: $env:ProgramData,
${env:ProgramFiles(x86)} or $env:PUBLIC were empty, and a path that begins with one of them
named another folder.
"""

import os
import sys

import pytest
from mcp.client.stdio import DEFAULT_INHERITED_ENV_VARS

from windows_mcp.powershell import service
from windows_mcp.powershell.service import PowerShellExecutor

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows environment block")


@pytest.fixture
def few_variables(monkeypatch):
    """Leave only the variables that a client of the Python SDK passes on by default."""
    for name in list(os.environ):
        if name not in DEFAULT_INHERITED_ENV_VARS:
            monkeypatch.delenv(name)


@pytest.mark.parametrize(
    "name",
    ["ProgramData", "ProgramFiles", "ProgramFiles(x86)", "CommonProgramFiles", "PUBLIC", "windir"],
)
def test_missing_folder_variables_are_filled_in(few_variables, name):
    assert os.path.isdir(service._prepare_env()[name])


def test_a_command_sees_them(few_variables):
    output, code = PowerShellExecutor.execute_command(
        "$env:ProgramData", timeout=60, shell="powershell"
    )
    assert (output.strip(), code) == (service._user_env()["ProgramData"], 0)


def test_new_path_entries_come_after_the_inherited_ones(monkeypatch):
    monkeypatch.setenv("PATH", r"C:\Inherited;C:\Both")
    monkeypatch.setattr(service, "_user_env", lambda: {"Path": r"C:\both\;C:\New"})
    env = service._prepare_env()
    assert env["PATH"] == r"C:\Inherited;C:\Both;C:\New"
    assert "Path" not in env


def test_path_is_filled_in_without_an_inherited_one(monkeypatch):
    monkeypatch.delenv("PATH")
    monkeypatch.setattr(service, "_user_env", lambda: {"Path": r"C:\New"})
    assert service._prepare_env()["PATH"] == r"C:\New"


@pytest.mark.parametrize(
    ("inherited", "expected"),
    [("", ".COM;.EXE;.PY"), (".COM", ".COM;.EXE;.PY"), (".COM;.EXE", ".COM;.EXE")],
)
def test_pathext_without_exe_is_replaced(monkeypatch, inherited, expected):
    monkeypatch.setenv("PATHEXT", inherited)
    monkeypatch.setattr(service, "_user_env", lambda: {"PATHEXT": ".COM;.EXE;.PY"})
    assert service._prepare_env()["PATHEXT"] == expected


def no_user_env():
    raise OSError("no environment block")


def test_inherited_variables_stay_if_windows_cannot_be_asked(few_variables, monkeypatch):
    computer = service._user_env()["COMPUTERNAME"]
    monkeypatch.setattr(service, "_user_env", no_user_env)
    monkeypatch.delenv("PATHEXT")
    inherited = dict(os.environ)
    env = service._prepare_env()
    assert ".EXE" in env.pop("PATHEXT")
    assert env == {**inherited, "COMPUTERNAME": computer, "USERDOMAIN": computer}


def test_inherited_domain_stays_if_windows_cannot_be_asked(monkeypatch):
    monkeypatch.setattr(service, "_user_env", no_user_env)
    monkeypatch.setenv("USERDOMAIN", "CORP")
    assert service._prepare_env()["USERDOMAIN"] == "CORP"
