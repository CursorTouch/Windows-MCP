"""FileSystem must read a leading ~ as the user's home folder.

Relative paths are resolved from the Desktop, and os.path.isabs() is false for
"~/notes.txt", so FileSystem(mode="write", path="~/notes.txt") created a folder
named "~" on the Desktop and wrote the file there. As in PowerShell, only "~"
alone or followed by a slash or a backslash is the home folder: names such as
"~$report.docx" (an Office lock file) stay relative to the Desktop.

A leading environment variable had the same problem: "%TEMP%\\build.ps1" was written
to a folder named "%TEMP%" on the Desktop. A variable that holds no folder is an error,
so that a file never ends up in such a folder unnoticed.
"""

import asyncio
import json
from collections.abc import Callable
from unittest.mock import MagicMock

import platformdirs
import pytest

from windows_mcp.powershell import service as powershell
from windows_mcp.tools.filesystem import register


class FakeMCP:
    def __init__(self) -> None:
        self.tools: dict[str, Callable] = {}

    def tool(self, *, name: str, **kwargs: object) -> Callable:
        def decorator(func: Callable) -> Callable:
            self.tools[name] = func
            return func

        return decorator


@pytest.fixture
def file_system() -> Callable[..., str]:
    mcp = FakeMCP()
    register(mcp, get_desktop=lambda: MagicMock(), get_analytics=lambda: None)
    tool = mcp.tools["FileSystem"]
    return lambda **kwargs: asyncio.run(tool(**kwargs))


@pytest.fixture
def desktop(tmp_path, monkeypatch):
    desktop = tmp_path / "Desktop"
    desktop.mkdir()
    monkeypatch.setattr(platformdirs, "user_desktop_dir", lambda: str(desktop))
    return desktop


@pytest.fixture
def home(tmp_path, monkeypatch):
    # Named after the user like a real profile folder, so that a plain
    # os.path.expanduser() would expand "~name" into a sibling folder.
    home = tmp_path / "Users" / "tester"
    home.mkdir(parents=True)
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("USERNAME", "tester")
    return home


@pytest.mark.parametrize("path", ["~/Documents/report.md", "~\\Documents\\report.md"])
def test_write_to_a_tilde_path_lands_in_home(file_system, desktop, home, path):
    file_system(mode="write", path=path, content="quarterly")

    assert (home / "Documents" / "report.md").read_text(encoding="utf-8") == "quarterly"
    assert not (desktop / "~").exists()


def test_read_and_list_of_tilde_paths_use_home(file_system, desktop, home):
    (home / "notes.txt").write_text("in home", encoding="utf-8")

    assert file_system(mode="read", path="~/notes.txt").endswith("\nin home")
    assert "[FILE] notes.txt" in file_system(mode="list", path="~")


def test_modes_work_without_an_encoding(file_system, desktop):
    # Then the tool passes None on. The log is what `>` leaves in Windows PowerShell.
    (desktop / "log.txt").write_bytes(b"\xff\xfe" + "a – b\r\n".encode("utf-16-le"))

    file_system(mode="write", path="log.txt", content="c\n", append=True)
    assert file_system(mode="read", path="log.txt").endswith("\na – b\nc\n")

    file_system(mode="write", path="log.txt", content="d\n")
    assert (desktop / "log.txt").read_bytes() == b"\xff\xfe" + "d\r\n".encode("utf-16-le")

    file_system(mode="write", path="new.txt", content="é")
    assert (desktop / "new.txt").read_bytes() == b"\xc3\xa9"


def test_copy_to_a_tilde_destination_lands_in_home(file_system, desktop, home):
    (desktop / "report.txt").write_text("quarterly", encoding="utf-8")

    file_system(mode="copy", path="report.txt", destination="~/report.txt")

    assert (home / "report.txt").read_text(encoding="utf-8") == "quarterly"
    assert not (desktop / "~").exists()


