"""A write, copy or move that fails must leave the data it would have replaced."""

import ctypes
import errno
import os
import stat
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from ctypes import wintypes
from pathlib import Path

import pytest

from windows_mcp.filesystem import service

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows file locking")

FILE_SHARE_READ = 1


@contextmanager
def _held_open(path: Path, share: int = 0) -> Iterator[None]:
    """Hold *path* open as another program would: no other access unless *share* allows it."""
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateFileW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.c_void_p,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    ]
    kernel32.CreateFileW.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    generic_read, open_existing = 0x80000000, 3
    handle = kernel32.CreateFileW(str(path), generic_read, share, None, open_existing, 0, None)
    assert handle != wintypes.HANDLE(-1).value, ctypes.WinError(ctypes.get_last_error())
    try:
        yield
    finally:
        kernel32.CloseHandle(handle)


def _tree(root: Path) -> dict[str, str]:
    """Every file below *root* with its content, so leftovers show up too."""
    return {
        str(p.relative_to(root)): p.read_text(encoding="utf-8")
        for p in root.rglob("*")
        if p.is_file()
    }


@pytest.fixture
def folders(tmp_path: Path) -> tuple[Path, Path]:
    """A source and a destination directory with different content."""
    source, destination = tmp_path / "source", tmp_path / "destination"
    source.mkdir()
    destination.mkdir()
    (source / "a.txt").write_text("new a", encoding="utf-8")
    (source / "b.txt").write_text("new b", encoding="utf-8")
    (destination / "a.txt").write_text("old a", encoding="utf-8")
    (destination / "z.txt").write_text("old z", encoding="utf-8")
    return source, destination


@pytest.fixture
def files(tmp_path: Path) -> tuple[Path, Path]:
    source, destination = tmp_path / "source.txt", tmp_path / "destination.txt"
    source.write_text("new", encoding="utf-8")
    destination.write_text("old", encoding="utf-8")
    return source, destination


