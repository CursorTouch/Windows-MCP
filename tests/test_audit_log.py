"""Tests for the opt-in JSONL audit log middleware."""

import json
import multiprocessing
import os
import sys
import time

import pytest
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from windows_mcp.infrastructure.audit import (
    AUDIT_LOG_BACKUP_COUNT_ENV,
    AUDIT_LOG_ENV,
    AUDIT_LOG_MAX_BYTES_ENV,
    AuditLogMiddleware,
    audit_log_path,
    redact_arguments,
)


@pytest.fixture(autouse=True)
def _clear_rotation_env(monkeypatch):
    monkeypatch.delenv(AUDIT_LOG_MAX_BYTES_ENV, raising=False)
    monkeypatch.delenv(AUDIT_LOG_BACKUP_COUNT_ENV, raising=False)


def _server(path) -> FastMCP:
    mcp = FastMCP(name="audit-test")
    mcp.add_middleware(AuditLogMiddleware(path))

    @mcp.tool(name="Echo")
    def echo(text: str, loc: list[int] | None = None) -> str:
        return text

    @mcp.tool(name="Fail")
    def fail(path: str) -> str:
        raise ToolError("boom")

    @mcp.tool(name="MultiEdit")
    def multi_edit(labels: list[list] | str | None = None) -> str:
        raise ValueError(f"Invalid label id in item: {labels}")

    return mcp


