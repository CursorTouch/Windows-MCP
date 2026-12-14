"""Verify that independent requests stay safe when the Recycle Bin refuses an item."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from unittest.mock import Mock

import pytest
from win32com.server.exception import COMException
from win32com.shell import shellcon

from windows_mcp.filesystem import recycle


@pytest.fixture
def move(monkeypatch):
    """Replace the native move while leaving path validation and batching in place."""
    move_item = Mock(return_value=None)
    monkeypatch.setattr(recycle, "_capacity", lambda root: 100)
    monkeypatch.setattr(recycle, "_private_desktop", nullcontext)
    monkeypatch.setattr(recycle, "_recycle_item", move_item)
    return move_item


@pytest.mark.parametrize("name", ["C:", "C:relative", "file.", "file ", "folder.\\file"])
def test_ambiguous_path_is_refused(name):
    path, error = recycle._normalize(name)
    assert path is None and error


def test_large_and_refused_items_do_not_stop_the_rest(tmp_path, move):
    too_large, first, second, refused, last = (
        tmp_path / name for name in ("large", "first", "second", "refused", "last")
    )
    for path, size in zip((too_large, first, second, refused, last), (101, 60, 60, 5, 5)):
        path.write_bytes(b"x" * size)

    move.side_effect = [None, "File is in use by another process.", None]
    result = recycle.recycle_paths([str(p) for p in (too_large, first, second, refused, last)])

    assert [call.args[0] for call in move.call_args_list] == [first, refused, last]
    assert "Moved 2 items" in result and "Failed: 3." in result
    assert "Item is too large for the Recycle Bin." in result
    assert "remaining Recycle Bin capacity" in result
    assert too_large.stat().st_size == 101 and second.stat().st_size == 60


@pytest.mark.parametrize("parent_moves", [True, False])
def test_descendant_is_skipped_only_if_parent_was_moved(tmp_path, move, parent_moves):
    folder = tmp_path / "folder"
    folder.mkdir()
    child = folder / "child"
    child.touch()
    move.side_effect = [None] if parent_moves else ["Access denied.", None]

    result = recycle.recycle_paths([str(child), str(folder)], recursive=True)

    expected = [folder] if parent_moves else [folder, child]
    assert [call.args[0] for call in move.call_args_list] == expected
    assert ("Included in a moved folder: 1." in result) is parent_moves


def test_many_failures_are_summarized(tmp_path, move):
    result = recycle.recycle_paths([str(tmp_path / f"missing-{i}") for i in range(100)])

    move.assert_not_called()
    assert "Failed: 100." in result and "... and 80 more." in result
    assert result.count("Path not found.") == 20


def test_recycle_accepts_1024_paths(tmp_path, monkeypatch):
    perform = Mock(return_value=(1024, 0))
    monkeypatch.setattr(recycle, "_perform", perform)
    paths = [tmp_path / f"file-{i}" for i in range(1024)]

    result = recycle.recycle_paths([str(path) for path in paths])

    assert result == "Moved 1024 items to the Recycle Bin."
    perform.assert_called_once_with(paths, False, {})


def test_recycle_refuses_1025_paths_before_validation(tmp_path, monkeypatch):
    normalize = Mock()
    perform = Mock()
    monkeypatch.setattr(recycle, "_normalize", normalize)
    monkeypatch.setattr(recycle, "_perform", perform)
    path = tmp_path / "existing.txt"
    path.touch()

    result = recycle.recycle_paths([str(path)] * 1025)

    assert "at most 1024 paths per call (received 1025)" in result
    assert "All items were left in place." in result
    assert path.is_file()
    normalize.assert_not_called()
    perform.assert_not_called()


def test_recycle_can_be_called_from_mta_thread(tmp_path, move):
    path = tmp_path / "file"
    path.touch()

    def call_from_mta():
        recycle.pythoncom.CoInitializeEx(recycle.pythoncom.COINIT_MULTITHREADED)
        try:
            return recycle.recycle_paths([str(path)])
        finally:
            recycle.pythoncom.CoUninitialize()

    with ThreadPoolExecutor(max_workers=1) as pool:
        result = pool.submit(call_from_mta).result()

    assert "Moved 1 item" in result
    move.assert_called_once()


def test_shell_requires_warning_and_vetoes_a_non_recycle_operation():
    assert recycle._FLAGS & shellcon.FOF_WANTNUKEWARNING
    sink = recycle._RecycleSink()

    with pytest.raises(COMException):
        sink.PreDeleteItem(0, None)

    assert not sink.recycled and "unavailable or disabled" in sink.error


def test_confirmation_isolation_failure_does_not_call_shell(tmp_path, move, monkeypatch):
    path = tmp_path / "file"
    path.touch()
    monkeypatch.setattr(recycle, "_private_desktop", Mock(side_effect=PermissionError))

    result = recycle.recycle_paths([str(path)])

    move.assert_not_called()
    assert path.is_file() and "Could not isolate Recycle Bin confirmations." in result
