"""Click/Type must not report success for input that cannot land.

An out-of-range loc used to be accepted silently: SetCursorPos clamps to the
nearest reachable pixel, so the input went somewhere else while the tool still
answered "Typed ... at (5000,5000)" (#439). clear/press_enter honored only the
literal "true", so a plausible "yes" silently meant false (#440).
"""

import asyncio
from collections.abc import Callable

import pytest

from windows_mcp.desktop import service
from windows_mcp.desktop.service import Desktop
from windows_mcp.tools.input import register

# A single 1920x1080 monitor.
SINGLE_MONITOR = (0, 0, 1920, 1080)
# A second monitor left of and above the primary one: points on it are negative
# but perfectly reachable.
SPANNING_MONITORS = (-1920, -200, 3840, 1280)


class FakeMCP:
    def __init__(self) -> None:
        self.tools: dict[str, Callable] = {}

    def tool(self, *, name: str, **kwargs: object) -> Callable:
        def decorator(func: Callable) -> Callable:
            self.tools[name] = func
            return func

        return decorator


class FakeDesktop:
    def __init__(self) -> None:
        self.desktop_state = object()
        self.type_calls: list[dict[str, object]] = []
        self.click_calls: list[dict[str, object]] = []
        self.move_calls: list[dict[str, object]] = []
        self.scroll_calls: list[tuple] = []
        self.multi_select_calls: list[tuple] = []
        self.multi_edit_calls: list[object] = []

    def type(self, **kwargs: object) -> None:
        self.type_calls.append(kwargs)

    def click(self, **kwargs: object) -> None:
        self.click_calls.append(kwargs)

    def move(self, loc: object) -> None:
        self.move_calls.append({"loc": loc})

    def scroll(self, *args: object) -> None:
        self.scroll_calls.append(args)

    def multi_select(self, *args: object) -> None:
        self.multi_select_calls.append(args)

    def multi_edit(self, locs: object) -> list[str]:
        self.multi_edit_calls.append(locs)
        return []

    def get_coordinates_from_label(self, label: int) -> tuple[int, int]:
        return (label * 10, label * 20)

    def get_coordinates_from_labels(self, labels: list[int]) -> list[tuple[int, int]]:
        return [(label * 10, label * 20) for label in labels]


def _tools(desktop: FakeDesktop) -> dict[str, Callable]:
    mcp = FakeMCP()
    register(mcp, get_desktop=lambda: desktop, get_analytics=lambda: None)
    return mcp.tools


@pytest.fixture
def desktop(monkeypatch: pytest.MonkeyPatch) -> Desktop:
    """A Desktop whose every input call fails the test if it is reached."""
    instance = Desktop.__new__(Desktop)
    instance.desktop_state = None
    monkeypatch.setattr(service, "sleep", lambda seconds: None)
    monkeypatch.setattr(service.uia, "GetVirtualScreenRect", lambda: SINGLE_MONITOR)
    monkeypatch.setattr("win32api.MonitorFromPoint", lambda point, flags: 1)
    for name in ("Click", "RightClick", "MiddleClick", "SetCursorPos", "SendKeys"):
        monkeypatch.setattr(
            service.uia,
            name,
            lambda *args, **kwargs: pytest.fail("input must not be sent for a rejected request"),
        )
    return instance


@pytest.fixture
def recorder(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, tuple]]:
    """Record the uia calls a successful request makes."""
    calls: list[tuple[str, tuple]] = []

    def record(name: str) -> Callable:
        def recorded(*args: object, **kwargs: object) -> None:
            calls.append((name, args))

        return recorded

    for name in ("Click", "RightClick", "MiddleClick", "SetCursorPos", "SendKeys"):
        monkeypatch.setattr(service.uia, name, record(name))
    # No focused element: keeps the tests off the real desktop's UIA tree.
    monkeypatch.setattr(service.uia, "GetFocusedControl", lambda: None)
    return calls


