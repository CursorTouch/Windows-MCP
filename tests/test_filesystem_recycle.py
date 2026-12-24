"""Verify that independent requests stay safe when the Recycle Bin refuses an item."""

import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from threading import Event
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
    def move_all(paths, recursive, failures, progress):
        progress.moved = len(paths)
        progress.finished.update(paths)

    perform = Mock(side_effect=move_all)
    monkeypatch.setattr(recycle, "_perform", perform)
    paths = [tmp_path / f"file-{i}" for i in range(1024)]

    result = recycle.recycle_paths([str(path) for path in paths])

    assert result == "Moved 1024 items to the Recycle Bin."
    perform.assert_called_once()
    assert perform.call_args.args[:3] == (paths, False, {})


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


@pytest.mark.parametrize(
    ("name", "reason"),
    [
        ("C:\\", "A drive root cannot be recycled."),
        ("C:\\NUL", "A device name such as NUL or CON"),
        ("C:\\folder\\con.txt", "A device name such as NUL or CON"),
    ],
)
def test_drive_roots_and_device_names_get_their_own_reason(name, reason):
    path, error = recycle._normalize(name)

    assert path is None and error.startswith(reason)


def test_items_after_the_time_limit_are_not_attempted(tmp_path, move, monkeypatch):
    monkeypatch.setattr(recycle, "_TIME_LIMIT", -1.0)
    paths = [tmp_path / "a", tmp_path / "b"]
    for path in paths:
        path.touch()

    result = recycle.recycle_paths([str(path) for path in paths])

    move.assert_not_called()
    assert "Moved 0 items" in result and "Failed: 2." in result
    assert result.count("Not attempted: the call reached its time limit.") == 2
    assert all(path.is_file() for path in paths)


def test_a_hung_item_does_not_block_the_call_or_later_calls(tmp_path, move, monkeypatch):
    release = Event()
    started = Event()

    def hang(path):
        started.set()
        release.wait(10)

    move.side_effect = hang
    monkeypatch.setattr(recycle, "_TIME_LIMIT", 0.2)
    monkeypatch.setattr(recycle, "_GRACE", 0.3)
    first, second = tmp_path / "first", tmp_path / "second"
    first.touch()
    second.touch()

    try:
        begin = time.monotonic()
        result = recycle.recycle_paths([str(first), str(second)])
        elapsed = time.monotonic() - begin

        assert started.is_set() and elapsed < 3
        # The process waits for every other kind of thread when it exits.
        assert [t.daemon for t in threading.enumerate() if t.name == "recycle-bin"] == [True]
        assert f"{first}: Windows did not finish this item within the time limit." in result
        assert f"{second}: Not attempted" in result
        assert recycle._BATCH_LOCK.acquire(timeout=0)
        recycle._BATCH_LOCK.release()
    finally:
        release.set()
    assert move.call_count == 1


def test_a_folder_counted_past_the_deadline_is_not_moved_later(tmp_path, move, monkeypatch):
    worker_done = Event()
    move_paths, size = recycle._move_paths, recycle._size

    def slow_size(*args):
        time.sleep(0.6)  # Longer than the time limit and the grace period together.
        return size(*args)

    def observed_move_paths(*args):
        try:
            move_paths(*args)
        finally:
            worker_done.set()

    monkeypatch.setattr(recycle, "_size", slow_size)
    monkeypatch.setattr(recycle, "_move_paths", observed_move_paths)
    monkeypatch.setattr(recycle, "_TIME_LIMIT", 0.1)
    monkeypatch.setattr(recycle, "_GRACE", 0.1)
    folder = tmp_path / "folder"
    folder.mkdir()

    result = recycle.recycle_paths([str(folder)], recursive=True)

    assert "Windows did not finish this item within the time limit." in result
    assert not worker_done.is_set() and worker_done.wait(5)
    move.assert_not_called()


def test_counting_stops_at_the_deadline(tmp_path):
    for name in ("a", "b", "c"):
        (tmp_path / name).write_bytes(b"x" * 10)
    info = tmp_path.lstat()

    in_time = recycle._size(tmp_path, info, 1_000_000, recycle._Progress(60.0))
    too_late = recycle._size(tmp_path, info, 1_000_000, recycle._Progress(-1.0))

    assert in_time == info.st_size + 30
    assert too_late == info.st_size + 10


def test_a_running_request_makes_the_next_one_wait_then_report_busy(tmp_path, move, monkeypatch):
    monkeypatch.setattr(recycle, "_TIME_LIMIT", 0.1)
    monkeypatch.setattr(recycle, "_GRACE", 0.1)
    path = tmp_path / "file"
    path.touch()

    with recycle._BATCH_LOCK:
        result = recycle.recycle_paths([str(path)])

    move.assert_not_called()
    assert "Another Recycle Bin request is still running." in result and path.is_file()
