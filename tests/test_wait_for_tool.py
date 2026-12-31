from __future__ import annotations

import asyncio
from collections.abc import Callable

import pytest

from windows_mcp.desktop.views import DesktopState, Status, Window
from windows_mcp.tools.input import register
from windows_mcp.tree.views import (
    BoundingBox,
    Center,
    ScrollElementNode,
    TextElementNode,
    TreeElementNode,
    TreeState,
)


class FakeMCP:
    def __init__(self) -> None:
        self.tools: dict[str, Callable] = {}

    def tool(self, *, name: str, **kwargs: object) -> Callable:
        def decorator(func: Callable) -> Callable:
            self.tools[name] = func
            return func

        return decorator


class FakeDesktop:
    def __init__(self, states: list[DesktopState]) -> None:
        self.states = states
        self.desktop_state: DesktopState | None = None
        self.calls: list[dict[str, object]] = []

    def get_state(self, **kwargs: object) -> DesktopState:
        self.calls.append(kwargs)
        if self.states:
            self.desktop_state = self.states.pop(0)
        if self.desktop_state is None:
            raise RuntimeError("FakeDesktop has no desktop state")
        return self.desktop_state


def _box() -> BoundingBox:
    return BoundingBox(left=0, top=0, right=100, bottom=40, width=100, height=40)


def _window(name: str) -> Window:
    return Window(
        name=name,
        is_browser=False,
        depth=0,
        status=Status.NORMAL,
        bounding_box=_box(),
        handle=123,
        process_id=456,
    )


def _element(
    name: str,
    *,
    window_name: str = "Notepad",
    focused: bool = False,
) -> TreeElementNode:
    return TreeElementNode(
        name=name,
        control_type="Button",
        window_name=window_name,
        bounding_box=_box(),
        center=Center(x=50, y=20),
        metadata={"has_focused": focused},
    )


def _state(
    *,
    active_window_name: str = "Notepad",
    elements: list[TreeElementNode] | None = None,
    dom_texts: list[str] | None = None,
    windows: list[Window] | None = None,
) -> DesktopState:
    active_window = _window(active_window_name)
    return DesktopState(
        active_desktop={"name": "Desktop 1"},
        all_desktops=[],
        active_window=active_window,
        windows=windows or [],
        tree_state=TreeState(
            interactive_nodes=elements or [],
            dom_informative_nodes=[TextElementNode(text=text) for text in (dom_texts or [])],
        ),
    )


def _register_tools(desktop: FakeDesktop) -> dict[str, Callable]:
    mcp = FakeMCP()
    register(mcp, get_desktop=lambda: desktop, get_analytics=lambda: None)
    return mcp.tools


def test_wait_for_text_polls_until_dom_text_appears() -> None:
    desktop = FakeDesktop(
        [
            _state(dom_texts=["Loading"]),
            _state(dom_texts=["Ready for search"]),
        ]
    )
    tools = _register_tools(desktop)

    result = asyncio.run(
        tools["WaitFor"](
            condition="text_exists",
            text="ready",
            timeout=1,
            interval=0.001,
            use_dom=True,
        )
    )

    assert "condition 'text_exists' satisfied" in result
    assert len(desktop.calls) == 2
    assert desktop.calls[0]["use_dom"] is True
    assert desktop.calls[0]["use_vision"] is False


def test_wait_for_active_window_matches_by_window_name() -> None:
    desktop = FakeDesktop([_state(active_window_name="Untitled - Notepad")])
    tools = _register_tools(desktop)

    result = asyncio.run(
        tools["WaitFor"](
            condition="active_window",
            window_name="notepad",
            timeout=1,
            interval=0.001,
        )
    )

    assert "active window matched" in result


def test_wait_for_focused_element_matches_text_and_window() -> None:
    desktop = FakeDesktop(
        [
            _state(
                elements=[
                    _element("Cancel", focused=False),
                    _element("Search", window_name="Command Palette", focused=True),
                ]
            )
        ]
    )
    tools = _register_tools(desktop)

    result = asyncio.run(
        tools["WaitFor"](
            condition="focused_element",
            text="search",
            window_name="palette",
            timeout=1,
            interval=0.001,
        )
    )

    assert "focused element matched 'Search'" in result


def test_wait_for_element_enabled_alias_matches_interactive_node() -> None:
    desktop = FakeDesktop([_state(elements=[_element("Submit", window_name="Checkout")])])
    tools = _register_tools(desktop)

    result = asyncio.run(
        tools["WaitFor"](
            condition="enabled",
            text="submit",
            window_name="checkout",
            timeout=1,
            interval=0.001,
        )
    )

    assert "condition 'element_enabled' satisfied" in result


