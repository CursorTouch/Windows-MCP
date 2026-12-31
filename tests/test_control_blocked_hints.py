"""Tests for actionable recovery hints in ControlBlocked ToolError JSON payloads."""

from __future__ import annotations

import json

import pytest

from windows_mcp.desktop.control import ControlBlocked
from windows_mcp.tools.control_notifications import ControlToolGate


def test_user_control_includes_wait_and_idle_hint() -> None:
    exc = ControlBlocked(
        "USER_CONTROL",
        {"state": "user", "wait_seconds": 2.4, "idle_timeout_seconds": 3.0},
    )
    payload = json.loads(str(ControlToolGate._blocked(exc)))
    assert payload["code"] == "USER_CONTROL"
    assert payload["status"]["wait_seconds"] == 2.4
    assert "2.4s" in payload["hint"]
    assert "idle_timeout_seconds=3" in payload["hint"]
    assert "ControlStatus" in payload["hint"]


def test_control_preempted_ai_state_checks_progress_without_release() -> None:
    exc = ControlBlocked(
        "CONTROL_PREEMPTED",
        {"state": "ai", "wait_seconds": 0.0, "idle_timeout_seconds": 3.0},
    )
    payload = json.loads(str(ControlToolGate._blocked(exc)))
    assert payload["code"] == "CONTROL_PREEMPTED"
    assert "release=true" not in payload["hint"]
    assert "executed_steps" in payload["hint"]
    assert "ControlStatus" in payload["hint"]


def test_control_preempted_user_state_suggests_waiting_for_ready() -> None:
    exc = ControlBlocked(
        "CONTROL_PREEMPTED",
        {"state": "user", "wait_seconds": 3.0},
    )
    payload = json.loads(str(ControlToolGate._blocked(exc)))
    assert payload["code"] == "CONTROL_PREEMPTED"
    assert "'ready'" in payload["hint"]


def test_takeover_pending_and_denied_hints() -> None:
    tp = json.loads(
        str(
            ControlToolGate._blocked(
                ControlBlocked("TAKEOVER_PENDING", {"state": "takeover_pending"})
            )
        )
    )
    assert "Yield" in tp["hint"]

    denied = json.loads(
        str(ControlToolGate._blocked(ControlBlocked("CONTROL_DENIED", {"state": "user"})))
    )
    assert "denied" in denied["hint"].lower()


def test_unknown_code_omits_hint() -> None:
    payload = json.loads(
        str(ControlToolGate._blocked(ControlBlocked("CONTROL_UNAVAILABLE", {"state": "error"})))
    )
    assert payload == {"code": "CONTROL_UNAVAILABLE", "status": {"state": "error"}}


@pytest.mark.parametrize("wait", [0.0, -1, True, False, None])
def test_wait_until_idle_without_invalid_countdown(wait):
    hint = ControlToolGate._blocked_hint(
        "USER_CONTROL", {"state": "user", "wait_seconds": wait, "idle_timeout_seconds": 10}
    )
    assert "at least" not in hint
    assert "idle_timeout_seconds=10" in hint
    assert "ControlStatus" in hint


@pytest.mark.parametrize(
    ("code", "state", "reason", "expected"),
    [
        ("PHYSICAL_INPUT_HELD", "ready", None, "keys"),
        ("CONTROL_PREEMPTED", "ready", None, "executed_steps"),
        ("CONTROL_PREEMPTED", "takeover_pending", None, "Yield"),
        ("CONTROL_PREEMPTED", "ready", "call_lease_timeout", "stalled"),
    ],
)
def test_recovery_hints(code, state, reason, expected):
    hint = ControlToolGate._blocked_hint(code, {"state": state, "reason": reason})
    assert expected in hint and "ControlStatus" in hint
    assert "release=true" not in hint
    assert ("stalled" in hint) == bool(reason)