def test_read_uses_max_output_and_zero_disables_the_cap(file_system, desktop):
    text = "".join(f"{n:05d} " + "z" * 90 + "\n" for n in range(1, 1000))
    (desktop / "many.txt").write_text(text, encoding="utf-8")

    capped = file_system(mode="read", path="many.txt", max_output=100)
    assert "truncated at 100 characters" in capped
    assert "max_output" in capped

    full = file_system(mode="read", path="many.txt", max_output=0)
    assert full == f"File: {desktop / 'many.txt'}\n{text}"


def test_read_max_output_zero_still_stops_at_max_read_size(file_system, desktop, monkeypatch):
    from windows_mcp.filesystem import service as filesystem_service

    monkeypatch.setattr(filesystem_service, "MAX_READ_SIZE", 1000)
    text = "".join(f"{n:05d} " + "z" * 90 + "\n" for n in range(1, 30))
    (desktop / "many.txt").write_text(text, encoding="utf-8")

    result = file_system(mode="read", path="many.txt", max_output=0)

    assert "truncated at 1,000 characters" in result
    assert "continue with offset=" in result
    assert "Raise max_output" not in result


@pytest.mark.parametrize("name", ["~$report.docx", "~WRL0001.tmp"])
def test_names_starting_with_a_tilde_stay_relative_to_the_desktop(file_system, desktop, home, name):
    (desktop / name).write_text("lock", encoding="utf-8")

    assert file_system(mode="read", path=name).endswith("\nlock")


@pytest.mark.parametrize(
    "path",
    [
        "%USERPROFILE%\\Documents\\report.md",
        "%userprofile%/Documents/report.md",
        "$env:USERPROFILE\\Documents\\report.md",
        "$Env:UserProfile/Documents/report.md",
    ],
)
def test_write_to_a_variable_path_lands_in_the_folder_it_holds(file_system, desktop, home, path):
    file_system(mode="write", path=path, content="quarterly")

    assert (home / "Documents" / "report.md").read_text(encoding="utf-8") == "quarterly"
    assert not list(desktop.iterdir())


def test_copy_between_variable_paths(file_system, desktop, home, monkeypatch):
    (home / "notes.txt").write_text("in home", encoding="utf-8")
    monkeypatch.setenv("Backup(x86)", str(home / "backup"))

    file_system(mode="copy", path="%USERPROFILE%/notes.txt", destination="%Backup(x86)%/notes.txt")

    assert (home / "backup" / "notes.txt").read_text(encoding="utf-8") == "in home"
    assert "[FILE] notes.txt" in file_system(mode="list", path="%Backup(x86)%")


def test_a_variable_can_hold_only_the_drive(file_system, desktop, home, monkeypatch):
    monkeypatch.setenv("SystemDrive", home.drive)
    path = "%SystemDrive%" + str(home).removeprefix(home.drive) + "\\notes.txt"

    file_system(mode="write", path=path, content="in home")

    assert (home / "notes.txt").read_text(encoding="utf-8") == "in home"


def test_a_variable_the_client_did_not_pass_on_is_looked_up(
    file_system, desktop, home, monkeypatch
):
    # The PowerShell tool finds it in the registry, and both tools must mean the same folder.
    monkeypatch.delenv("OneDrive", raising=False)
    monkeypatch.setattr(powershell, "_user_env", lambda: {"OneDrive": str(home)})

    file_system(mode="write", path="%onedrive%/notes.txt", content="in home")

    assert (home / "notes.txt").read_text(encoding="utf-8") == "in home"


@pytest.mark.parametrize(
    "path", ["%NOT_SET%/a.txt", "%NOT_SET%", "$env:NOT_SET/a.txt", "%USERNAME%/a.txt"]
)
def test_a_variable_without_a_folder_is_an_error(file_system, desktop, home, path):
    with pytest.raises(ValueError, match="^path starts with a variable"):
        file_system(mode="write", path=path, content="lost")
    (desktop / "report.txt").write_text("quarterly", encoding="utf-8")
    with pytest.raises(ValueError, match="^destination starts with a variable"):
        file_system(mode="copy", path="report.txt", destination=path)

    assert [entry.name for entry in desktop.iterdir()] == ["report.txt"]