def _rows(path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_path_is_off_unless_env_var_is_set(monkeypatch, tmp_path):
    monkeypatch.delenv(AUDIT_LOG_ENV, raising=False)
    assert audit_log_path() is None
    monkeypatch.setenv(AUDIT_LOG_ENV, "  ")
    assert audit_log_path() is None
    monkeypatch.setenv(AUDIT_LOG_ENV, str(tmp_path / "audit.jsonl"))
    assert audit_log_path() == tmp_path / "audit.jsonl"


def test_path_expands_user(monkeypatch):
    monkeypatch.setenv(AUDIT_LOG_ENV, "~/audit.jsonl")
    assert not str(audit_log_path()).startswith("~")


async def test_successful_call_is_logged_with_redacted_text(tmp_path):
    log = tmp_path / "logs" / "audit.jsonl"
    await _server(log).call_tool("Echo", {"text": "hunter2", "loc": [10, 20]})

    (row,) = _rows(log)
    assert row["tool"] == "Echo"
    assert row["result"] == "ok" and row["error"] is None
    assert row["arguments"] == {"text": "<redacted 7 chars>", "loc": [10, 20]}
    assert row["duration_ms"] >= 0 and row["ts"]
    assert "hunter2" not in log.read_text(encoding="utf-8")


async def test_failed_call_is_logged_and_error_still_raised(tmp_path):
    log = tmp_path / "audit.jsonl"
    with pytest.raises(ToolError, match="boom"):
        await _server(log).call_tool("Fail", {"path": "C:/x.txt"})

    (row,) = _rows(log)
    assert row["tool"] == "Fail" and row["result"] == "error"
    # Only the exception type is logged: messages can quote the arguments.
    assert row["error"] == "ToolError"
    assert "boom" not in log.read_text(encoding="utf-8")
    assert row["arguments"] == {"path": "C:/x.txt"}


async def test_write_failure_never_breaks_the_tool_call(tmp_path, caplog):
    blocker = tmp_path / "not-a-dir"
    blocker.write_text("", encoding="utf-8")
    result = await _server(blocker / "audit.jsonl").call_tool("Echo", {"text": "hi"})

    assert result.content[0].text == "hi"
    assert "Could not write audit log" in caplog.text


async def test_rows_are_appended_one_per_line(tmp_path):
    log = tmp_path / "audit.jsonl"
    mcp = _server(log)
    await mcp.call_tool("Echo", {"text": "a"})
    await mcp.call_tool("Echo", {"text": "b"})

    assert [r["tool"] for r in _rows(log)] == ["Echo", "Echo"]
    assert b"\r\n" not in log.read_bytes()


@pytest.mark.parametrize("limit", [None, "0"])
def test_rotation_is_opt_in(tmp_path, monkeypatch, limit):
    if limit is not None:
        monkeypatch.setenv(AUDIT_LOG_MAX_BYTES_ENV, limit)
    log = tmp_path / "audit.jsonl"
    log.write_bytes(b"{}\n")
    AuditLogMiddleware(log).write({"tool": "Echo"})
    assert [row.get("tool") for row in _rows(log)] == [None, "Echo"]


@pytest.mark.skipif(sys.platform != "win32", reason="Windows named mutex")
@pytest.mark.parametrize("abandoned", [False, True], ids=["timeout", "abandoned"])
def test_audit_lock_recovery(tmp_path, monkeypatch, caplog, abandoned):
    from unittest.mock import Mock

    import win32event

    log = tmp_path / "audit.jsonl"
    log.write_bytes(b"{}\n")
    monkeypatch.setenv(AUDIT_LOG_MAX_BYTES_ENV, "1")
    mutex = Mock()
    wait = Mock(return_value=win32event.WAIT_ABANDONED if abandoned else win32event.WAIT_TIMEOUT)
    release = Mock()
    monkeypatch.setattr(win32event, "CreateMutex", Mock(return_value=mutex))
    monkeypatch.setattr(win32event, "WaitForSingleObject", wait)
    monkeypatch.setattr(win32event, "ReleaseMutex", release)

    AuditLogMiddleware(log).write({"tool": "Echo"})

    wait.assert_called_once_with(mutex, 1000)
    mutex.Close.assert_called_once_with()
    assert _rows(log)[-1]["tool"] == "Echo"
    if abandoned:
        release.assert_called_once_with(mutex)
        assert _rows(tmp_path / "audit.jsonl.1") == [{}]
    else:
        release.assert_not_called()
        assert len(_rows(log)) == 2
        assert "lock timed out" in caplog.text


@pytest.mark.parametrize("extra", [0, 1])
def test_rotation_counts_utf8_bytes_and_newline(tmp_path, monkeypatch, extra):
    log = tmp_path / "audit.jsonl"
    record = {"ts": "fixed", "tool": "Olá"}
    line = (json.dumps(record, ensure_ascii=False) + "\n").encode("utf-8")
    monkeypatch.setenv(AUDIT_LOG_MAX_BYTES_ENV, str(2 * len(line) - extra))
    log.write_bytes(line)
    AuditLogMiddleware(log).write(record)
    backup = tmp_path / "audit.jsonl.1"
    if extra:
        assert backup.read_bytes() == log.read_bytes() == line
    else:
        assert not backup.exists()
        assert log.read_bytes() == line * 2


@pytest.mark.parametrize("count", [None, 1, 2])
def test_oversized_records_stay_whole_and_backups_are_bounded(tmp_path, monkeypatch, count):
    monkeypatch.setenv(AUDIT_LOG_MAX_BYTES_ENV, "1")
    if count is not None:
        monkeypatch.setenv(AUDIT_LOG_BACKUP_COUNT_ENV, str(count))
    log = tmp_path / "audit.jsonl"
    middleware = AuditLogMiddleware(log)
    for i in range(6):
        middleware.write({"seq": i})
    assert _rows(log)[0]["seq"] == 5
    backups = sorted(tmp_path.glob("audit.jsonl.*"))
    assert len(backups) == (count or 3)
    for index, path in enumerate(backups, 1):
        assert path.name == f"audit.jsonl.{index}"
        (row,) = _rows(path)
        assert row["seq"] == 5 - index


@pytest.mark.parametrize("limit,count", [("-1", "3"), ("bad", "3"), ("1", "0"), ("1", "101")])
def test_invalid_rotation_settings_keep_appending(tmp_path, monkeypatch, caplog, limit, count):
    monkeypatch.setenv(AUDIT_LOG_MAX_BYTES_ENV, limit)
    monkeypatch.setenv(AUDIT_LOG_BACKUP_COUNT_ENV, count)
    log = tmp_path / "audit.jsonl"
    log.write_bytes(b"{}\n")
    AuditLogMiddleware(log).write({"tool": "Echo"})
    assert len(_rows(log)) == 2
    assert "rotation disabled" in caplog.text


@pytest.mark.parametrize("locked_name", ["audit.jsonl", "audit.jsonl.1"])
async def test_failed_rotation_still_appends_and_retries(
    tmp_path, monkeypatch, caplog, locked_name
):
    log = tmp_path / "audit.jsonl"
    monkeypatch.setenv(AUDIT_LOG_MAX_BYTES_ENV, "1")
    mcp = _server(log)
    await mcp.call_tool("Echo", {"text": "first"})
    for i in range(1, 4):
        (tmp_path / f"audit.jsonl.{i}").write_bytes(json.dumps({"seq": i}).encode() + b"\n")
    replace = os.replace

    def locked(src, dst):
        if src == tmp_path / locked_name:
            raise PermissionError("locked")
        replace(src, dst)

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", locked)
        for text in ("second", "retry"):
            result = await mcp.call_tool("Echo", {"text": text})
            assert result.content[0].text == text
    assert "Could not rotate audit log" in caplog.text
    await mcp.call_tool("Echo", {"text": "unlocked"})
    backup = tmp_path / "audit.jsonl.1"
    assert [r["arguments"]["text"] for r in _rows(backup)] == [
        "<redacted 5 chars>",
        "<redacted 6 chars>",
        "<redacted 5 chars>",
    ]
    # Repeated failures must not evict another backup on each attempt.
    assert _rows(tmp_path / "audit.jsonl.2") == [{"seq": 1}]
    assert _rows(tmp_path / "audit.jsonl.3") == [{"seq": 2}]
    assert len(_rows(log)) == 1


def test_redact_arguments():
    long = "x" * 250
    out = redact_arguments(
        {
            "command": "Get-Secret",
            "Content": "file body",
            "value": 42,
            "path": long,
            "labels": [[1, "typed text"]],
            "args": ["--token", "abc"],
            "clear": True,
            "text": None,
        }
    )
    assert out["command"] == "<redacted 10 chars>"
    assert out["Content"] == "<redacted 9 chars>"
    assert out["value"] == 42
    assert out["path"] == "x" * 200 + "...<50 more chars>"
    assert out["labels"] == [[1, "<redacted 10 chars>"]]
    assert out["args"] == ["<redacted 7 chars>", "<redacted 3 chars>"]
    assert out["clear"] is True and out["text"] is None
    assert redact_arguments(None) == {}


async def test_error_message_quoting_arguments_is_not_logged(tmp_path):
    log = tmp_path / "audit.jsonl"
    with pytest.raises(Exception, match="Invalid label id"):
        await _server(log).call_tool("MultiEdit", {"labels": [[1, "hunter2"]]})

    (row,) = _rows(log)
    assert row["result"] == "error"
    # FastMCP wraps the ValueError raised by the tool in a ToolError; log the original type.
    assert row["error"] == "ValueError"
    assert "hunter2" not in log.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        (
            "https://example.com/page?api_key=hunter2&sig=abc",
            "https://example.com/page?<redacted query>",
        ),
        (
            "https://example.com/page#access_token=hunter2",
            "https://example.com/page#<redacted fragment>",
        ),
        (
            "https://example.com/page?sig=hunter2#section",
            "https://example.com/page?<redacted query>#<redacted fragment>",
        ),
        ("https://example.com/page", "https://example.com/page"),
    ],
)
def test_url_query_and_fragment_are_redacted(url, expected):
    out = redact_arguments({"url": url})
    assert out["url"] == expected
    assert "hunter2" not in json.dumps(out)