def test_wait_for_text_requires_text() -> None:
    desktop = FakeDesktop([_state()])
    tools = _register_tools(desktop)

    with pytest.raises(ValueError, match="text is required"):
        asyncio.run(tools["WaitFor"](condition="text_exists"))


def test_wait_for_rejects_invalid_use_dom_boolean_before_capture() -> None:
    desktop = FakeDesktop([_state()])
    tools = _register_tools(desktop)

    with pytest.raises(ValueError, match="use_dom must be true or false"):
        asyncio.run(
            tools["WaitFor"](
                condition="text_exists",
                text="ready",
                use_dom="tru",
            )
        )

    assert desktop.calls == []


@pytest.mark.parametrize(
    ("argument", "value"),
    [
        ("timeout", True),
        ("interval", False),
        ("timeout", float("nan")),
        ("interval", float("inf")),
    ],
)
def test_wait_for_rejects_invalid_timing_before_capture(argument: str, value: object) -> None:
    desktop = FakeDesktop([_state()])
    tools = _register_tools(desktop)

    with pytest.raises(ValueError, match=rf"{argument} must be a finite number"):
        asyncio.run(
            tools["WaitFor"](
                condition="text_exists",
                text="ready",
                **{argument: value},
            )
        )

    assert desktop.calls == []


def test_wait_for_timeout_reports_last_observed_state() -> None:
    desktop = FakeDesktop([_state(active_window_name="Explorer")])
    tools = _register_tools(desktop)

    with pytest.raises(TimeoutError, match="active window was 'Explorer'"):
        asyncio.run(
            tools["WaitFor"](
                condition="active_window",
                window_name="Terminal",
                timeout=0.01,
                interval=0.001,
            )
        )


def test_wait_for_scopes_the_tree_to_the_named_window() -> None:
    """WaitFor asks get_state to walk the window named by window_name."""
    desktop = FakeDesktop(
        [_state(active_window_name="Chrome", elements=[_element("Save", window_name="Save As")])]
    )
    tools = _register_tools(desktop)

    result = asyncio.run(
        tools["WaitFor"](
            condition="element_exists",
            window_name="Save As",
            text="Save",
            timeout=1,
            interval=0.001,
        )
    )

    assert "satisfied" in result
    assert desktop.calls[0]["tree_window_name"] == "Save As"


def test_wait_for_matches_an_edge_title_with_a_zero_width_space() -> None:
    desktop = FakeDesktop(
        [
            _state(
                active_window_name="Microsoft\u200b Edge",
                elements=[_element("Search", window_name="Microsoft\u200b Edge")],
            )
        ]
    )
    tools = _register_tools(desktop)

    result = asyncio.run(
        tools["WaitFor"](
            condition="element_exists",
            window_name="Microsoft Edge",
            text="Search",
            timeout=1,
            interval=0.001,
        )
    )

    assert "satisfied" in result


@pytest.mark.parametrize(
    ("on_screen", "text"),
    [
        ("\ud83c\udf89 Deployed", "\U0001f389 Deployed"),  # an emoji as UIA returns it (#382)
        ("Total:\u00a01\u202f200\u00a0kr", "Total: 1 200 kr"),  # no-break spaces
        ("Save\n   changes", "Save changes"),
        ("Go \ue001to line", "Go to line"),  # an icon, which Snapshot leaves out
        ("Daten\u00adschutz\u00ad\u200berkl\u00e4rung", "Datenschutzerkl\u00e4rung"),
        ("\udb80\udd93Save \udb80\udd93as", "Save as"),  # icons above U+FFFF as UIA returns them
        ("\u200e12/\u200e24/\u200e2026", "12/24/2026"),  # left-to-right marks
        ("Hello, \u2068Sam\u2069!", "Hello, Sam!"),  # a name set apart from the text around it
        ("\u26a0\ufe0f Low disk space", "\u26a0 Low disk space"),
    ],
)
def test_wait_for_finds_text_the_way_it_reads_on_the_screen(on_screen: str, text: str) -> None:
    desktop = FakeDesktop([_state(elements=[_element(on_screen)], dom_texts=[on_screen])])
    tools = _register_tools(desktop)

    for condition in ("text_exists", "element_exists"):
        result = asyncio.run(
            tools["WaitFor"](condition=condition, text=text, timeout=0.01, interval=0.001)
        )
        assert f"condition '{condition}' satisfied" in result