def test_a_folder_named_like_a_variable_has_an_absolute_path(file_system, desktop, home):
    file = desktop / "%NOT_SET%" / "a.txt"

    file_system(mode="write", path=str(file), content="as named")

    assert file.read_text(encoding="utf-8") == "as named"


@pytest.mark.parametrize(
    "name",
    [
        "%NOT_SET%.txt",
        "%USERPROFILE%.txt",
        "a%USERPROFILE%.txt",
        "a/%USERPROFILE%/b.txt",
        "$env/a.txt",
        "$USERPROFILE/a.txt",
        "100%.txt",
    ],
)
def test_other_names_with_percent_or_dollar_stay_relative_to_the_desktop(
    file_system, desktop, home, name
):
    (desktop / name).parent.mkdir(parents=True, exist_ok=True)
    (desktop / name).write_text("as named", encoding="utf-8")

    assert file_system(mode="read", path=name).endswith("\nas named")


def test_relative_paths_still_resolve_from_the_desktop(file_system, desktop, home):
    file_system(mode="write", path="notes.txt", content="on the desktop")

    assert (desktop / "notes.txt").read_text(encoding="utf-8") == "on the desktop"


def test_recycle_does_not_resolve_drive_relative_paths_as_desktop(file_system, desktop, monkeypatch):
    from windows_mcp.filesystem import recycle

    move = MagicMock(return_value=None)
    monkeypatch.setattr(recycle, "_capacity", lambda root: 100)
    monkeypatch.setattr(recycle, "_recycle_item", move)
    target = desktop / "okay.txt"
    target.touch()

    result = file_system(mode="recycle", path=["C:", "C:unsafe.txt", "okay.txt"], recursive=True)

    assert "Moved 1 item" in result and "Failed: 2." in result
    assert [call.args[0] for call in move.call_args_list] == [target]


def test_recycle_reads_a_json_array_sent_as_a_string(file_system, desktop, monkeypatch, tmp_path):
    from windows_mcp.filesystem import recycle

    move = MagicMock(return_value=None)
    monkeypatch.setattr(recycle, "_capacity", lambda root: 100)
    monkeypatch.setattr(recycle, "_recycle_item", move)
    first, second = tmp_path / "a b.txt", tmp_path / "c.txt"
    first.touch()
    second.touch()

    result = file_system(mode="recycle", path=json.dumps([str(first), str(second)]))

    assert result == "Moved 2 items to the Recycle Bin."
    assert [call.args[0] for call in move.call_args_list] == [first, second]


def test_recycle_keeps_a_bracketed_file_name_as_one_path(file_system, desktop, monkeypatch):
    from windows_mcp.filesystem import recycle

    move = MagicMock(return_value=None)
    monkeypatch.setattr(recycle, "_capacity", lambda root: 100)
    monkeypatch.setattr(recycle, "_recycle_item", move)
    target = desktop / "[1] notes.txt"
    target.touch()

    result = file_system(mode="recycle", path="[1] notes.txt")

    assert result == "Moved 1 item to the Recycle Bin."
    assert [call.args[0] for call in move.call_args_list] == [target]


def test_recycle_expands_variables_and_tilde_like_the_other_modes(
    file_system, desktop, home, monkeypatch
):
    from windows_mcp.filesystem import recycle

    move = MagicMock(return_value=None)
    monkeypatch.setattr(recycle, "_capacity", lambda root: 100)
    monkeypatch.setattr(recycle, "_recycle_item", move)
    first, second = home / "a.txt", home / "b.txt"
    first.touch()
    second.touch()

    result = file_system(mode="recycle", path=["%USERPROFILE%\\a.txt", "~\\b.txt"])

    assert result == "Moved 2 items to the Recycle Bin."
    assert [call.args[0] for call in move.call_args_list] == [first, second]