def test_lists_sent_as_json_strings_are_redacted():
    out = redact_arguments(
        {
            "labels": '[[1,"hunter2"]]',
            "args": '["--token","hunter2"]',
            "locs": '[[640, 410, "hunter2"]]',
            "text": "hunter2",
        }
    )
    assert out["labels"] == [[1, "<redacted 7 chars>"]]
    assert out["args"] == ["<redacted 7 chars>", "<redacted 7 chars>"]
    assert out["locs"] == [[640, 410, "<redacted 7 chars>"]]
    assert "hunter2" not in json.dumps(out)


@pytest.mark.parametrize("key", ["labels", "locs", "args", "Labels"])
def test_invalid_json_list_strings_are_hidden(key):
    out = redact_arguments({key: '[[1,"hunter2"]'})
    assert out[key] == "<redacted 14 chars>"
    assert "hunter2" not in json.dumps(out)


def test_json_scalar_list_strings_are_hidden():
    # A JSON string or number is not a list: hide it rather than log it.
    assert redact_arguments({"args": '"hunter2"'}) == {"args": "<redacted 9 chars>"}


@pytest.mark.skipif(sys.platform != "win32", reason="_build_mcp imports the Windows tools")
@pytest.mark.parametrize("enabled", [True, False])
def test_build_mcp_installs_middleware_only_when_enabled(monkeypatch, tmp_path, enabled):
    from unittest.mock import MagicMock

    import windows_mcp.__main__ as wm
    from windows_mcp import tools as tool_registry
    from windows_mcp.desktop import control as control_module
    from windows_mcp.tools.control_notifications import ControlToolGate

    if enabled:
        monkeypatch.setenv(AUDIT_LOG_ENV, str(tmp_path / "audit.jsonl"))
    else:
        monkeypatch.delenv(AUDIT_LOG_ENV, raising=False)
    monkeypatch.setattr(wm, "_mcp", None)
    monkeypatch.setattr(tool_registry, "register_all", lambda *a, **k: None)
    monkeypatch.setattr(control_module, "get_controller", MagicMock)

    kinds = [type(m) for m in wm._build_mcp().middleware]

    if enabled:
        # Outermost, so refusals from the control gate are recorded as well.
        assert kinds.index(AuditLogMiddleware) < kinds.index(ControlToolGate)
    else:
        assert AuditLogMiddleware not in kinds