def test_wait_for_finds_a_window_with_an_emoji_in_its_title() -> None:
    desktop = FakeDesktop([_state(active_window_name="\ud83d\udd25 Build\u00a0log")])
    tools = _register_tools(desktop)

    result = asyncio.run(
        tools["WaitFor"](
            condition="active_window",
            window_name="\U0001f525 Build log",
            timeout=0.01,
            interval=0.001,
        )
    )

    assert "satisfied" in result


@pytest.mark.parametrize("text", ["\ue001", "\u200b", "\n", "Savechanges", "Save changes "])
def test_wait_for_does_not_match_text_that_reads_differently(text: str) -> None:
    desktop = FakeDesktop([_state(elements=[_element("Save changes")])])
    tools = _register_tools(desktop)

    with pytest.raises(TimeoutError):
        asyncio.run(
            tools["WaitFor"](condition="element_exists", text=text, timeout=0.01, interval=0.001)
        )


def test_text_exists_scopes_the_tree_and_the_search_to_the_window() -> None:
    """Background windows are not walked by default, so text_exists must target them."""
    desktop = FakeDesktop(
        [
            _state(
                active_window_name="Chrome",
                elements=[_element("Save", window_name="Save As")],
                windows=[_window("Save As")],
            )
        ]
    )
    tools = _register_tools(desktop)

    result = asyncio.run(
        tools["WaitFor"](
            condition="text_exists",
            text="Save",
            window_name="Save As",
            timeout=1,
            interval=0.001,
        )
    )

    assert "condition 'text_exists' satisfied" in result
    assert desktop.calls[0]["tree_window_name"] == "Save As"


def test_text_exists_ignores_text_owned_by_another_window() -> None:
    desktop = FakeDesktop(
        [
            _state(
                active_window_name="Chrome",
                elements=[_element("Ready", window_name="Chrome")],
                windows=[_window("Save As")],
            )
        ]
    )
    tools = _register_tools(desktop)

    with pytest.raises(TimeoutError):
        asyncio.run(
            tools["WaitFor"](
                condition="text_exists",
                text="Ready",
                window_name="Save As",
                timeout=0.05,
                interval=0.001,
            )
        )

    assert desktop.calls[0]["tree_window_name"] == "Save As"


def test_text_exists_reads_the_dom_of_a_background_browser_window() -> None:
    desktop = FakeDesktop(
        [
            _state(
                active_window_name="Notepad",
                dom_texts=["Build finished"],
                windows=[_window("Google Chrome")],
            )
        ]
    )
    tools = _register_tools(desktop)

    result = asyncio.run(
        tools["WaitFor"](
            condition="text_exists",
            text="Build finished",
            window_name="Google Chrome",
            timeout=1,
            interval=0.001,
            use_dom=True,
        )
    )

    assert "condition 'text_exists' satisfied" in result
    assert desktop.calls[0]["tree_window_name"] == "Google Chrome"


def test_text_exists_does_not_read_dom_when_the_scope_matches_no_window() -> None:
    desktop = FakeDesktop(
        [
            _state(
                active_window_name="Chrome",
                dom_texts=["Ready"],
                windows=[_window("Chrome")],
            )
        ]
    )
    tools = _register_tools(desktop)

    with pytest.raises(TimeoutError):
        asyncio.run(
            tools["WaitFor"](
                condition="text_exists",
                text="Ready",
                window_name="Consent dialog",
                timeout=0.05,
                interval=0.001,
                use_dom=True,
            )
        )


def test_text_exists_checks_every_window_with_a_matching_title() -> None:
    desktop = FakeDesktop(
        [
            _state(
                active_window_name="a.txt - Notepad",
                windows=[_window("b.txt - Notepad")],
            )
        ]
    )
    tools = _register_tools(desktop)

    result = asyncio.run(
        tools["WaitFor"](
            condition="text_exists",
            text="b.txt",
            window_name="Notepad",
            timeout=1,
            interval=0.001,
        )
    )

    assert "condition 'text_exists' satisfied" in result


def test_text_exists_without_a_window_still_matches_any_window_title() -> None:
    desktop = FakeDesktop(
        [_state(active_window_name="Chrome", windows=[_window("Save As")])]
    )
    tools = _register_tools(desktop)

    result = asyncio.run(
        tools["WaitFor"](condition="text_exists", text="save as", timeout=1, interval=0.001)
    )

    assert "condition 'text_exists' satisfied" in result
    assert desktop.calls[0]["tree_window_name"] is None
    desktop = FakeDesktop(
        [
            _state(
                active_window_name="Microsoft\u200b Edge",
                elements=[_element("Search", window_name="Microsoft\u200b Edge")],
            )
        ]
    )
    tools = _register_tools(desktop)

    result = asyncio.run(
        tools["WaitFor"](
            condition="element_exists",
            window_name="Microsoft Edge",
            text="Search",
            timeout=1,
            interval=0.001,
        )
    )

    assert "satisfied" in result


