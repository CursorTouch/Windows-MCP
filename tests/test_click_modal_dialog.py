"""A click that lands on a disabled window must not report a plain success.

Windows drops mouse input aimed at a window disabled by a modal dialog, so
Click answered "Single left clicked at (124,72)." while nothing happened and
the agent went on from a wrong state (#557).
"""

import asyncio
from collections.abc import Callable
from unittest.mock import MagicMock

import pytest

from windows_mcp.desktop import service
from windows_mcp.desktop.service import Desktop
from windows_mcp.tools.input import register

SINGLE_MONITOR = (0, 0, 1920, 1080)
MAIN_WINDOW = 0x1234
DIALOG_WINDOW = 0x5678


class FakeMCP:
    def __init__(self) -> None:
        self.tools: dict[str, Callable] = {}

    def tool(self, *, name: str, **kwargs: object) -> Callable:
        def decorator(func: Callable) -> Callable:
            self.tools[name] = func
            return func

        return decorator


@pytest.fixture
def desktop(monkeypatch: pytest.MonkeyPatch) -> Desktop:
    """A Desktop that clicks for real but never touches this machine's pointer or windows."""
    instance = Desktop.__new__(Desktop)
    instance.desktop_state = None
    owner = MagicMock()
    owner.checkpoint_current.return_value = None
    owner.record_step_current.return_value = None
    monkeypatch.setattr(service, "get_controller", lambda: owner)
    monkeypatch.setattr(service.uia, "GetVirtualScreenRect", lambda: SINGLE_MONITOR)
    monkeypatch.setattr(service.uia, "Click", lambda *args, **kwargs: None)
    monkeypatch.setattr(service.uia, "SetCursorPos", MagicMock(name="SetCursorPos"))
    monkeypatch.setattr(service.control_overlay, "ripple", lambda x, y: None)
    return instance


def _window_at(
    monkeypatch: pytest.MonkeyPatch,
    enabled: bool,
    title: str = "",
    popup: int | None = None,
) -> None:
    """Answer the Win32 queries as if the point sat on one window of a dialog owner."""
    monkeypatch.setattr(service.win32gui, "WindowFromPoint", lambda point: MAIN_WINDOW)
    monkeypatch.setattr(service.win32gui, "GetAncestor", lambda handle, flag: MAIN_WINDOW)
    monkeypatch.setattr(service.win32gui, "IsWindowEnabled", lambda handle: enabled)
    if popup is None:
        popup = DIALOG_WINDOW if title else 0
    monkeypatch.setattr(service.win32gui, "GetWindow", lambda handle, index: popup)
    monkeypatch.setattr(
        service.win32gui, "GetWindowText", lambda handle: title if handle == DIALOG_WINDOW else ""
    )


def test_a_click_on_a_live_window_adds_no_warning(
    desktop: Desktop, monkeypatch: pytest.MonkeyPatch
) -> None:
    _window_at(monkeypatch, enabled=True)

    assert desktop.click(loc=[100, 200]) == ""