async def test_failed_call_logs_the_original_exception_type(tmp_path):
    log = tmp_path / "audit.jsonl"
    mcp = FastMCP(name="audit-timeout-test")
    mcp.add_middleware(AuditLogMiddleware(log))

    @mcp.tool(name="Slow")
    def slow(path: str) -> str:
        raise TimeoutError("slow hunter2")

    with pytest.raises(Exception):
        await mcp.call_tool("Slow", {"path": "C:/x.txt"})

    (row,) = _rows(log)
    assert row["result"] == "error"
    assert row["error"] == "TimeoutError"
    assert "hunter2" not in log.read_text(encoding="utf-8")


async def test_refused_call_with_url_login_does_not_log_credentials(tmp_path):
    log = tmp_path / "audit.jsonl"
    mcp = FastMCP(name="audit-scrape-test")
    mcp.add_middleware(AuditLogMiddleware(log))

    @mcp.tool(name="Scrape")
    def scrape(url: str) -> str:
        raise ValueError("URL must not contain credentials")

    with pytest.raises(Exception):
        await mcp.call_tool("Scrape", {"url": "https://ann:secret@example.com/x?token=abc"})

    (row,) = _rows(log)
    assert row["arguments"]["url"] == "https://<redacted login>@example.com/x?<redacted query>"
    text = log.read_text(encoding="utf-8")
    assert "secret" not in text and "ann:" not in text and "abc" not in text


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        (
            "https://ann:secret@example.com/x?token=abc",
            "https://<redacted login>@example.com/x?<redacted query>",
        ),
        ("https://ann:secret@example.com/x", "https://<redacted login>@example.com/x"),
        ("https://ann@example.com/x", "https://<redacted login>@example.com/x"),
        (
            "https://ann:secret@example.com:8443/x",
            "https://<redacted login>@example.com:8443/x",
        ),
        (
            "https://ann:secret@[::1]:8443/x#frag",
            "https://<redacted login>@[::1]:8443/x#<redacted fragment>",
        ),
        ("https://[::1]:8443/x", "https://[::1]:8443/x"),
        ("https://example.com:8443/x", "https://example.com:8443/x"),
    ],
)
def test_url_login_is_redacted(url, expected):
    out = redact_arguments({"url": url})
    assert out["url"] == expected
    assert "secret" not in json.dumps(out) and "ann" not in json.dumps(out)