def test_active_window_condition_does_not_scope_the_tree() -> None:
    desktop = FakeDesktop([_state(active_window_name="Notepad")])
    tools = _register_tools(desktop)

    asyncio.run(
        tools["WaitFor"](
            condition="active_window",
            window_name="Notepad",
            timeout=1,
            interval=0.001,
        )
    )

    assert desktop.calls[0]["tree_window_name"] is None


def _node(name: str, control_type: str, **metadata: object) -> TreeElementNode:
    node = _element(name)
    node.control_type = control_type
    node.metadata.update(metadata)
    return node


def _scroll_area(control_type: str, name: str = "") -> ScrollElementNode:
    """A scroll area at its end. The tree names one without a name after its type."""
    node = _element(name or control_type)
    return ScrollElementNode(
        name=node.name,
        control_type=control_type,
        window_name=node.window_name,
        bounding_box=node.bounding_box,
        center=node.center,
        metadata={"vertical_scrollable": True, "vertical_scroll_percent": 100.0},
    )


_NODES = [
    _node("Search the shop", "Edit", value="(empty)"),
    _node("Dark mode", "Button", toggle_state="off"),
    _node("Volume", "Slider", value=30.0, min=0.0, max=100.0),
    _node("Orders", "List Item", is_selected=True),
    _node("Country", "Combo Box", value="Norway", expand_collapse_state="collapsed"),
    _node("Notes", "Document", value="Buy milk", selected_text="milk", help_text="Your notes"),
]


@pytest.mark.parametrize(
    "text",
    ["Edit", "Document", "List", "Pane", "off", "100", "true", "false", "empty", "collapsed"],
)
def test_text_exists_does_not_read_the_type_or_state_of_an_element(text: str) -> None:
    waiting = _state(elements=_NODES)
    shown = _state(elements=[*_NODES, _element(f"{text} now")])
    for state in (waiting, shown):
        state.tree_state.scrollable_nodes = [_scroll_area("Pane"), _scroll_area("List")]
    desktop = FakeDesktop([waiting, waiting, shown])
    tools = _register_tools(desktop)

    result = asyncio.run(
        tools["WaitFor"](condition="text_exists", text=text, timeout=5, interval=0.001)
    )

    assert "condition 'text_exists' satisfied" in result
    assert len(desktop.calls) == 3


@pytest.mark.parametrize("text", ["dark mode", "Norway", "buy milk", "your notes", "30", "price"])
def test_text_exists_still_reads_the_name_and_text_of_an_element(text: str) -> None:
    state = _state(elements=_NODES)
    state.tree_state.scrollable_nodes = [_scroll_area("List", "Price list")]
    desktop = FakeDesktop([state])
    tools = _register_tools(desktop)

    result = asyncio.run(
        tools["WaitFor"](condition="text_exists", text=text, timeout=1, interval=0.001)
    )

    assert "condition 'text_exists' satisfied" in result
    assert len(desktop.calls) == 1


def test_element_exists_still_finds_an_element_by_its_type() -> None:
    desktop = FakeDesktop([_state(elements=_NODES)])
    tools = _register_tools(desktop)

    result = asyncio.run(
        tools["WaitFor"](condition="element_exists", text="slider", timeout=1, interval=0.001)
    )

    assert "element matched 'Volume'" in result


class FakeWindowTitles(FakeDesktop):
    """A desktop whose visible window titles change from one poll to the next."""

    def __init__(self, polls: list[list[str]]) -> None:
        super().__init__([])
        self.polls = polls
        self.title_reads = 0

    def visible_window_titles(self) -> list[str]:
        self.title_reads += 1
        return self.polls.pop(0) if len(self.polls) > 1 else self.polls[0]


def test_wait_for_window_closed_polls_until_the_dialog_is_gone() -> None:
    # A dialog that stays open after OK (a refused value) must not go unnoticed.
    desktop = FakeWindowTitles(
        [["Accounts", "Change payment"], ["Accounts", "Change payment"], ["Accounts"]]
    )
    tools = _register_tools(desktop)

    result = asyncio.run(
        tools["WaitFor"](
            condition="window_closed", text="change payment", timeout=1, interval=0.001
        )
    )

    assert "condition 'window_closed' satisfied" in result
    assert "3 attempt(s)" in result
    assert desktop.calls == []


