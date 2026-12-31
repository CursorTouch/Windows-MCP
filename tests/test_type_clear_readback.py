"""Type's clear must not send Ctrl+A, and Type says what the field reads back.

Ctrl+A is an application shortcut in many programs: in list views it often means
"mark every record", so a clear aimed at a search box ticked every row of the list
behind it. The clear now selects with Home and Shift+End (Ctrl+Home and
Ctrl+Shift+End in multi-line fields) and deletes with Backspace. After typing, the
field is read back through UIA ValuePattern or, for native Win32 Edit controls that
expose no pattern, WM_GETTEXT; a message box that steals focus is reported.
"""

import asyncio
from collections.abc import Callable

import pytest

from windows_mcp.desktop import service
from windows_mcp.desktop.control import ControlBlocked
from windows_mcp.desktop.service import Desktop
from windows_mcp.tools.input import register

SINGLE_MONITOR = (0, 0, 1920, 1080)
ES_MULTILINE = 0x0004
ES_PASSWORD = 0x0020


class FakeValuePattern:
    def __init__(self, field: "FakeField", read_only: bool = False) -> None:
        self.field = field
        self.IsReadOnly = read_only
        self.set_calls: list[str] = []

    @property
    def Value(self) -> str:
        return self.field.text

    def SetValue(self, value: str, waitTime: float = 0) -> bool:
        self.set_calls.append(value)
        self.field.text = value
        return True


class FakeComposition:
    """The range IUIAutomationTextEditPattern::GetActiveComposition returns."""

    def __init__(self, text: str) -> None:
        self.text = text

    def GetText(self, max_length: int = -1) -> str:
        return self.text


class FakeTextEditPattern:
    """A TSF editor's composition: text in the candidate window, not the field."""

    def __init__(self, text: str | None) -> None:
        self.text = text

    def GetActiveComposition(self) -> FakeComposition | None:
        return None if self.text is None else FakeComposition(self.text)


class FakeField:
    """A focused element whose text follows the keys the test sends."""

    window = object()

    def GetTopLevelControl(self) -> object:
        return self.window

    def __init__(
        self,
        text: str = "",
        *,
        control_type: int = service.uia.ControlType.EditControl,
        type_name: str = "EditControl",
        name: str = "",
        class_name: str = "",
        handle: int = 0,
        style: int = 0,
        value_pattern: bool = True,
        read_only: bool = False,
        password: bool = False,
        backspace_clears: bool = True,
        on_type: Callable[[str], str] = lambda key: key,
        composition: str | None = None,
    ) -> None:
        self.text = text
        self.ControlType = control_type
        self.ControlTypeName = type_name
        self.Name = name
        self.ClassName = class_name
        self.NativeWindowHandle = handle
        self.style = style
        self.IsPassword = password
        self.backspace_clears = backspace_clears
        # What a typed key turns into in the field; "" drops it.
        self.on_type = on_type
        self.pattern = FakeValuePattern(self, read_only) if value_pattern else None
        # Text the IME is holding in its candidate window; None when idle.
        self.composition_pattern = (
            FakeTextEditPattern(composition) if composition is not None else None
        )

    def GetPattern(self, pattern_id: int):
        if pattern_id == service.uia.PatternId.ValuePattern:
            return self.pattern
        if pattern_id == service.uia.PatternId.TextEditPattern:
            return self.composition_pattern
        return None


@pytest.fixture
def desktop(monkeypatch: pytest.MonkeyPatch) -> Desktop:
    instance = Desktop.__new__(Desktop)
    instance.desktop_state = None
    monkeypatch.setattr(service, "sleep", lambda seconds: None)
    # The real keyboard layout of the machine running the tests must not decide a message.
    monkeypatch.setattr(instance, "_ime_layout_active", lambda: False)
    monkeypatch.setattr(service.uia, "GetVirtualScreenRect", lambda: SINGLE_MONITOR)
    for name in ("Click", "RightClick", "MiddleClick", "SetCursorPos"):
        monkeypatch.setattr(service.uia, name, lambda *args, **kwargs: None)
    return instance


@pytest.fixture
def focus(monkeypatch: pytest.MonkeyPatch) -> Callable[..., list[str]]:
    """Point keyboard focus at fake fields; returns the keys sent."""

    def install(
        field: FakeField,
        after_typing: FakeField | None = None,
        at_click: FakeField | None = None,
        next_fields: tuple[FakeField, ...] = (),
        box_size: int = 0,
    ) -> list[str]:
        """at_click is the element under the click; by default the focused one."""
        keys: list[str] = []
        state = {"focused": field}
        remaining = iter(next_fields)

        def send_keys(key: str, *args: object, **kwargs: object) -> None:
            keys.append(key)
            target = state["focused"]
            if key == "{Back}":
                if target.backspace_clears:
                    target.text = ""
            elif key in ("{Tab}", "{Enter}"):
                state["focused"] = next(remaining, target)
            elif not key.startswith("{"):
                target.text += target.on_type(key)
                if after_typing is not None:
                    state["focused"] = after_typing
                elif box_size and len(target.text) == box_size:
                    state["focused"] = next(remaining, target)

        monkeypatch.setattr(service.uia, "SendKeys", send_keys)
        monkeypatch.setattr(service.uia, "GetFocusedControl", lambda: state["focused"])
        monkeypatch.setattr(service.uia, "ControlsAreSame", lambda a, b: a is b)
        monkeypatch.setattr(
            service.uia, "ControlFromPoint", lambda x, y: at_click or state["focused"]
        )
        monkeypatch.setattr(service.uia, "GetWindowLong", lambda handle, index: field.style)
        monkeypatch.setattr(service.uia, "GetEditText", lambda handle: field.text)
        return keys

    return install