def test_unquoted_numbers_in_multiedit_entries_are_redacted():
    out = redact_arguments(
        {
            "locs": [[640, 410, 1234], [10, 20, 56.5]],
            "labels": [[1, 4321], [2, "typed text"]],
        }
    )
    assert out["locs"] == [[640, 410, "<redacted>"], [10, 20, "<redacted>"]]
    assert out["labels"] == [[1, "<redacted>"], [2, "<redacted 10 chars>"]]
    assert "1234" not in json.dumps(out) and "4321" not in json.dumps(out)


def test_unquoted_numbers_in_json_string_multiedit_entries_are_redacted():
    out = redact_arguments(
        {
            "locs": "[[640, 410, 1234]]",
            "labels": "[[1, 4321]]",
        }
    )
    assert out["locs"] == [[640, 410, "<redacted>"]]
    assert out["labels"] == [[1, "<redacted>"]]
    assert "1234" not in json.dumps(out) and "4321" not in json.dumps(out)


def test_multiselect_coordinates_and_label_ids_stay_visible():
    # MultiSelect uses the same keys for [x, y] coordinates and plain label ids.
    out = redact_arguments(
        {
            "locs": [[640, 410], [5, 6]],
            "labels": [1, 2, 3],
        }
    )
    assert out == {"locs": [[640, 410], [5, 6]], "labels": [1, 2, 3]}
    out = redact_arguments({"locs": "[[640, 410]]", "labels": "[1, 2, 3]"})
    assert out == {"locs": [[640, 410]], "labels": [1, 2, 3]}


def _write_audit_rows(log, start, worker, count):
    middleware = AuditLogMiddleware(log)
    start.wait(timeout=45)
    for seq in range(count):
        middleware.write({"ts": "fixed", "worker": worker, "seq": f"{seq:03d}"})


@pytest.mark.skipif(sys.platform != "win32", reason="Windows named mutex")
@pytest.mark.parametrize("rotate", [False, True], ids=["append", "rotate"])
def test_concurrent_processes_share_the_log(tmp_path, monkeypatch, rotate):
    log = tmp_path / "audit.jsonl"
    workers, writes = 4, 100
    # Fixed-size rows make premature rotation visible. Leave room for extra backups.
    row = json.dumps({"ts": "fixed", "worker": 0, "seq": "000"}) + "\n"
    rows_per_file = 20 if rotate else workers * writes
    if rotate:
        monkeypatch.setenv(AUDIT_LOG_MAX_BYTES_ENV, str(rows_per_file * len(row.encode())))
        monkeypatch.setenv(AUDIT_LOG_BACKUP_COUNT_ENV, "30")

    ctx = multiprocessing.get_context("spawn")
    start = ctx.Barrier(workers)
    processes = []
    try:
        for worker in range(workers):
            process = ctx.Process(target=_write_audit_rows, args=(log, start, worker, writes))
            process.start()
            processes.append(process)
        deadline = time.monotonic() + 60
        for process in processes:
            process.join(timeout=max(0, deadline - time.monotonic()))
            assert process.exitcode == 0
    finally:
        for process in processes:
            if process.is_alive():
                process.kill()
                process.join(timeout=5)
            process.close()

    count = workers * writes // rows_per_file
    paths = [tmp_path / f"audit.jsonl.{i}" for i in range(count - 1, 0, -1)] + [log]
    assert set(tmp_path.glob("audit.jsonl*")) == set(paths)
    rows = []
    for path in paths:
        batch = _rows(path)
        assert len(batch) == rows_per_file
        rows.extend(batch)
    for worker in range(workers):
        assert [r["seq"] for r in rows if r["worker"] == worker] == [
            f"{i:03d}" for i in range(writes)
        ]
