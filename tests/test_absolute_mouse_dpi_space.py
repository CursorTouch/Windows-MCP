"""Absolute mouse events must normalize in the input coordinate space (#607).

``MOUSEEVENTF_ABSOLUTE`` maps 0..65535 onto the virtual desktop *as the calling
thread sees it*. ``GetSystemMetrics`` is DPI-virtualized, so a per-monitor DPI
aware thread reads physical pixels (2560x1600) while the synthesized input is
delivered in the scaled desktop (1707x1067 at 150%). Normalizing over the
physical size placed every click at 1/scale of the requested point.

These tests pin the *space* rather than a numeric result: ``AbsoluteMouseEvent``
must ask ``GetAbsoluteInputRect()``, and that helper must not invent geometry of
its own. A refactor back to the raw metric reads fails them.
"""

import pytest

from windows_mcp.uia import core


@pytest.fixture
def recorded(monkeypatch: pytest.MonkeyPatch) -> list[tuple[int, int, int]]:
    """Record every mouse_event instead of injecting real input."""
    events: list[tuple[int, int, int]] = []
    monkeypatch.setattr(
        core,
        "mouse_event",
        lambda flags, dx, dy, data, extra: events.append((flags, dx, dy)),
    )
    monkeypatch.setattr(core, "SetCursorPos", lambda x, y: True)
    return events


def test_absolute_events_normalize_in_the_input_space(
    recorded: list[tuple[int, int, int]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The physical rect is deliberately different so the two spaces differ."""
    monkeypatch.setattr(core, "GetAbsoluteInputRect", lambda: (0, 0, 1000, 1000))
    monkeypatch.setattr(core, "GetVirtualScreenRect", lambda: (0, 0, 10000, 10000))

    core.Click(500, 500, waitTime=0)

    assert recorded, "Click must emit at least one mouse_event"
    for _, nx, ny in recorded:
        # 500 / 1000 (input space), not 500 / 10000 (physical space).
        assert nx == round(500 * 65535 / 999)
        assert ny == round(500 * 65535 / 999)


def test_input_rect_delegates_to_the_virtual_screen_rect(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The helper only adds the DPI context; the geometry stays shared."""
    spanning = (-1920, -200, 5760, 2360)
    monkeypatch.setattr(core, "GetVirtualScreenRect", lambda: spanning)

    assert core.GetAbsoluteInputRect() == spanning


def test_click_at_one_hundred_percent_scaling_is_unchanged(
    recorded: list[tuple[int, int, int]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When scaled and physical sizes agree, the normalized values are the same."""
    same = (0, 0, 3840, 2160)
    monkeypatch.setattr(core, "GetAbsoluteInputRect", lambda: same)
    monkeypatch.setattr(core, "GetVirtualScreenRect", lambda: same)

    core.Click(1920, 1080, waitTime=0)

    assert recorded
    for _, nx, ny in recorded:
        assert nx == round(1920 * 65535 / 3839)
        assert ny == round(1080 * 65535 / 2159)