@pytest.mark.parametrize(
    "point",
    [
        (-10, -10),
        (5000, 5000),
        (-1, 500),
        (500, -1),
        (1920, 500),
        (500, 1080),
        (1920, 1080),
    ],
)
def test_click_rejects_a_point_off_the_desktop(desktop: Desktop, point: tuple[int, int]) -> None:
    with pytest.raises(ValueError, match="outside the desktop bounds"):
        desktop.click(loc=list(point))


@pytest.mark.parametrize("point", [(-10, -10), (5000, 5000)])
def test_type_rejects_a_point_off_the_desktop(desktop: Desktop, point: tuple[int, int]) -> None:
    with pytest.raises(ValueError, match="outside the desktop bounds"):
        desktop.type(loc=point, text="NEG")


def test_rejection_names_the_point_and_the_bounds(desktop: Desktop) -> None:
    with pytest.raises(ValueError) as excinfo:
        desktop.click(loc=[5000, 5000])

    message = str(excinfo.value)
    assert "(5000,5000)" in message
    assert "x=0..1919" in message
    assert "y=0..1079" in message


def test_hover_only_click_is_validated_too(desktop: Desktop) -> None:
    """clicks=0 positions the cursor, which clamps just the same."""
    with pytest.raises(ValueError, match="outside the desktop bounds"):
        desktop.click(loc=[5000, 5000], clicks=0)


@pytest.mark.parametrize("point", [(0, 0), (1919, 1079), (960, 540)])
def test_click_accepts_a_point_on_the_desktop(
    desktop: Desktop,
    recorder: list[tuple[str, tuple]],
    point: tuple[int, int],
) -> None:
    desktop.click(loc=list(point))

    assert recorder == [("Click", point)]


@pytest.mark.parametrize("point", [(-1920, -200), (-1000, -100), (1919, 1079)])
def test_negative_coordinates_on_a_secondary_monitor_are_accepted(
    desktop: Desktop,
    recorder: list[tuple[str, tuple]],
    monkeypatch: pytest.MonkeyPatch,
    point: tuple[int, int],
) -> None:
    monkeypatch.setattr(service.uia, "GetVirtualScreenRect", lambda: SPANNING_MONITORS)

    desktop.click(loc=list(point))

    assert recorder == [("Click", point)]


@pytest.mark.parametrize("flag", ["clear", "press_enter"])
@pytest.mark.parametrize("value", ["yes", "no", "1", "0", "y", "tru", "TRUEISH", ""])
def test_type_rejects_a_non_boolean_flag_before_sending_input(
    desktop: Desktop,
    flag: str,
    value: str,
) -> None:
    with pytest.raises(ValueError, match=f"{flag} must be true or false"):
        desktop.type(loc=(100, 100), text="EF", **{flag: value})


@pytest.mark.parametrize("value", [True, "true", "True", " TRUE "])
def test_type_honors_every_accepted_true_literal(
    desktop: Desktop,
    recorder: list[tuple[str, tuple]],
    value: bool | str,
) -> None:
    desktop.type(loc=(100, 100), text="EF", press_enter=value)

    assert ("SendKeys", ("{Enter}",)) in recorder


@pytest.mark.parametrize("value", [False, "false", "False", " FALSE "])
def test_type_honors_every_accepted_false_literal(
    desktop: Desktop,
    recorder: list[tuple[str, tuple]],
    value: bool | str,
) -> None:
    desktop.type(loc=(100, 100), text="EF", press_enter=value)

    assert ("SendKeys", ("{Enter}",)) not in recorder


def test_type_clear_selects_the_line_and_deletes_it_without_ctrl_a(
    desktop: Desktop,
    recorder: list[tuple[str, tuple]],
) -> None:
    desktop.type(loc=(100, 100), text="EF", clear="true")

    assert ("SendKeys", ("{Ctrl}a",)) not in recorder
    keys = [args[0] for name, args in recorder if name == "SendKeys"]
    assert keys[:3] == ["{Home}", "{Shift}{End}", "{Back}"]


def test_type_tool_rejects_a_non_boolean_flag_before_calling_the_desktop() -> None:
    fake = FakeDesktop()

    with pytest.raises(ValueError, match="press_enter must be true or false"):
        asyncio.run(_tools(fake)["Type"](text="EF", loc=[100, 100], press_enter="yes"))

    assert fake.type_calls == []


