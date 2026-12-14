"""Shortcut key names and MultiSelect input validation (#483).

Natural names like "comma" must work, and bad input must fail before any key is
pressed.
"""

from unittest.mock import MagicMock

import pytest

import windows_mcp.desktop.service as service
from windows_mcp.desktop.service import Desktop


def _desktop(monkeypatch):
    owner = MagicMock()
    monkeypatch.setattr(service, "get_controller", lambda: owner)
    return Desktop.__new__(Desktop), owner


def test_shortcut_rejects_before_any_input(monkeypatch):
    desktop, _ = _desktop(monkeypatch)
    send = MagicMock()
    monkeypatch.setattr(service, "_send_shortcut_vk", send)
    for bad in ("", "ctrl++", "+a", "ctrl+ +s", "ctrl+nonsense"):
        with pytest.raises(ValueError):
            desktop.shortcut(bad)
    send.assert_not_called()


@pytest.mark.parametrize(
    ("shortcut", "expected"),
    [
        ("ctrl+c", [0x11, 0x43]),
        ("ctrl+comma", [0x11, 0xBC]),
        ("ctrl+,", [0x11, 0xBC]),
        ("ctrl+shift+minus", [0x11, 0x10, 0xBD]),
        ("win+backspace", [0x5B, 0x08]),
        ("ctrl+plus", [0x11, 0xBB]),
        ("ctrl+Bracketleft", [0x11, 0xDB]),
        ("ctrl+backslash", [0x11, 0xDC]),
        (" ctrl + period ", [0x11, 0xBE]),
        ("ctrl+shift+)", [0x11, 0x10, 0x30]),
        # Shifted characters pull in the modifier the layout needs.
        ("alt+(", [0x12, 0x10, 0x39]),
    ],
)
def test_shortcut_to_vks(shortcut, expected):
    assert service._shortcut_to_vks(shortcut) == expected


def test_shortcut_presses_modifiers_then_key_and_releases_in_reverse(monkeypatch):
    desktop, owner = _desktop(monkeypatch)
    events = []
    monkeypatch.setattr(service, "_send_shortcut_vk", lambda vk, down: events.append((vk, down)))
    monkeypatch.setattr(service, "sleep", lambda _s: None)

    desktop.shortcut("ctrl+shift+c")

    assert events == [
        (0x11, True),
        (0x10, True),
        (0x43, True),
        (0x43, False),
        (0x10, False),
        (0x11, False),
    ]
    owner.record_step_current.assert_called_once()


def test_shortcut_releases_held_modifiers_when_sending_fails(monkeypatch):
    desktop, _ = _desktop(monkeypatch)
    events = []

    def send(vk, down):
        events.append((vk, down))
        if len(events) == 2:
            raise RuntimeError("input blocked")

    monkeypatch.setattr(service, "_send_shortcut_vk", send)
    monkeypatch.setattr(service, "sleep", lambda _s: None)

    with pytest.raises(RuntimeError):
        desktop.shortcut("ctrl+c")
    assert events[-1] == (0x11, False)


def test_shortcut_still_releases_every_modifier_when_releases_are_blocked(monkeypatch):
    desktop, _ = _desktop(monkeypatch)
    events = []

    def send(vk, down):
        events.append((vk, down))
        # Ctrl and Shift go down; everything after, that key's press included,
        # is blocked.
        if len(events) > 2:
            raise RuntimeError("input blocked")

    monkeypatch.setattr(service, "_send_shortcut_vk", send)
    monkeypatch.setattr(service, "sleep", lambda _s: None)

    with pytest.raises(RuntimeError, match="blocked"):
        desktop.shortcut("ctrl+shift+c")

    assert [(vk, down) for vk, down in events if not down] == [
        (0x10, False),
        (0x11, False),
    ]


@pytest.mark.parametrize(
    ("vk", "down", "expected"),
    [
        (0x43, True, 0x0000),
        (0x43, False, 0x0002),
        (0x26, True, 0x0001),
        (0x26, False, 0x0003),
    ],
)
def test_shortcut_event_flags_mark_extended_keys(vk, down, expected):
    assert service._shortcut_event_flags(vk, down) == expected


def test_blocked_send_input_raises(monkeypatch):
    sent = []

    def send_input(event):
        sent.append(event)
        return 0  # UIPI blocked the event.

    monkeypatch.setattr(service.uia, "SendInput", send_input)
    with pytest.raises(RuntimeError, match="blocked"):
        service._send_shortcut_vk(0x43, True)
    assert len(sent) == 1


@pytest.mark.parametrize("locs", [[[100]], [[1, 2, 3]], [{"x": 1}], [[10, 10], [5]]])
def test_multi_select_validates_before_pressing_ctrl(monkeypatch, locs):
    desktop, owner = _desktop(monkeypatch)
    click = MagicMock()
    monkeypatch.setattr(service.uia, "Click", click)
    with pytest.raises(ValueError):
        desktop.multi_select(press_ctrl=True, locs=locs)
    owner.input_ledger.press.assert_not_called()
    click.assert_not_called()


def test_multi_select_valid_points(monkeypatch):
    desktop, owner = _desktop(monkeypatch)
    click = MagicMock()
    monkeypatch.setattr(service.uia, "Click", click)
    monkeypatch.setattr(service, "sleep", lambda _s: None)
    desktop.multi_select(press_ctrl=True, locs=[[1, 2], (3, 4)])
    assert [c.args[:2] for c in click.call_args_list] == [(1, 2), (3, 4)]
    owner.input_ledger.press.assert_called_once()
    owner.input_ledger.release.assert_called_once_with("key:ctrl")