@pytest.fixture
def other_volume(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Make renaming the source fail as it does between two volumes."""
    rename = os.rename

    def cross_device(src, dst, **kwargs):
        if Path(src).name in ("source", "source.txt"):
            raise OSError(errno.EXDEV, "Cross-device link")
        rename(src, dst, **kwargs)

    monkeypatch.setattr(os, "rename", cross_device)


@pytest.mark.parametrize("append", [False, True])
@pytest.mark.parametrize(
    ("content", "encoding"),
    [
        ("new", "utf8-bom"),  # not a Python codec name
        ("สวัสดี", "cp1252"),
        ("ok \U0001f600", "cp874"),
        ("half an emoji \ud83d", "utf-8"),
        ("x" * 100_000 + "ส", "cp1252"),
    ],
    ids=["unknown-encoding", "thai", "emoji", "surrogate", "late-character"],
)
def test_failed_write_keeps_the_file(
    tmp_path: Path, content: str, encoding: str, append: bool
) -> None:
    target = tmp_path / "notes.txt"
    target.write_text("original", encoding="utf-8")

    result = service.write_file(str(target), content, append=append, encoding=encoding)

    assert result.startswith("Error"), result
    assert target.read_text(encoding="utf-8") == "original"


def test_failed_write_creates_nothing(tmp_path: Path) -> None:
    result = service.write_file(str(tmp_path / "new" / "notes.txt"), "ส", encoding="cp1252")

    assert result.startswith("Error"), result
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("operation", ["copy_path", "move_path"])
def test_unreadable_source_file_keeps_the_destination_file(
    tmp_path: Path, files: tuple[Path, Path], operation: str
) -> None:
    source, destination = files

    with _held_open(source):
        result = getattr(service, operation)(str(source), str(destination), overwrite=True)

    assert result.startswith("Error"), result
    assert _tree(tmp_path) == {"source.txt": "new", "destination.txt": "old"}


@pytest.mark.parametrize("operation", ["copy_path", "move_path"])
def test_unreadable_source_directory_keeps_the_destination_directory(
    tmp_path: Path, folders: tuple[Path, Path], operation: str
) -> None:
    source, destination = folders
    before = _tree(tmp_path)

    with _held_open(source / "b.txt"):
        result = getattr(service, operation)(str(source), str(destination), overwrite=True)

    assert result.startswith("Error"), result
    assert _tree(tmp_path) == before


@pytest.mark.parametrize("operation", ["copy_path", "move_path"])
def test_destination_directory_in_use_keeps_all_its_files(
    tmp_path: Path, folders: tuple[Path, Path], operation: str
) -> None:
    source, destination = folders
    before = _tree(tmp_path)

    with _held_open(destination / "z.txt"):
        result = getattr(service, operation)(str(source), str(destination), overwrite=True)

    assert result.startswith("Error"), result
    assert _tree(tmp_path) == before


@pytest.mark.parametrize("operation", ["copy_path", "move_path"])
def test_failed_overwrite_keeps_a_junction(
    tmp_path: Path, folders: tuple[Path, Path], operation: str
) -> None:
    source, target = folders
    junction = tmp_path / "junction"
    subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(junction), str(target)], check=True, capture_output=True
    )

    with _held_open(source / "b.txt"):
        result = getattr(service, operation)(str(source), str(junction), overwrite=True)

    assert result.startswith("Error"), result
    assert junction.is_junction()
    assert junction.resolve() == target.resolve()
    assert _tree(target) == {"a.txt": "old a", "z.txt": "old z"}


def test_source_file_that_cannot_be_removed_keeps_the_destination(
    tmp_path: Path, files: tuple[Path, Path]
) -> None:
    source, destination = files

    with _held_open(source, share=FILE_SHARE_READ):
        result = service.move_path(str(source), str(destination), overwrite=True)

    assert result.startswith("Error"), result
    assert _tree(tmp_path) == {"source.txt": "new", "destination.txt": "old"}


def test_read_only_source_that_cannot_be_removed_keeps_the_destination(
    tmp_path: Path, files: tuple[Path, Path], other_volume: None
) -> None:
    # The copy takes over the read-only attribute, which must not stop its removal.
    source, destination = files
    os.chmod(source, stat.S_IREAD)

    with _held_open(source, share=FILE_SHARE_READ):
        result = service.move_path(str(source), str(destination), overwrite=True)

    assert result.startswith("Error"), result
    assert _tree(tmp_path) == {"source.txt": "new", "destination.txt": "old"}
    assert not os.access(source, os.W_OK)


def test_source_file_that_cannot_be_removed_leaves_no_copy(
    tmp_path: Path, files: tuple[Path, Path], other_volume: None
) -> None:
    source, destination = files
    destination.unlink()

    with _held_open(source, share=FILE_SHARE_READ):
        result = service.move_path(str(source), str(destination))

    assert result.startswith("Error"), result
    assert _tree(tmp_path) == {"source.txt": "new"}


@pytest.mark.parametrize("overwrite", [False, True])
def test_move_read_only_file_to_another_volume(
    tmp_path: Path, files: tuple[Path, Path], other_volume: None, overwrite: bool
) -> None:
    source, destination = files
    os.chmod(source, stat.S_IREAD)
    if not overwrite:
        destination.unlink()

    result = service.move_path(str(source), str(destination), overwrite=overwrite)

    assert result.startswith("Moved"), result
    assert _tree(tmp_path) == {"destination.txt": "new"}
    assert not os.access(destination, os.W_OK)


@contextmanager
def _denied(path: Path, rights: str) -> Iterator[None]:
    """Deny everyone *rights* on *path*, in the notation of icacls."""
    subprocess.run(
        ["icacls", path, "/deny", f"*S-1-1-0:({rights})"], check=True, capture_output=True
    )
    try:
        yield
    finally:
        if path.exists():
            allow = ["icacls", path, "/remove:d", "*S-1-1-0"]
            subprocess.run(allow, check=True, capture_output=True)


def test_move_file_whose_attributes_cannot_be_changed_to_another_volume(
    tmp_path: Path, files: tuple[Path, Path], other_volume: None
) -> None:
    source, destination = files
    destination.unlink()

    with _denied(source, "WA"):
        result = service.move_path(str(source), str(destination))

    assert result.startswith("Moved"), result
    assert _tree(tmp_path) == {"destination.txt": "new"}


@pytest.mark.parametrize("read_only", [False, True])
def test_source_file_that_may_not_be_changed_or_deleted_leaves_no_copy(
    tmp_path: Path, other_volume: None, read_only: bool
) -> None:
    folder = tmp_path / "folder"
    folder.mkdir()
    source, destination = folder / "source.txt", tmp_path / "destination.txt"
    source.write_text("new", encoding="utf-8")
    if read_only:
        os.chmod(source, stat.S_IREAD)

    with _denied(folder, "DC"), _denied(source, "WA,DE"):
        result = service.move_path(str(source), str(destination))

    assert result.startswith("Error"), result
    assert _tree(tmp_path) == {str(Path("folder", "source.txt")): "new"}


def test_move_keeps_the_complete_copy_when_the_source_is_partly_removed(
    folders: tuple[Path, Path], other_volume: None
) -> None:
    # Removing a source directory is not one step: what is gone from it exists
    # only in the copy, so the copy must survive.
    source, destination = folders

    with _held_open(source / "b.txt", share=FILE_SHARE_READ):
        result = service.move_path(str(source), str(destination), overwrite=True)

    assert result.startswith("Error"), result
    assert _tree(destination) == {"a.txt": "new a", "b.txt": "new b"}


def test_move_directory_to_another_volume(
    tmp_path: Path, folders: tuple[Path, Path], other_volume: None
) -> None:
    source, destination = folders

    result = service.move_path(str(source), str(destination), overwrite=True)

    assert result.startswith("Moved"), result
    assert not source.exists()
    assert _tree(tmp_path) == {r"destination\a.txt": "new a", r"destination\b.txt": "new b"}


def test_move_file_to_another_volume(
    tmp_path: Path, files: tuple[Path, Path], other_volume: None
) -> None:
    source, destination = files

    result = service.move_path(str(source), str(destination), overwrite=True)

    assert result.startswith("Moved"), result
    assert _tree(tmp_path) == {"destination.txt": "new"}


@pytest.mark.parametrize("operation", ["copy_path", "move_path"])
def test_successful_overwrite_leaves_nothing_behind(
    tmp_path: Path, folders: tuple[Path, Path], operation: str
) -> None:
    source, destination = folders

    result = getattr(service, operation)(str(source), str(destination), overwrite=True)

    assert not result.startswith("Error"), result
    assert _tree(destination) == {"a.txt": "new a", "b.txt": "new b"}
    assert {p.name for p in tmp_path.iterdir()} <= {"source", "destination"}


def test_move_does_not_replace_a_read_only_file(tmp_path: Path, files: tuple[Path, Path]) -> None:
    source, destination = files
    os.chmod(destination, stat.S_IREAD)

    result = service.move_path(str(source), str(destination), overwrite=True)

    assert result.startswith("Error: Permission denied"), result
    assert _tree(tmp_path) == {"source.txt": "new", "destination.txt": "old"}


def test_result_names_replaced_data_that_could_not_be_deleted(
    tmp_path: Path, folders: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    source, destination = folders

    def refuse(path: Path) -> None:
        raise PermissionError(errno.EACCES, "Access is denied")

    monkeypatch.setattr(service, "_rmtree", refuse)
    result = service.copy_path(str(source), str(destination), overwrite=True)

    (leftover,) = [p for p in tmp_path.iterdir() if p.name not in ("source", "destination")]
    assert result.startswith("Copied directory"), result
    assert str(leftover) in result
    assert _tree(leftover) == {"a.txt": "old a", "z.txt": "old z"}
    assert _tree(destination) == {"a.txt": "new a", "b.txt": "new b"}


def test_error_names_the_old_data_when_it_cannot_be_put_back(
    tmp_path: Path, folders: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    source, destination = folders

    def refuse(path: Path) -> None:
        raise PermissionError(errno.EACCES, "Access is denied")

    monkeypatch.setattr(service, "_rmtree", refuse)
    with _held_open(source / "b.txt"):
        result = service.copy_path(str(source), str(destination), overwrite=True)

    (kept,) = [p for p in tmp_path.iterdir() if p.name not in ("source", "destination")]
    assert result.startswith("Error"), result
    assert str(kept) in result
    assert _tree(kept) == {"a.txt": "old a", "z.txt": "old z"}


def test_write_accepts_the_locale_encoding(tmp_path: Path) -> None:
    # open() takes "locale", which is not a codec name.
    target = tmp_path / "notes.txt"

    result = service.write_file(str(target), "plain", encoding="locale")

    assert result.startswith("Written to"), result
    assert target.read_text(encoding="utf-8") == "plain"


def test_move_replaces_a_link_to_a_read_only_file(tmp_path: Path, files: tuple[Path, Path]) -> None:
    # The attribute protects the file, not the links to it.
    source, target = files
    os.chmod(target, stat.S_IREAD)
    link = tmp_path / "link.txt"
    try:
        link.symlink_to(target)
    except OSError as exc:
        pytest.skip(f"Creating a file symlink is unavailable: {exc}")

    result = service.move_path(str(source), str(link), overwrite=True)

    assert result.startswith("Moved"), result
    assert not link.is_symlink()
    assert _tree(tmp_path) == {"link.txt": "new", "destination.txt": "old"}


@pytest.mark.parametrize("destination_exists", [True, False])
def test_partly_removed_source_names_the_complete_copy(
    folders: tuple[Path, Path], other_volume: None, destination_exists: bool
) -> None:
    # "Permission denied" invites the caller to repeat the move, and then what is left of
    # the source replaces the only complete copy.
    source, destination = folders
    if not destination_exists:
        service.delete_path(str(destination), recursive=True)

    with _held_open(source / "b.txt", share=FILE_SHARE_READ):
        result = service.move_path(str(source), str(destination), overwrite=destination_exists)

    assert result.startswith(f"Error moving: {destination} has the complete copy"), result
    assert "Do not repeat the move" in result
    assert str(source) in result
    assert "elevated" not in result
    assert _tree(destination) == {"a.txt": "new a", "b.txt": "new b"}


def test_partly_removed_source_still_names_the_replaced_data(
    tmp_path: Path,
    folders: tuple[Path, Path],
    other_volume: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source, destination = folders

    def refuse(path: Path) -> None:
        raise PermissionError(errno.EACCES, "Access is denied")

    monkeypatch.setattr(service, "_rmtree", refuse)
    result = service.move_path(str(source), str(destination), overwrite=True)

    (leftover,) = [p for p in tmp_path.iterdir() if p.name not in ("source", "destination")]
    assert "has the complete copy" in result
    assert str(leftover) in result


def test_move_read_only_files_to_another_volume(
    tmp_path: Path, folders: tuple[Path, Path], other_volume: None
) -> None:
    # A git clone holds read-only files, which a plain rmtree cannot remove.
    source, _ = folders
    os.chmod(source / "b.txt", stat.S_IREAD)

    result = service.move_path(str(source), str(tmp_path / "moved"))

    assert result.startswith("Moved"), result
    assert not source.exists()
    assert _tree(tmp_path / "moved") == {"a.txt": "new a", "b.txt": "new b"}


@pytest.mark.parametrize("operation", ["copy_path", "move_path"])
def test_destination_in_use_is_named_and_nothing_changes(
    tmp_path: Path, folders: tuple[Path, Path], operation: str
) -> None:
    source, destination = folders
    before = _tree(tmp_path)

    with _held_open(destination / "z.txt"):
        result = getattr(service, operation)(str(source), str(destination), overwrite=True)

    assert result.startswith("Error"), result
    assert "Nothing was changed" in result
    assert f"{destination}, or something in it, may be open in another program" in result
    assert _tree(tmp_path) == before