def test_a_click_on_a_disabled_window_is_refused_before_any_input(
    desktop: Desktop, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A click at a window disabled by a modal dialog is dropped, so refuse it (#690)."""
    _window_at(monkeypatch, enabled=False, title="Sign in")
    click = MagicMock(name="Click")
    owner = MagicMock()
    owner.checkpoint_current.return_value = None
    monkeypatch.setattr(service.uia, "Click", click)
    monkeypatch.setattr(service, "get_controller", lambda: owner)

    with pytest.raises(RuntimeError, match="Sign in"):
        desktop.click(loc=[100, 200])

    click.assert_not_called()
    owner.record_step_current.assert_not_called()


@pytest.mark.parametrize("button", ["left", "right", "middle"])
def test_every_click_button_is_refused_on_a_disabled_window(
    desktop: Desktop, monkeypatch: pytest.MonkeyPatch, button: str
) -> None:
    _window_at(monkeypatch, enabled=False, title="Synthetic dialog")
    helpers = {name: MagicMock(name=name) for name in ("Click", "RightClick", "MiddleClick")}
    for name, helper in helpers.items():
        monkeypatch.setattr(service.uia, name, helper)

    with pytest.raises(RuntimeError, match=r"\(100,200\) is disabled by the modal dialog"):
        desktop.click(loc=[100, 200], button=button, clicks=2)

    for helper in helpers.values():
        helper.assert_not_called()


def test_a_click_on_a_disabled_window_without_a_popup_still_warns(
    desktop: Desktop, monkeypatch: pytest.MonkeyPatch
) -> None:
    _window_at(monkeypatch, enabled=False)
    click = MagicMock(name="Click")
    monkeypatch.setattr(service.uia, "Click", click)

    warning = desktop.click(loc=[100, 200])

    assert "modal dialog" in warning
    assert "''" not in warning
    click.assert_called_once_with(100, 200)


def test_an_untitled_popup_still_blocks_the_click(
    desktop: Desktop, monkeypatch: pytest.MonkeyPatch
) -> None:
    _window_at(monkeypatch, enabled=False, popup=DIALOG_WINDOW)
    click = MagicMock(name="Click")
    monkeypatch.setattr(service.uia, "Click", click)

    with pytest.raises(RuntimeError, match="an open modal dialog"):
        desktop.click(loc=[100, 200])

    click.assert_not_called()


def test_a_disabled_window_without_a_distinct_popup_still_warns(
    desktop: Desktop, monkeypatch: pytest.MonkeyPatch
) -> None:
    _window_at(monkeypatch, enabled=False, popup=MAIN_WINDOW)
    click = MagicMock(name="Click")
    monkeypatch.setattr(service.uia, "Click", click)

    warning = desktop.click(loc=[100, 200])

    assert "modal dialog" in warning
    assert "''" not in warning
    click.assert_called_once_with(100, 200)


def test_a_click_that_opens_its_own_dialog_is_not_refused(
    desktop: Desktop, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Both checks run before the click, so a dialog it opens cannot look like a block."""
    state = {"enabled": True}
    _window_at(monkeypatch, enabled=True)
    monkeypatch.setattr(service.win32gui, "IsWindowEnabled", lambda handle: state["enabled"])
    click = MagicMock(name="Click")
    click.side_effect = lambda *args, **kwargs: state.update(enabled=False)
    monkeypatch.setattr(service.uia, "Click", click)

    assert desktop.click(loc=[100, 200]) == ""
    click.assert_called_once_with(100, 200)


def test_multi_select_refuses_a_blocked_point_before_pressing_ctrl_or_clicking(
    desktop: Desktop, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        Desktop,
        "_blocking_popup",
        staticmethod(lambda x, y: "the modal dialog 'Save As'" if x == 300 else None),
    )
    click = MagicMock(name="Click")
    owner = MagicMock()
    owner.checkpoint_current.return_value = None
    monkeypatch.setattr(service.uia, "Click", click)
    monkeypatch.setattr(service, "get_controller", lambda: owner)

    with pytest.raises(RuntimeError, match=r"Nothing was clicked"):
        desktop.multi_select(press_ctrl=True, locs=[[100, 200], [300, 400]])

    click.assert_not_called()
    owner.input_ledger.press.assert_not_called()
    owner.record_step_current.assert_not_called()


def test_a_failing_window_lookup_does_not_break_the_click(
    desktop: Desktop, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A Win32 hiccup while checking the target must not block the click."""

    def boom(*args: object) -> None:
        raise OSError("window is gone")

    click = MagicMock(name="Click")
    monkeypatch.setattr(service.win32gui, "WindowFromPoint", boom)
    monkeypatch.setattr(service.uia, "Click", click)

    assert desktop.click(loc=[100, 200]) == ""
    click.assert_called_once_with(100, 200)


def test_hover_only_reports_no_warning(desktop: Desktop, monkeypatch: pytest.MonkeyPatch) -> None:
    """clicks=0 only moves the pointer, so nothing was dropped."""
    _window_at(monkeypatch, enabled=False, title="Sign in")

    assert desktop.click(loc=[100, 200], clicks=0) == ""
    service.uia.SetCursorPos.assert_called_once_with(100, 200)


def test_the_click_tool_repeats_the_warning(monkeypatch: pytest.MonkeyPatch) -> None:
    desktop = MagicMock()
    desktop.click.return_value = "Warning: the window under the point is disabled."
    mcp = FakeMCP()
    register(mcp, get_desktop=lambda: desktop, get_analytics=lambda: None)

    answer = asyncio.run(mcp.tools["Click"](loc=[10, 20]))

    assert answer == (
        "Single left clicked at (10,20). Warning: the window under the point is disabled."
    )


def test_type_on_a_disabled_window_is_refused_before_any_input(
    desktop: Desktop, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The modal's focused field would take the keys, so Type must not click or send any (#700)."""
    _window_at(monkeypatch, enabled=False, title="Save As")
    send_keys = MagicMock(name="SendKeys")
    click = MagicMock(name="Click")
    monkeypatch.setattr(service.uia, "SendKeys", send_keys)
    monkeypatch.setattr(service.uia, "Click", click)

    with pytest.raises(RuntimeError, match="Save As"):
        desktop.type(loc=[100, 200], text="hello", press_enter=True)

    click.assert_not_called()
    send_keys.assert_not_called()


def test_type_on_a_disabled_window_without_a_popup_still_types(
    desktop: Desktop, monkeypatch: pytest.MonkeyPatch
) -> None:
    _window_at(monkeypatch, enabled=False)
    click = MagicMock(name="Click")
    monkeypatch.setattr(service.uia, "Click", click)
    monkeypatch.setattr(service.uia, "SendKeys", MagicMock(name="SendKeys"))
    monkeypatch.setattr(desktop, "_read_back", lambda *args: ("", True))

    desktop.type(loc=[100, 200], text="hi")

    click.assert_called_once_with(100, 200)