def test_wait_for_window_closed_times_out_naming_the_open_window() -> None:
    desktop = FakeWindowTitles([["Accounts", "Change payment"]])
    tools = _register_tools(desktop)

    with pytest.raises(TimeoutError, match="window 'Change payment' was still open"):
        asyncio.run(
            tools["WaitFor"](
                condition="window_closed",
                window_name="Change payment",
                timeout=0.01,
                interval=0.001,
            )
        )


def test_wait_for_window_exists_matches_a_dialog_title() -> None:
    desktop = FakeWindowTitles([["Accounts"], ["Accounts", "Information"]])
    tools = _register_tools(desktop)

    result = asyncio.run(
        tools["WaitFor"](condition="window_exists", text="information", timeout=1, interval=0.001)
    )

    assert "window 'Information' is open" in result


def test_wait_for_window_conditions_match_an_edge_title_with_a_zero_width_space() -> None:
    tools = _register_tools(FakeWindowTitles([["Start - Microsoft\u200b Edge"]]))

    result = asyncio.run(
        tools["WaitFor"](
            condition="window_exists", text="Microsoft Edge", timeout=1, interval=0.001
        )
    )
    assert "condition 'window_exists' satisfied" in result

    with pytest.raises(TimeoutError, match="was still open"):
        asyncio.run(
            tools["WaitFor"](
                condition="window_closed", text="Microsoft Edge", timeout=0.01, interval=0.001
            )
        )


def test_wait_for_window_conditions_say_that_host_windows_are_not_checked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("WINDOWS_MCP_EXCLUDE_HOST_PROCESS", "true")
    tools = _register_tools(FakeWindowTitles([["Accounts"]]))

    result = asyncio.run(
        tools["WaitFor"](condition="window_closed", text="Terminal", timeout=1, interval=0.001)
    )

    assert "the program that launched this server are not checked" in result


@pytest.mark.parametrize("condition", ["window_exists", "window_closed"])
def test_wait_for_window_conditions_require_a_title(condition: str) -> None:
    desktop = FakeWindowTitles([["Accounts"]])
    tools = _register_tools(desktop)

    with pytest.raises(ValueError, match=f"required when condition is {condition}"):
        asyncio.run(tools["WaitFor"](condition=condition, timeout=1, interval=0.001))

    assert desktop.title_reads == 0


def test_visible_window_titles_keep_every_window_that_may_be_on_screen(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A window missed here reads as closed, so a window that may be on screen, or
    # is open on another virtual desktop, has to stay in the list.
    from windows_mcp.desktop import service
    from windows_mcp.desktop.service import Desktop

    long_title = "Paiement modifié " + "x" * 600
    own_pid = service.os.getpid()
    # handle: (visible, process, cloaked, on the current desktop or None for no answer, title)
    windows = {
        0x10: (True, 4242, False, True, long_title),
        0x20: (False, 4242, False, True, "Hidden"),
        0x30: (True, own_pid, False, True, "AI overlay"),
        0x40: (True, 4242, False, True, ""),
        0x50: (True, 4242, True, False, "On another virtual desktop"),
        0x60: (True, 4242, True, True, "Windows Input Experience"),
        0x70: (True, 5151, False, True, "Terminal: click OK in Change payment"),
        0x80: (True, 4242, False, False, "Just opened"),
        0x90: (True, 4242, True, None, "Desktop unknown"),
    }

    def enum_windows(callback, extra) -> None:
        for handle in windows:
            callback(handle, extra)

    monkeypatch.setattr(service.win32gui, "EnumWindows", enum_windows)
    monkeypatch.setattr(service.win32gui, "FindWindowEx", lambda *_: 0)
    monkeypatch.setattr(service.win32gui, "IsWindowVisible", lambda h: windows[h][0])
    monkeypatch.setattr(
        service.win32process, "GetWindowThreadProcessId", lambda h: (1, windows[h][1])
    )
    monkeypatch.setattr(service, "is_host_window", lambda h: windows[h][1] == 5151)
    monkeypatch.setattr(Desktop, "_is_cloaked", staticmethod(lambda h: windows[h][2]))
    monkeypatch.setattr(
        service,
        "is_window_on_current_desktop",
        lambda h, default=True: default if windows[h][3] is None else windows[h][3],
    )
    monkeypatch.setattr(Desktop, "_whole_window_title", staticmethod(lambda h: windows[h][4]))

    assert Desktop.visible_window_titles() == [
        long_title,
        "On another virtual desktop",
        "Just opened",
        "Desktop unknown",
    ]