def test_clear_never_sends_ctrl_a(desktop: Desktop, focus: Callable[..., list[str]]) -> None:
    keys = focus(FakeField("old"))

    desktop.type(loc=(100, 100), text="EF", clear=True)

    assert "{Ctrl}a" not in keys
    assert keys[:3] == ["{Home}", "{Shift}{End}", "{Back}"]


def test_clear_sends_no_keys_to_a_grid_and_warns(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    # A click that lands on a list or grid (e.g. a lookup popup that opened over
    # the field) must not get Home/Shift+End/Backspace: they move the selection.
    grid = FakeField(
        control_type=service.uia.ControlType.DataGridControl,
        type_name="DataGridControl",
        name="Grid",
        value_pattern=False,
    )
    keys = focus(grid)

    note = desktop.type(loc=(100, 100), text="640000014", clear=True)

    assert "{Home}" not in keys and "{Back}" not in keys and "{Ctrl}a" not in keys
    assert note.startswith(
        "Warning: did not clear: the focused element is DataGridControl 'Grid', not a text field."
    )


def test_append_into_a_non_text_element_says_it_cannot_read_back(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    focus(FakeField(type_name="PaneControl", control_type=50033, value_pattern=False))

    note = desktop.type(loc=(100, 100), text="x")

    assert note == "Could not read the text back: the focused element is PaneControl."


def test_clear_uses_ctrl_home_and_ctrl_shift_end_in_a_document(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    field = FakeField(
        "line 1\nline 2",
        control_type=service.uia.ControlType.DocumentControl,
        type_name="DocumentControl",
    )
    keys = focus(field)

    desktop.type(loc=(100, 100), text="EF", clear=True)

    assert keys[:3] == ["{Ctrl}{Home}", "{Ctrl}{Shift}{End}", "{Back}"]


def test_clear_treats_a_multiline_win32_edit_as_multi_line(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    field = FakeField(
        "a\nb",
        control_type=service.uia.ControlType.PaneControl,
        type_name="PaneControl",
        class_name="Edit",
        handle=0x1234,
        style=ES_MULTILINE,
        value_pattern=False,
    )
    keys = focus(field)

    desktop.type(loc=(100, 100), text="EF", clear=True)

    assert keys[:3] == ["{Ctrl}{Home}", "{Ctrl}{Shift}{End}", "{Back}"]


@pytest.mark.parametrize(
    ("caret_position", "key"), [("start", "{Ctrl}{Home}"), ("end", "{Ctrl}{End}")]
)
@pytest.mark.parametrize("kind", ["document", "win32-multiline-edit"])
def test_caret_position_reaches_the_ends_of_a_multi_line_field(
    desktop: Desktop, focus: Callable[..., list[str]], caret_position: str, key: str, kind: str
) -> None:
    # Home and End stop at the ends of the clicked line, so "end" typed into
    # the middle of a document instead of after its last line.
    if kind == "document":
        field = FakeField(
            "line 1\nline 2",
            control_type=service.uia.ControlType.DocumentControl,
            type_name="DocumentControl",
        )
    else:
        field = FakeField("line 1\r\nline 2", class_name="Edit", handle=0x1234, style=ES_MULTILINE)
    keys = focus(field)

    desktop.type(loc=(100, 100), text="EF", caret_position=caret_position)

    assert keys == [key, "E", "F"]


def test_caret_position_ignores_a_multi_line_field_away_from_the_click(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    # UIA can still report the element focused before the click, such as the
    # web page around a grid. Ctrl+End must not go to the grid because that
    # page is multi-line.
    page = FakeField(
        "line 1\nline 2",
        control_type=service.uia.ControlType.DocumentControl,
        type_name="DocumentControl",
    )
    grid = FakeField(control_type=service.uia.ControlType.DataGridControl, type_name="DataGrid")
    keys = focus(page, at_click=grid)

    desktop.type(loc=(100, 100), text="EF", caret_position="end")

    assert keys[0] == "{End}"


@pytest.mark.parametrize(("caret_position", "key"), [("start", "{Home}"), ("end", "{End}")])
def test_caret_position_uses_home_and_end_in_a_single_line_field(
    desktop: Desktop, focus: Callable[..., list[str]], caret_position: str, key: str
) -> None:
    keys = focus(FakeField("abc"))

    desktop.type(loc=(100, 100), text="EF", caret_position=caret_position)

    assert keys == [key, "E", "F"]


def test_read_back_through_wm_gettext_for_a_win32_edit_without_patterns(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    # Older Win32 apps expose their Edit windows to UIA as a bare Pane.
    field = FakeField(
        "2026-10-16",
        control_type=service.uia.ControlType.PaneControl,
        type_name="PaneControl",
        class_name="Edit",
        handle=0x1234,
        value_pattern=False,
    )
    focus(field)

    note = desktop.type(loc=(100, 100), text="2026-11-03", clear=True)

    assert "Cleared PaneControl with Home, Shift+End, Backspace." in note
    assert "Field reads back '2026-11-03'." in note
    assert "Warning" not in note


def test_falls_back_to_value_pattern_when_the_keys_leave_text(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    field = FakeField("old", backspace_clears=False)
    focus(field)

    note = desktop.type(loc=(100, 100), text="EF", clear=True)

    assert field.pattern.set_calls == [""]
    assert "then UIA ValuePattern" in note
    assert "Field reads back 'EF'." in note


def test_warns_when_the_field_cannot_be_emptied(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    focus(FakeField("old", backspace_clears=False, read_only=True))

    note = desktop.type(loc=(100, 100), text="EF", clear=True)

    assert "Warning: EditControl still held text after clearing" in note
    assert "Warning: the field reads back 'oldEF', not the typed text." in note


def test_warns_when_a_message_box_takes_focus_while_typing(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    field = FakeField("")
    button = FakeField(type_name="ButtonControl", name="OK", value_pattern=False)
    focus(field, after_typing=button)

    note = desktop.type(loc=(100, 100), text="640000014", clear=True)

    assert "Warning: focus moved to ButtonControl 'OK' while typing" in note


def test_type_does_not_press_enter_on_a_dialog_button(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    button = FakeField(
        control_type=service.uia.ControlType.ButtonControl,
        type_name="ButtonControl",
        name="OK",
        value_pattern=False,
    )
    keys = focus(FakeField(), after_typing=button)

    with pytest.raises(
        RuntimeError, match="focus moved to ButtonControl 'OK'.*Enter was not pressed"
    ):
        desktop.type(loc=(100, 100), text="x", clear=True, press_enter=True)

    assert "{Enter}" not in keys


@pytest.mark.parametrize("password", [True, False])
def test_enter_after_tab_to_another_field(
    desktop: Desktop, focus: Callable[..., list[str]], password: bool
) -> None:
    name, second = FakeField(), FakeField(password=password)
    if password:
        second.GetPattern = lambda _: pytest.fail("Do not read the password")
    keys = focus(name, next_fields=(second,))

    note = desktop.type(loc=(100, 100), text="ann\tsecret", clear=True, press_enter=True)

    assert (name.text, second.text) == ("ann", "secret")
    assert "focus moved" in note and "secret" not in note
    assert keys.count("{Enter}") == 1 and keys[-1] == "{Enter}"


def test_enter_after_line_breaks_advance_through_cells(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    first, second, third = FakeField(), FakeField(), FakeField()
    keys = focus(first, next_fields=(second, third))

    note = desktop.type(loc=(100, 100), text="1\n2\n3", clear=True, press_enter=True)

    assert (first.text, second.text, third.text) == ("1", "2", "3")
    assert "focus moved" in note
    assert keys[-6:] == ["1", "{Enter}", "2", "{Enter}", "3", "{Enter}"]


def test_a_trailing_line_break_can_advance_to_an_empty_cell(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    cell = FakeField(control_type=service.uia.ControlType.DataItemControl)
    keys = focus(FakeField(), next_fields=(cell,))
    desktop.type(loc=(100, 100), text="1\n", clear=True, press_enter=True)
    assert keys[-3:] == ["1", "{Enter}", "{Enter}"]


@pytest.mark.parametrize(
    "kind",
    [
        service.uia.ControlType.ButtonControl,
        service.uia.ControlType.CheckBoxControl,
        service.uia.ControlType.HyperlinkControl,
    ],
)
@pytest.mark.parametrize("popup", [False, True])
def test_a_final_tab_stays_in_the_same_window(
    desktop: Desktop, focus: Callable[..., list[str]], popup: bool, kind: int
) -> None:
    destination = FakeField(control_type=kind, name="Send")
    if popup:
        destination.window = object()
    keys = focus(FakeField(), next_fields=(FakeField(), destination))

    if popup:
        with pytest.raises(RuntimeError, match="Enter was not pressed"):
            desktop.type(loc=(100, 100), text="Ann\tSmith\t", clear=True, press_enter=True)
        assert "{Enter}" not in keys
    else:
        desktop.type(loc=(100, 100), text="Ann\tSmith\t", clear=True, press_enter=True)
        assert keys[-2:] == ["{Tab}", "{Enter}"]


@pytest.mark.parametrize("text", ["Ann\tSmith", "1\n2\n3"])
def test_a_button_taking_focus_after_navigation_does_not_get_the_final_enter(
    desktop: Desktop, focus: Callable[..., list[str]], text: str
) -> None:
    button = FakeField(control_type=service.uia.ControlType.ButtonControl, name="OK")
    keys = focus(FakeField(), next_fields=(button, button))

    with pytest.raises(RuntimeError, match="Enter was not pressed"):
        desktop.type(loc=(100, 100), text=text, clear=True, press_enter=True)
    assert keys.count("{Enter}") == text.count("\n")


def test_focus_is_checked_again_after_the_last_tab(
    desktop: Desktop, focus: Callable[..., list[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    send = FakeField(control_type=service.uia.ControlType.ButtonControl, name="Send")
    popup = FakeField(control_type=service.uia.ControlType.ButtonControl, name="OK")
    popup.window = object()
    keys = focus(FakeField(), next_fields=(send,))
    focused = service.uia.GetFocusedControl

    def switch_after_readback() -> FakeField:
        if focused() is send:
            monkeypatch.setattr(service.uia, "GetFocusedControl", lambda: popup)
        return focused()

    monkeypatch.setattr(service.uia, "GetFocusedControl", switch_after_readback)
    with pytest.raises(RuntimeError, match="Enter was not pressed"):
        desktop.type(loc=(100, 100), text="Ann\t", clear=True, press_enter=True)
    assert "{Enter}" not in keys


@pytest.mark.parametrize(
    ("size", "password", "text"),
    [(1, False, "123456"), (1, True, "123456"), (4, False, "1234567812345678")],
)
def test_enter_after_a_code_advances_through_boxes(
    desktop: Desktop, focus: Callable[..., list[str]], size: int, password: bool, text: str
) -> None:
    boxes = [FakeField(password=password) for _ in range(len(text) // size)]
    if password:
        for box in boxes:
            box.GetPattern = lambda _: pytest.fail("Do not read a PIN")
    keys = focus(boxes[0], next_fields=tuple(boxes[1:]), box_size=size)

    note = desktop.type(loc=(100, 100), text=text, clear=True, press_enter=True)

    assert [box.text for box in boxes] == [text[i : i + size] for i in range(0, len(text), size)]
    assert "focus moved" in note and text not in note
    assert keys.count("{Enter}") == 1 and keys[-1] == "{Enter}"


def test_enter_follows_a_cell_to_an_unreadable_editor(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    cell = FakeField(control_type=service.uia.ControlType.DataItemControl)
    keys = focus(cell, after_typing=FakeField(value_pattern=False))

    note = desktop.type(loc=(100, 100), text="hello", clear=True, press_enter=True)

    assert "focus moved" in note
    assert keys.count("{Enter}") == 1 and keys[-1] == "{Enter}"


def test_enter_after_the_first_login_field_is_gone(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    def gone() -> object:
        raise RuntimeError("The first field no longer exists")

    name, password = FakeField(), FakeField(password=True)
    name.GetTopLevelControl = gone
    password.GetPattern = lambda _: pytest.fail("Do not read the password")
    keys = focus(name, next_fields=(password,))

    note = desktop.type(loc=(100, 100), text="ann\nsecret", clear=True, press_enter=True)

    assert (name.text, password.text) == ("ann", "secret")
    assert "focus moved" in note and "secret" not in note
    assert keys.count("{Enter}") == 2 and keys[-1] == "{Enter}"


@pytest.mark.parametrize("kind", ["EditControl", "DocumentControl", "ComboBoxControl"])
def test_enter_is_withheld_from_an_empty_field_that_took_focus(
    desktop: Desktop, focus: Callable[..., list[str]], kind: str
) -> None:
    empty = FakeField(control_type=getattr(service.uia.ControlType, kind), on_type=lambda _: "")
    keys = focus(FakeField(), after_typing=empty)
    with pytest.raises(RuntimeError, match="Enter was not pressed"):
        desktop.type(loc=(100, 100), text="hello", clear=True, press_enter=True)
    assert "{Enter}" not in keys


@pytest.mark.parametrize("kind", ["ListItemControl", "MenuItemControl"])
def test_enter_opens_the_highlighted_search_result(
    desktop: Desktop, focus: Callable[..., list[str]], monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    # The browser reports the highlighted result as focused while the caret stays in the box.
    box = FakeField()
    result = FakeField(
        control_type=getattr(service.uia.ControlType, kind), type_name=kind, value_pattern=False
    )
    keys = focus(box)
    monkeypatch.setattr(service.uia, "GetFocusedControl", lambda: result if box.text else box)

    note = desktop.type(loc=(100, 100), text="cat", clear=True, press_enter=True)

    assert box.text == "cat"
    assert "focus moved" in note
    assert keys[-4:] == ["c", "a", "t", "{Enter}"]


@pytest.mark.parametrize(
    "kind",
    [
        "SplitButtonControl",
        "CheckBoxControl",
        "RadioButtonControl",
        "HyperlinkControl",
        "WindowControl",
    ],
)
def test_enter_is_withheld_from_other_parts_of_a_dialog(
    desktop: Desktop, focus: Callable[..., list[str]], kind: str
) -> None:
    popup = FakeField(
        control_type=getattr(service.uia.ControlType, kind), type_name=kind, value_pattern=False
    )
    keys = focus(FakeField(), after_typing=popup)

    with pytest.raises(RuntimeError, match="Enter was not pressed"):
        desktop.type(loc=(100, 100), text="c", clear=True, press_enter=True)

    assert "{Enter}" not in keys


def test_enter_follows_a_search_box_that_opens_a_larger_editor(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    editor = FakeField()

    def expand(first: str) -> str:
        editor.text = first
        return ""

    keys = focus(FakeField(on_type=expand), after_typing=editor)

    note = desktop.type(loc=(100, 100), text="cat", clear=True, press_enter=True)

    assert "The newly focused editor holds the typed text." in note
    assert editor.text == "cat"
    assert keys.count("{Enter}") == 1


def test_matching_text_on_a_dialog_button_does_not_authorize_enter(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    button = FakeField(
        "OK", control_type=service.uia.ControlType.ButtonControl, type_name="ButtonControl"
    )
    keys = focus(FakeField(), after_typing=button)

    with pytest.raises(RuntimeError, match="Enter was not pressed"):
        desktop.type(loc=(100, 100), text="O", clear=True, press_enter=True)

    assert "{Enter}" not in keys


def test_takeover_during_the_final_focus_check_stops_enter(
    desktop: Desktop, focus: Callable[..., list[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    field = FakeField()
    keys = focus(field)
    read_back = False
    taken = False

    def focused() -> FakeField:
        nonlocal read_back, taken
        if field.text:
            taken = read_back
            read_back = True
        return field

    def checkpoint() -> None:
        if taken:
            raise ControlBlocked("CONTROL_PREEMPTED", {"state": "human"})

    monkeypatch.setattr(service.uia, "GetFocusedControl", focused)
    monkeypatch.setattr(service.get_controller(), "checkpoint_current", checkpoint)
    with pytest.raises(ControlBlocked):
        desktop.type(loc=(100, 100), text="x", clear=True, press_enter=True)

    assert "{Enter}" not in keys


@pytest.mark.parametrize("press_enter", [False, True])
def test_clear_only_fails_if_the_old_value_remains(
    desktop: Desktop, focus: Callable[..., list[str]], press_enter: bool
) -> None:
    keys = focus(FakeField("old", backspace_clears=False, read_only=True))
    desktop._BUSY_SECONDS = 0

    with pytest.raises(RuntimeError, match="still held text") as error:
        desktop.type(loc=(100, 100), text="", clear=True, press_enter=press_enter)

    assert ("Enter was not pressed" in str(error.value)) == press_enter
    assert "{Enter}" not in keys


def test_never_reads_back_a_password_field(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    focus(FakeField("", password=True))

    note = desktop.type(loc=(100, 100), text="secret", clear=True)

    assert "secret" not in note


def test_append_reads_back_without_clearing(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    keys = focus(FakeField("ab"))

    note = desktop.type(loc=(100, 100), text="c")

    assert "{Back}" not in keys
    assert note == "Field reads back 'abc'."


def test_long_values_are_cut_in_the_answer(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    focus(FakeField("x" * 500))

    note = desktop.type(loc=(100, 100), text="y")

    assert len(note) < 260
    assert note.endswith("…'.")


def _mirror(key: str) -> str:
    # The substitution reported in #655: each letter became its mirror in the alphabet.
    return chr(ord("a") + ord("z") - ord(key)) if key.islower() else key


def test_wrong_characters_fail_and_are_not_submitted(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    # #655: "notepad" arrived as "mlgvkzw" and Type still reported success, so an
    # agent believed it worked, and press_enter would have run the wrong command.
    keys = focus(FakeField("", on_type=_mirror))

    with pytest.raises(RuntimeError) as error:
        desktop.type(loc=(100, 100), text="notepad", press_enter=True)

    assert str(error.value) == (
        "The typed text did not arrive: the field reads back 'mlgvkzw'. Enter was not pressed."
    )
    assert "{Enter}" not in keys


def test_text_lost_after_a_clear_fails_with_the_clear_note(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    # #656: the clear emptied the field, then none of the typed characters arrived.
    keys = focus(FakeField("cmd", on_type=lambda key: ""))

    with pytest.raises(RuntimeError) as error:
        desktop.type(loc=(100, 100), text="notepad", clear=True, press_enter=True)

    assert str(error.value) == (
        "Cleared EditControl with Home, Shift+End, Backspace."
        " The typed text did not arrive: the field reads back ''."
        " Enter was not pressed."
    )
    assert "{Enter}" not in keys


@pytest.mark.parametrize(
    ("on_type", "read_back"),
    [
        (str.upper, "NOTEPAD"),  # a field that upper-cases its input
        (lambda key: key + ".exe" if key == "d" else key, "notepad.exe"),  # autocomplete
    ],
)
def test_a_field_that_changes_the_text_around_it_does_not_fail(
    desktop: Desktop,
    focus: Callable[..., list[str]],
    on_type: Callable[[str], str],
    read_back: str,
) -> None:
    keys = focus(FakeField("", on_type=on_type))

    note = desktop.type(loc=(100, 100), text="notepad", clear=True, press_enter=True)

    assert f"reads back '{read_back}'" in note
    assert keys[-1] == "{Enter}"


def test_a_failed_type_under_a_cjk_layout_points_at_the_ime(
    monkeypatch: pytest.MonkeyPatch, desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    # #655: the Run dialog is a classic Edit control, which cannot report a pending
    # composition, so the hint goes by the keyboard layout.
    monkeypatch.setattr(desktop, "_ime_layout_active", lambda: True)
    focus(FakeField("", on_type=lambda key: ""))

    with pytest.raises(RuntimeError) as error:
        desktop.type(loc=(100, 100), text="notepad")

    assert str(error.value) == (
        "The typed text did not arrive: the field reads back ''."
        " The keyboard layout is Chinese, Japanese or Korean: its input method"
        " editor (IME) can hold the typed keys back. Switch it to English mode"
        " and try again."
    )


def test_a_failed_type_under_another_layout_does_not_mention_the_ime(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    focus(FakeField("", on_type=lambda key: ""))

    with pytest.raises(RuntimeError) as error:
        desktop.type(loc=(100, 100), text="notepad")

    assert str(error.value) == "The typed text did not arrive: the field reads back ''."


def test_a_landed_type_under_a_cjk_layout_does_not_mention_the_ime(
    monkeypatch: pytest.MonkeyPatch, desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    monkeypatch.setattr(desktop, "_ime_layout_active", lambda: True)
    focus(FakeField(""))

    assert "IME" not in desktop.type(loc=(100, 100), text="notepad")


def test_a_detected_composition_is_named_once_under_a_cjk_layout(
    monkeypatch: pytest.MonkeyPatch, desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    # The detected composition is the more exact message, so the layout hint stays out.
    monkeypatch.setattr(desktop, "_ime_layout_active", lambda: True)
    focus(FakeField("", on_type=lambda key: "", composition="no't"))

    with pytest.raises(RuntimeError) as error:
        desktop.type(loc=(100, 100), text="notepad")

    assert "An IME composition may be pending" in str(error.value)
    assert "keyboard layout" not in str(error.value)


@pytest.mark.parametrize(
    ("layout", "expected"),
    [
        (0x08040804, True),  # Chinese (Simplified, China)
        (0x04040404, True),  # Chinese (Traditional, Taiwan)
        (0x04110411, True),  # Japanese
        (0x04120412, True),  # Korean
        (-0x1FEFF7FC, True),  # an IME handle (0xE0100804) as the signed value pywin32 returns
        (0x04090409, False),  # English (United States)
        (0x04070407, False),  # German
        (0x041E041E, False),  # Thai
    ],
)
def test_ime_layout_is_read_from_the_foreground_window(
    monkeypatch: pytest.MonkeyPatch, layout: int, expected: bool
) -> None:
    threads: list[int] = []
    monkeypatch.setattr(service.win32gui, "GetForegroundWindow", lambda: 1234)
    monkeypatch.setattr(service.win32process, "GetWindowThreadProcessId", lambda hwnd: (77, 99))
    monkeypatch.setattr(
        service.win32api, "GetKeyboardLayout", lambda thread: threads.append(thread) or layout
    )

    assert Desktop.__new__(Desktop)._ime_layout_active() is expected
    assert threads == [77]


def test_ime_layout_that_cannot_be_read_counts_as_not_active(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail(*args: object) -> int:
        raise OSError("no foreground window")

    monkeypatch.setattr(service.win32gui, "GetForegroundWindow", fail)

    assert Desktop.__new__(Desktop)._ime_layout_active() is False


def _separated(after: dict[int, str], replace: dict[int, str] | None = None):
    """A field that formats what is typed: inserts a separator after the n-th key."""
    count = [0]

    def on_type(key: str) -> str:
        count[0] += 1
        key = (replace or {}).get(count[0], key)
        return key + after.get(count[0], "")

    return on_type


@pytest.mark.parametrize(
    ("text", "on_type", "read_back"),
    [
        ("1234567890", _separated({3: ") ", 6: "-"}), "123) 456-7890"),  # a phone mask
        ("1234567", _separated({1: ",", 4: ","}), "1,234,567"),  # thousands separators
        ("20261203", _separated({4: "-", 6: "-"}), "2026-12-03"),  # a date picker
    ],
)
def test_a_field_that_formats_the_text_does_not_fail(
    desktop: Desktop,
    focus: Callable[..., list[str]],
    text: str,
    on_type: Callable[[str], str],
    read_back: str,
) -> None:
    keys = focus(FakeField("", on_type=on_type))

    note = desktop.type(loc=(100, 100), text=text, clear=True, press_enter=True)

    assert f"reads back '{read_back}'" in note
    assert keys[-1] == "{Enter}"


def test_a_wrong_digit_in_a_formatted_field_still_fails(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    # Separators are ignored, the digits are not: 1,234,568 is not 1234567.
    keys = focus(FakeField("", on_type=_separated({1: ",", 4: ","}, replace={7: "8"})))

    with pytest.raises(RuntimeError, match="did not arrive: the field reads back '1,234,568'"):
        desktop.type(loc=(100, 100), text="1234567", press_enter=True)

    assert "{Enter}" not in keys


def test_text_made_only_of_symbols_is_compared_as_typed(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    focus(FakeField(""))
    assert "reads back '---'" in desktop.type(loc=(100, 100), text="---")

    focus(FakeField("", on_type=lambda key: ""))  # nothing arrives
    with pytest.raises(RuntimeError, match="did not arrive"):
        desktop.type(loc=(100, 100), text="---")


def test_a_pending_ime_composition_is_named_in_the_error(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    # #655: under a Chinese IME the keys go into the composition, so the field stays
    # empty. The text is not lost, and the error says where it went.
    keys = focus(FakeField("", on_type=lambda key: "", composition="no't"))

    with pytest.raises(RuntimeError) as error:
        desktop.type(loc=(100, 100), text="notepad", press_enter=True)

    assert str(error.value) == (
        "The typed text did not arrive: the field reads back ''."
        " An IME composition may be pending: the keys went to the IME's candidate window,"
        " not the field. Switch the IME to English mode, or type 20 or more characters,"
        " then try again. Enter was not pressed."
    )
    assert "{Enter}" not in keys


def test_an_idle_ime_keeps_the_plain_error(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    # The composition was committed or cancelled already: the text really is missing.
    focus(FakeField("", on_type=lambda key: "", composition=None))

    with pytest.raises(RuntimeError) as error:
        desktop.type(loc=(100, 100), text="notepad")

    assert str(error.value) == "The typed text did not arrive: the field reads back ''."


class UnreadableCompositionField(FakeField):
    """A control whose TextEditPattern query fails, as a stale element would."""

    def GetPattern(self, pattern_id: int):
        if pattern_id == service.uia.PatternId.TextEditPattern:
            raise RuntimeError("element is not available")
        return super().GetPattern(pattern_id)


def test_a_failing_composition_query_keeps_the_plain_error(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    focus(UnreadableCompositionField("", on_type=lambda key: ""))

    with pytest.raises(RuntimeError) as error:
        desktop.type(loc=(100, 100), text="notepad")

    assert str(error.value) == "The typed text did not arrive: the field reads back ''."


class FakeMCP:
    def __init__(self) -> None:
        self.tools: dict[str, Callable] = {}

    def tool(self, *, name: str, **kwargs: object) -> Callable:
        def decorator(func: Callable) -> Callable:
            self.tools[name] = func
            return func

        return decorator


class NotingDesktop:
    desktop_state = object()

    def type(self, **kwargs: object) -> str:
        return "Field reads back 'EF'."


def test_type_tool_appends_the_desktop_note() -> None:
    mcp = FakeMCP()
    register(mcp, get_desktop=lambda: NotingDesktop(), get_analytics=lambda: None)

    result = asyncio.run(mcp.tools["Type"](text="EF", loc=[100, 100], clear=True))

    assert result == "Typed EF at (100,100). Field reads back 'EF'."


@pytest.mark.parametrize(
    ("name", "text"),
    [("", "Warning: low disk"), ("Warning: threshold", "30")],
    ids=["typed-text", "field-name"],
)
def test_multi_edit_does_not_mark_the_word_warning_in_a_clean_field(
    desktop: Desktop, focus: Callable[..., list[str]], name: str, text: str
) -> None:
    # The word also stands in the field's own text or name. Marking it there changed
    # that text and made MultiEdit show the note of a clean field as a warning.
    focus(FakeField("old", name=name))

    [note] = desktop.multi_edit([(100, 200, text)])

    label = f"EditControl '{name}'" if name else "EditControl"
    assert note == f"Cleared {label} with Home, Shift+End, Backspace. Field reads back '{text}'."


def test_multi_edit_marks_a_warning_first_and_after_the_clear_note(
    desktop: Desktop, focus: Callable[..., list[str]]
) -> None:
    focus(FakeField("old ", backspace_clears=False, read_only=True))
    [not_cleared] = desktop.multi_edit([(100, 200, "30")])
    assert not_cleared.startswith("Warning at (100,200): EditControl still held text")
    assert "Warning at (100,200): the field reads back 'old 30'" in not_cleared

    focus(FakeField("old"), after_typing=FakeField(type_name="ButtonControl", name="OK"))
    [moved] = desktop.multi_edit([(100, 240, "3")])
    assert "Backspace. Warning at (100,240): focus moved to ButtonControl 'OK'" in moved


@pytest.fixture
def form(
    monkeypatch: pytest.MonkeyPatch, desktop: Desktop, focus: Callable[..., list[str]]
) -> dict[tuple[int, int], FakeField]:
    """Three fields; a click moves the focus to the field at that point."""
    zip_code = FakeField("old", name="Zip")
    # Takes five characters, like an HTML input with maxlength=5.
    zip_code.on_type = lambda key: key if len(zip_code.text) < 5 else ""
    fields = {
        (100, 100): FakeField("old", name="Name"),
        (100, 200): zip_code,
        (100, 300): FakeField("old", name="City"),
    }
    monkeypatch.setattr(service.uia, "Click", lambda x, y, **kwargs: focus(fields[x, y]))
    return fields


def test_multi_edit_says_which_fields_it_filled_when_one_fails(
    desktop: Desktop, form: dict[tuple[int, int], FakeField]
) -> None:
    with pytest.raises(RuntimeError) as error:
        desktop.multi_edit([(100, 100, "Ann"), (100, 200, "12345-6789"), (100, 300, "Boston")])

    assert str(error.value) == (
        "Filled 1 of 3 fields: (100,100).\n"
        "Failed at (100,200): Cleared EditControl 'Zip' with Home, Shift+End, Backspace."
        " The typed text did not arrive: the field reads back '12345'.\n"
        "Not reached: (100,300)."
    )
    assert [field.text for field in form.values()] == ["Ann", "12345", "old"]


def test_multi_edit_says_which_fields_it_filled_before_a_dialog_opened(
    monkeypatch: pytest.MonkeyPatch, desktop: Desktop, form: dict[tuple[int, int], FakeField]
) -> None:
    # "Nothing was typed" is only true for the last field.
    popup = "the modal dialog 'Unknown zip code'"
    monkeypatch.setattr(
        Desktop,
        "_blocking_popup",
        staticmethod(lambda x, y: popup if form[100, 200].text == "00000" else None),
    )

    with pytest.raises(RuntimeError) as error:
        desktop.multi_edit([(100, 100, "Ann"), (100, 200, "00000"), (100, 300, "Boston")])

    assert str(error.value) == (
        "Filled 2 of 3 fields: (100,100), (100,200).\n"
        f"Failed at (100,300): The window at (100,300) is disabled by {popup}."
        " Nothing was typed; target the dialog instead."
    )


def test_multi_edit_says_which_fields_it_filled_when_windows_refuses_a_click(
    monkeypatch: pytest.MonkeyPatch, desktop: Desktop, form: dict[tuple[int, int], FakeField]
) -> None:
    # SetCursorPos fails like this while a UAC prompt or an elevated window is in front.
    click = service.uia.Click

    def click_until_refused(x: int, y: int, **kwargs: object) -> None:
        if (x, y) == (100, 200):
            raise PermissionError(5, "SetCursorPos failed")
        click(x, y, **kwargs)

    monkeypatch.setattr(service.uia, "Click", click_until_refused)

    with pytest.raises(PermissionError) as error:
        desktop.multi_edit([(100, 100, "Ann"), (100, 200, "12345"), (100, 300, "Boston")])

    assert str(error.value) == (
        "Filled 1 of 3 fields: (100,100).\n"
        "Failed at (100,200): [Errno 5] SetCursorPos failed\n"
        "Not reached: (100,300)."
    )


def test_multi_edit_keeps_the_warnings_of_filled_fields_when_a_later_one_fails(
    desktop: Desktop, form: dict[tuple[int, int], FakeField]
) -> None:
    form[100, 100] = FakeField("old ", backspace_clears=False, read_only=True)

    with pytest.raises(RuntimeError) as error:
        desktop.multi_edit([(100, 100, "30"), (100, 200, "12345-6789")])

    lines = str(error.value).splitlines()
    assert lines[0] == "Filled 1 of 2 fields: (100,100)."
    assert lines[1].startswith("Warning at (100,100): EditControl still held text")
    assert lines[2].startswith("Failed at (100,200): ")


def test_multi_edit_leaves_the_error_of_a_single_field_alone(
    desktop: Desktop, form: dict[tuple[int, int], FakeField]
) -> None:
    with pytest.raises(RuntimeError, match="^Cleared EditControl 'Zip' .* did not arrive"):
        desktop.multi_edit([(100, 200, "12345-6789")])


def test_multi_edit_passes_a_takeover_on_unchanged(
    monkeypatch: pytest.MonkeyPatch, desktop: Desktop
) -> None:
    taken = ControlBlocked("CONTROL_PREEMPTED", {"state": "human"})

    def type_until_taken(loc: tuple[int, int], **kwargs: object) -> str:
        if loc == (100, 200):
            raise taken
        return ""

    monkeypatch.setattr(desktop, "type", type_until_taken)

    with pytest.raises(ControlBlocked) as error:
        desktop.multi_edit([(100, 100, "Ann"), (100, 200, "30")])

    assert error.value is taken