def test_type_tool_passes_parsed_booleans_through() -> None:
    fake = FakeDesktop()

    asyncio.run(_tools(fake)["Type"](text="EF", loc=[100, 100], clear="true", press_enter="false"))

    assert fake.type_calls == [
        {
            "loc": [100, 100],
            "text": "EF",
            "caret_position": "idle",
            "clear": True,
            "press_enter": False,
        }
    ]


@pytest.mark.parametrize("bad_loc", ['{"x": 1, "y": 2}', '"ab"', "123", "not-json"])
def test_click_and_type_reject_non_list_json_loc_before_calling_desktop(bad_loc: str) -> None:
    fake = FakeDesktop()
    tools = _tools(fake)

    with pytest.raises(ValueError, match="JSON array"):
        asyncio.run(tools["Click"](loc=bad_loc))
    with pytest.raises(ValueError, match="JSON array"):
        asyncio.run(tools["Type"](text="hi", loc=bad_loc))

    assert fake.click_calls == []
    assert fake.type_calls == []


def test_json_null_loc_acts_as_missing_when_label_is_provided() -> None:
    fake = FakeDesktop()
    tools = _tools(fake)

    asyncio.run(tools["Click"](label=3, loc="null"))
    asyncio.run(tools["Type"](text="hi", label=3, loc="null"))
    asyncio.run(tools["Move"](label=3, loc="null"))

    assert fake.click_calls == [{"loc": [30, 60], "button": "left", "clicks": 1}]
    assert fake.type_calls == [
        {
            "loc": [30, 60],
            "text": "hi",
            "caret_position": "idle",
            "clear": False,
            "press_enter": False,
        }
    ]
    assert fake.move_calls == [{"loc": [30, 60]}]


@pytest.mark.parametrize("mouse_loc", ["null", [], "[]"])
def test_scroll_null_or_empty_loc_uses_current_mouse_position(mouse_loc: object) -> None:
    fake = FakeDesktop()

    result = asyncio.run(_tools(fake)["Scroll"](loc=mouse_loc))

    assert "the current mouse position" in result
    assert len(fake.scroll_calls) == 1


@pytest.mark.parametrize("bad_loc", [[1], "[1, 2, 3]", '"ab"', '{"x": 1, "y": 2}'])
def test_scroll_rejects_invalid_or_non_list_loc_before_calling_desktop(bad_loc: object) -> None:
    fake = FakeDesktop()

    with pytest.raises(ValueError):
        asyncio.run(_tools(fake)["Scroll"](loc=bad_loc))

    assert fake.scroll_calls == []


@pytest.mark.parametrize("bad_value", ['{"x": 1}', '"ab"', "123", "not-json"])
def test_multi_tools_reject_non_list_json_locs_and_labels(bad_value: str) -> None:
    from windows_mcp.tools.multi import register as register_multi

    fake = FakeDesktop()
    mcp = FakeMCP()
    register_multi(mcp, get_desktop=lambda: fake, get_analytics=lambda: None)

    with pytest.raises(ValueError, match="JSON array"):
        asyncio.run(mcp.tools["MultiSelect"](locs=bad_value))
    with pytest.raises(ValueError, match="JSON array"):
        asyncio.run(mcp.tools["MultiEdit"](labels=bad_value))

    assert fake.multi_select_calls == []
    assert fake.multi_edit_calls == []


def test_multi_tools_treat_json_null_locs_as_missing() -> None:
    from windows_mcp.tools.multi import register as register_multi

    fake = FakeDesktop()
    mcp = FakeMCP()
    register_multi(mcp, get_desktop=lambda: fake, get_analytics=lambda: None)

    asyncio.run(mcp.tools["MultiSelect"](labels="[3]", locs="null"))
    asyncio.run(mcp.tools["MultiEdit"](labels='[[3, "hi"]]', locs="null"))

    assert fake.multi_select_calls == [(True, [[30, 60]])]
    assert fake.multi_edit_calls == [[[30, 60, "hi"]]]
