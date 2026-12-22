"""FileSystem modes must work on paths longer than MAX_PATH.

Windows refuses a path of 260 characters or more (248 for a directory being
created) unless LongPathsEnabled is set in the registry, and it is not by
default. Deep node_modules and build folders pass that easily. Read, info and
list said the path was not found, write failed with WinError 206, search
reported no matches, a recursive list showed a deep folder as a 0 B file and
stopped there, and a recursive delete removed part of the tree before failing
with WinError 145.

These tests fail without the fix only where LongPathsEnabled is 0; with it set,
Windows accepts the long paths anyway.
"""

import sys
from pathlib import Path

import pytest

from windows_mcp.filesystem import service

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows MAX_PATH")


def _extended(path: Path) -> str:
    """Address *path* in the \\\\?\\ form, which ignores MAX_PATH, to set up and check."""
    return "\\\\?\\" + str(path)


@pytest.fixture
def deep(tmp_path: Path) -> Path:
    """A folder under *tmp_path* whose README.md has a path well past 260 characters."""
    folder = tmp_path.joinpath("project", *["node_modules"] * 20, "pkg")
    Path(_extended(folder)).mkdir(parents=True)
    Path(_extended(folder / "README.md")).write_text("long path file\n", encoding="utf-8")
    assert len(str(folder / "README.md")) > 300
    return folder


def test_read(deep: Path) -> None:
    assert service.read_file(str(deep / "README.md")).endswith("\nlong path file\n")


def test_read_shows_the_path_without_the_extended_prefix(deep: Path) -> None:
    result = service.read_file(str(deep / "README.md"))
    assert result.startswith(f"File: {deep / 'README.md'}\n")


def test_info(deep: Path) -> None:
    result = service.get_file_info(str(deep / "README.md"))
    assert f"Path: {deep / 'README.md'}" in result
    assert "Type: File" in result


def test_info_of_a_directory_counts_its_contents(deep: Path) -> None:
    result = service.get_file_info(str(deep))
    assert "Type: Directory" in result
    assert "Contents: 1 files, 0 directories" in result


def test_list(deep: Path) -> None:
    result = service.list_directory(str(deep))
    assert result.startswith(f"Directory: {deep}\n")
    assert "[FILE] README.md" in result


def test_write(deep: Path) -> None:
    result = service.write_file(str(deep / "new.txt"), "x")
    assert result.startswith(f"Written to {deep / 'new.txt'} ")
    assert Path(_extended(deep / "new.txt")).read_text(encoding="utf-8") == "x"


def test_write_creates_long_parents(tmp_path: Path) -> None:
    target = tmp_path.joinpath(*["d" * 40] * 7, "new.txt")
    assert not service.write_file(str(target), "x").startswith("Error")
    assert Path(_extended(target)).read_text(encoding="utf-8") == "x"


def test_append(deep: Path) -> None:
    service.write_file(str(deep / "README.md"), "more\n", append=True)
    text = Path(_extended(deep / "README.md")).read_text(encoding="utf-8")
    assert text == "long path file\nmore\n"


def test_search_from_a_short_root_finds_the_deep_file(deep: Path, tmp_path: Path) -> None:
    result = service.search_files(str(tmp_path), "README.md")
    assert "(1 matches)" in result
    assert str((deep / "README.md").relative_to(tmp_path)) in result


def test_recursive_list_from_a_short_root(deep: Path, tmp_path: Path) -> None:
    result = service.list_directory(str(tmp_path), recursive=True)
    assert f"[DIR ] {deep.relative_to(tmp_path)}" in result
    # The deepest folders were listed as 0 B files, with nothing below them.
    files = [line.strip() for line in result.splitlines() if "[FILE]" in line]
    assert files == [f"[FILE] {(deep / 'README.md').relative_to(tmp_path)}  16 B"]


def test_delete_file(deep: Path) -> None:
    result = service.delete_path(str(deep / "README.md"))
    assert result == f"Deleted file: {deep / 'README.md'}"
    assert not Path(_extended(deep / "README.md")).exists()


def test_recursive_delete_from_a_short_root_removes_the_whole_tree(
    deep: Path, tmp_path: Path
) -> None:
    result = service.delete_path(str(tmp_path / "project"), recursive=True)
    assert result == f"Deleted directory: {tmp_path / 'project'}"
    assert not Path(_extended(tmp_path / "project")).exists()


def test_copy_file(deep: Path) -> None:
    result = service.copy_path(str(deep / "README.md"), str(deep / "copy.md"))
    assert result == f"Copied file: {deep / 'README.md'} -> {deep / 'copy.md'}"
    assert Path(_extended(deep / "copy.md")).read_text(encoding="utf-8") == "long path file\n"


def test_copy_directory_from_a_short_root(deep: Path, tmp_path: Path) -> None:
    result = service.copy_path(str(tmp_path / "project"), str(tmp_path / "backup"))
    assert result.startswith("Copied directory:")
    copied = tmp_path / "backup" / deep.relative_to(tmp_path / "project") / "README.md"
    assert Path(_extended(copied)).read_text(encoding="utf-8") == "long path file\n"


def test_move_file(deep: Path) -> None:
    result = service.move_path(str(deep / "README.md"), str(deep / "moved.md"))
    assert result == f"Moved: {deep / 'README.md'} -> {deep / 'moved.md'}"
    assert Path(_extended(deep / "moved.md")).exists()
    assert not Path(_extended(deep / "README.md")).exists()


def test_move_directory_from_a_short_root(deep: Path, tmp_path: Path) -> None:
    result = service.move_path(str(tmp_path / "project"), str(tmp_path / "renamed"))
    assert result == f"Moved: {tmp_path / 'project'} -> {tmp_path / 'renamed'}"
    moved = tmp_path / "renamed" / deep.relative_to(tmp_path / "project") / "README.md"
    assert Path(_extended(moved)).exists()


def test_short_paths_keep_windows_name_rules(tmp_path: Path) -> None:
    # A short path still goes to Windows as written, so it drops a trailing dot as
    # it always has. The \\?\ form would keep it, and Explorer cannot open "notes.".
    service.write_file(str(tmp_path / "notes."), "x")
    assert [p.name for p in tmp_path.iterdir()] == ["notes"]
