"""Recursive list and search must say which folders they could not read.

The walk skips a folder that Windows does not let the user open. The answer used to look
complete, so a file in such a folder read as "not there".
"""

import subprocess
import sys
from pathlib import Path

import pytest

from windows_mcp.filesystem import service


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    for name in ("docs", "backup", ".cache"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "report.txt").write_text(name)
    return tmp_path


@pytest.fixture
def lock(monkeypatch: pytest.MonkeyPatch):
    """Make the given folders raise when they are opened, as Windows does without permission."""
    locked: set[str] = set()
    scandir = service.os.scandir

    def guarded(path="."):
        if str(path) in locked:
            raise PermissionError(13, "Access is denied", str(path))
        return scandir(path)

    monkeypatch.setattr(service.os, "scandir", guarded)
    return lambda *paths: locked.update(str(path) for path in paths)


def test_search_names_the_folder_it_could_not_read(folder: Path, lock) -> None:
    lock(folder / "backup")

    result = service.search_files(str(folder), "report.txt")

    assert "(2 matches)" in result
    assert result.endswith(
        "Note: 1 folder could not be read, so anything inside is missing here: backup"
    )


def test_search_without_a_match_says_what_it_could_not_read(folder: Path, lock) -> None:
    (folder / "backup" / "budget.xlsx").write_text("")
    lock(folder / "backup")

    result = service.search_files(str(folder), "budget.xlsx")

    assert result.startswith('No matches found for "budget.xlsx"')
    assert "1 folder could not be read" in result


def test_search_with_a_recursive_pattern_says_it_too(folder: Path, lock) -> None:
    lock(folder / "docs")

    result = service.search_files(str(folder), "**/report.txt", recursive=False)

    assert result.endswith(": docs")


def test_recursive_list_names_the_folder_it_could_not_read(folder: Path, lock) -> None:
    lock(folder / "backup")

    assert result_note(service.list_directory(str(folder), recursive=True)) == "backup"


def test_list_leaves_a_hidden_folder_out_of_the_note(folder: Path, lock) -> None:
    lock(folder / ".cache")

    assert "Note:" not in service.list_directory(str(folder), recursive=True)
    shown = service.list_directory(str(folder), recursive=True, show_hidden=True)
    assert result_note(shown) == ".cache"


def test_many_folders_are_counted_and_only_some_named(tmp_path: Path, lock) -> None:
    folders = [tmp_path / f"user{n}" for n in range(8)]
    for path in folders:
        path.mkdir()
    lock(*folders)

    result = service.search_files(str(tmp_path), "*.txt")

    assert "8 folders could not be read" in result
    assert result_note(result) == "user0, user1, user2, user3, user4 and 3 more"


@pytest.mark.parametrize("recursive", [True, False])
def test_a_folder_that_cannot_be_read_itself_is_an_error(
    folder: Path, lock, recursive: bool
) -> None:
    lock(folder)

    assert service.search_files(str(folder), "*.txt", recursive).startswith(
        f"Error: Permission denied: {folder}"
    )
    if recursive:
        assert service.list_directory(str(folder), recursive=True).startswith(
            f"Error: Permission denied: {folder}"
        )


def test_no_note_when_everything_was_read(folder: Path, lock) -> None:
    assert "Note:" not in service.search_files(str(folder), "report.txt")
    assert "Note:" not in service.list_directory(str(folder), recursive=True)


def test_an_empty_drive_is_empty_and_not_unreadable(tmp_path: Path, monkeypatch) -> None:
    def scandir(path="."):
        error = FileNotFoundError(2, "The system cannot find the file specified", str(path))
        error.winerror = 2
        raise error

    monkeypatch.setattr(service.os, "scandir", scandir)
    search = service.search_files(str(tmp_path), "*.txt")
    listing = service.list_directory(str(tmp_path), recursive=True)

    assert search == f'No matches found for "*.txt" in {tmp_path}'
    assert listing == f"Directory {tmp_path} is empty."


@pytest.mark.skipif(sys.platform != "win32", reason="Windows permissions and junctions")
def test_a_folder_that_windows_does_not_open(folder: Path) -> None:
    backup, link = str(folder / "backup"), str(folder / "link")
    subprocess.run(["cmd", "/c", "mklink", "/J", link, backup], check=True, capture_output=True)
    # S-1-1-0 is Everyone, RD the right to list a folder.
    deny = ["icacls", backup, "/deny", "*S-1-1-0:(RD)"]
    subprocess.run(deny, check=True, capture_output=True)
    try:
        search = service.search_files(str(folder), "report.txt")
        listing = service.list_directory(str(folder), recursive=True)
        itself = service.search_files(backup, "*.txt")
    finally:
        allow = ["icacls", backup, "/remove:d", "*S-1-1-0"]
        subprocess.run(allow, check=True, capture_output=True)

    assert "(2 matches)" in search
    assert result_note(search) == result_note(listing) == "backup"
    assert itself.startswith(f"Error: Permission denied: {backup}")


def result_note(result: str) -> str:
    return result.rpartition("is missing here: ")[2]
