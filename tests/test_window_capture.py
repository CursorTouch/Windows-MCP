"""Check rendering, passive capture, menus and display scaling."""

import subprocess
import time
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
import win32con
import win32gui
from PIL import Image

from windows_mcp.desktop import _print_worker, window_capture
from windows_mcp.desktop.views import Status
from windows_mcp.desktop.window_capture import capture_window, open_menus_of
from windows_mcp.desktop.window_list import WindowInfo
from windows_mcp.tree.views import BoundingBox

BLUE, RED, GREEN = (0, 0, 255), (255, 0, 0), (0, 128, 0)


def box(left: int, top: int, right: int, bottom: int) -> BoundingBox:
    return BoundingBox(
        left=left, top=top, right=right, bottom=bottom, width=right - left, height=bottom - top
    )


def picture(width: int, height: int, color: tuple[int, int, int]) -> Image.Image:
    """A picture in one color with a white corner, so that it does not count as blank."""
    image = Image.new("RGB", (width, height), color)
    image.paste((255, 255, 255), (0, 0, width // 4, height // 4))
    return image


def window(handle: int, bounds: BoundingBox | None = None, **changes) -> WindowInfo:
    values = {
        "handle": handle,
        "title": f"Window {handle}",
        "class_name": "AppClass",
        "process_id": 10,
        "process_name": "app.exe",
        "status": Status.NORMAL,
        "bounding_box": bounds or box(100, 100, 500, 400),
    }
    return WindowInfo(**values | changes)


def screen(part: BoundingBox) -> Image.Image:
    return picture(part.width, part.height, GREEN)


def center(image: Image.Image) -> tuple[int, int, int]:
    return image.getpixel((image.width // 2, image.height // 2))


@pytest.fixture
def win(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """Fakes the window manager: which programs hang, what windows draw, what was shown."""
    state = SimpleNamespace(hung=set(), drawings={}, drawn=[], shown=[], windows=[])

    def draw(handle: int, frame: BoundingBox, deadline: float) -> Image.Image | None:
        assert handle not in state.hung, "PrintWindow would block on a hung program"
        state.drawn.append(handle)
        drawing = state.drawings.get(handle, BLUE)
        if callable(drawing):
            drawing = drawing()
        return (
            picture(frame.width, frame.height, drawing) if isinstance(drawing, tuple) else drawing
        )

    user32 = SimpleNamespace(
        ShowWindowAsync=lambda handle, how: state.shown.append((handle, how)),
        UpdateWindow=lambda handle: None,
    )
    monkeypatch.setattr(window_capture, "_user32", user32)
    monkeypatch.setattr(window_capture, "_draw_window", draw)
    monkeypatch.setattr(window_capture, "is_hung", lambda handle, _: handle in state.hung)
    monkeypatch.setattr(window_capture, "is_fully_visible", lambda w: w.visible_percent == 100)
    return state


def test_covered_window_draws_itself(win: SimpleNamespace) -> None:
    covered = window(1, visible_percent=0)

    capture = capture_window(covered, [covered], screen)

    assert (center(capture.image), capture.image.size) == (BLUE, (400, 300))
    assert (capture.bounding_box, capture.from_screen) == (covered.bounding_box, False)
    assert not capture.is_minimized


@pytest.mark.parametrize("drawing", [None, Image.new("RGB", (400, 300))], ids=["fails", "black"])
def test_window_that_does_not_draw_itself_is_copied_from_the_screen(
    win: SimpleNamespace, drawing: Image.Image | None
) -> None:
    win.drawings[1] = drawing
    target = window(1, visible_percent=100)

    capture = capture_window(target, [target], screen)

    assert (center(capture.image), capture.from_screen) == (GREEN, True)
    assert "copied from the screen" in capture.notes[0]


def test_an_empty_picture_is_an_error(win: SimpleNamespace) -> None:
    win.drawings[1] = None
    target = window(1)

    with pytest.raises(ValueError, match="shows nothing that can be captured"):
        capture_window(target, [target], lambda part: Image.new("RGB", (part.width, part.height)))


class TestHungProgram:
    def test_rounded_visibility_does_not_authorize_screen_copy(self, win, monkeypatch):
        win.hung = {1}
        monkeypatch.setattr(window_capture, "is_fully_visible", lambda _: False)
        target = window(1, visible_percent=100)
        with pytest.raises(ValueError, match="covered"):
            capture_window(target, [target], screen)

    def test_visible_window_shows_its_last_state(self, win: SimpleNamespace) -> None:
        win.hung = {1}
        target = window(1, visible_percent=100)

        capture = capture_window(target, [target], screen)

        assert (center(capture.image), win.drawn) == (GREEN, [])
        assert "not answering right now" in capture.notes[0]

    @pytest.mark.parametrize(
        "changes", [{"visible_percent": 90}, {"status": Status.MINIMIZED}], ids=str
    )
    def test_no_picture_of_other_windows(self, win: SimpleNamespace, changes: dict) -> None:
        win.hung = {1}
        target = window(1, **changes)

        with pytest.raises(ValueError, match="is not answering right now"):
            capture_window(target, [target], screen)

        assert (win.drawn, win.shown) == ([], [])

    @pytest.mark.parametrize(
        ("windows_says_hung", "answers", "error", "expected"),
        [
            pytest.param(True, 0, 0, True, id="windows-knows-it"),
            pytest.param(False, 1, 0, False, id="answers"),
            pytest.param(False, 0, 1460, True, id="first-seconds-of-a-hang"),
            pytest.param(False, 0, 5, False, id="may-not-be-asked"),
            pytest.param(False, 0, 1400, False, id="closed-meanwhile"),
        ],
    )
    def test_is_hung_asks_the_program(
        self, monkeypatch, windows_says_hung, answers, error, expected
    ) -> None:
        user32 = SimpleNamespace(
            IsHungAppWindow=lambda _: windows_says_hung,
            SendMessageTimeoutW=MagicMock(return_value=answers),
        )
        monkeypatch.setattr(window_capture, "_user32", user32)
        monkeypatch.setattr(window_capture.ctypes, "get_last_error", lambda: error)

        assert window_capture.is_hung(1, time.monotonic() + 5) is expected

        if not windows_says_hung:
            _, message, *_, flags, timeout, _ = user32.SendMessageTimeoutW.call_args.args
            assert (message, flags) == (win32con.WM_NULL, win32con.SMTO_ABORTIFHUNG)
            assert 0 < timeout <= 2000


class TestMinimizedWindow:
    @pytest.mark.parametrize("draws", [True, False])
    def test_capture_is_passive(self, win, monkeypatch, draws):
        target = window(1, status=Status.MINIMIZED)
        monkeypatch.setattr(
            win32gui, "GetWindowPlacement", lambda _: (0, 0, (), (), (0, 0, 400, 300))
        )
        image = picture(400, 300, BLUE) if draws else None
        if draws:
            image.paste(RED, (100, 100, 200, 200))
        monkeypatch.setattr(window_capture, "_print_window", lambda *_: image)
        if draws:
            assert capture_window(target, [target], screen).is_minimized
        else:
            with pytest.raises(ValueError, match="minimized"):
                capture_window(target, [target], screen)
        assert not win.shown


class TestMenus:
    """The player (handle 1) with an open menu, its submenu and menus of something else."""

    PLAYER = window(1, z_order=5)
    MENU = window(2, box(120, 130, 300, 600), z_order=2, is_menu=True)
    SUBMENU = window(3, box(302, 300, 450, 500), z_order=1, is_menu=True)

    @pytest.mark.parametrize(
        "other",
        [
            pytest.param({"process_id": 99}, id="other-program"),
            pytest.param({"z_order": 7}, id="behind-the-window"),
            pytest.param({"bounding_box": box(900, 900, 990, 990)}, id="far-away"),
            pytest.param({"is_menu": False}, id="dialog"),
        ],
    )
    def test_only_the_menus_of_the_window(self, other: dict) -> None:
        values = {"bounding_box": self.MENU.bounding_box, "z_order": 0, "is_menu": True}
        stranger = window(4, **values | other)

        menus = open_menus_of(self.PLAYER, [stranger, self.SUBMENU, self.MENU, self.PLAYER])

        assert [menu.handle for menu in menus] == [3, 2]

    def test_menu_of_another_process_belongs_to_its_owner(self) -> None:
        menu = window(4, self.MENU.bounding_box, process_id=99, owner=1, is_menu=True)

        assert open_menus_of(self.PLAYER, [menu, self.PLAYER]) == [menu]

    def test_menus_are_drawn_on_top_and_may_stick_out(self, win: SimpleNamespace) -> None:
        win.drawings = {2: RED, 3: GREEN}

        capture = capture_window(self.PLAYER, [self.SUBMENU, self.MENU, self.PLAYER], screen)

        assert capture.bounding_box == box(100, 100, 500, 600)
        assert capture.image.size == (400, 500)
        assert capture.image.getpixel((200 - 100, 550 - 100)) == RED
        assert capture.image.getpixel((440 - 100, 490 - 100)) == GREEN
        assert capture.image.getpixel((480 - 100, 390 - 100)) == BLUE


class TestDrawing:
    """_draw_window with a faked PrintWindow."""

    @pytest.fixture(autouse=True)
    def _window_rect(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # 7 px of invisible border left, right and below.
        monkeypatch.setattr(window_capture.win32gui, "GetWindowRect", lambda _: (93, 100, 507, 407))

    def test_the_invisible_border_is_cut_off(self, monkeypatch) -> None:
        drawn = Image.new("RGB", (414, 307))
        drawn.paste(BLUE, (7, 0, 407, 300))
        monkeypatch.setattr(window_capture, "_own_size", lambda _, width, height: (width, height))
        monkeypatch.setattr(window_capture, "_print_window", lambda *_: drawn)

        image = window_capture._draw_window(1, box(100, 100, 500, 400), 0.0)

        assert (image.size, image.getcolors()) == ((400, 300), [(400 * 300, BLUE)])

    def test_program_enlarged_by_windows_is_drawn_small_and_enlarged(self, monkeypatch) -> None:
        sizes = []

        def print_window(_, width: int, height: int, deadline: float) -> Image.Image:
            sizes.append((width, height))
            return Image.new("RGB", (width, height), BLUE)

        monkeypatch.setattr(window_capture, "_own_size", lambda *_: (276, 205))
        monkeypatch.setattr(window_capture, "_print_window", print_window)

        image = window_capture._draw_window(1, box(100, 100, 500, 400), 0.0)

        assert (sizes, image.size) == ([(276, 205)], (400, 300))

    @pytest.mark.parametrize(
        ("awareness", "window_dpi", "display_dpi", "expected"),
        [
            pytest.param(0, 96, 144, (600, 400), id="unaware-at-150"),
            pytest.param(1, 96, 120, (720, 480), id="system-aware-at-125"),
            pytest.param(1, 144, 144, (900, 600), id="system-aware-on-its-display"),
            pytest.param(2, 96, 144, (900, 600), id="scales-itself"),
        ],
    )
    def test_own_size(self, monkeypatch, awareness, window_dpi, display_dpi, expected) -> None:
        def get_dpi_for_monitor(_, __, x, ___) -> int:
            x._obj.value = display_dpi
            return 0

        user32 = SimpleNamespace(
            GetWindowDpiAwarenessContext=lambda _: 1,
            GetAwarenessFromDpiAwarenessContext=lambda _: awareness,
            GetDpiForWindow=lambda _: window_dpi,
        )
        monkeypatch.setattr(window_capture, "_user32", user32)
        monkeypatch.setattr(
            window_capture, "_shcore", SimpleNamespace(GetDpiForMonitor=get_dpi_for_monitor)
        )
        monkeypatch.setattr(window_capture.win32api, "MonitorFromWindow", lambda *_: 1)

        assert window_capture._own_size(1, 900, 600) == expected


class TestTimeLimit:
    """One deadline for the whole call, however many menus are open."""

    @pytest.fixture
    def clock(self, monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
        clock = SimpleNamespace(now=100.0)
        monkeypatch.setattr(window_capture.time, "monotonic", lambda: clock.now)
        return clock

    def test_window_and_menus_share_one_deadline(self, monkeypatch, clock) -> None:
        waits = []

        def answer(*args) -> int:
            waits.append(args[5] / 1000)
            clock.now += min(1.5, waits[-1])
            return 1

        def run(command, *, timeout, **_) -> SimpleNamespace:
            waits.append(timeout)
            clock.now += min(1.5, timeout)
            width, height = int(command[-2]), int(command[-1])
            pixels = picture(width, height, BLUE).convert("RGBA").tobytes()
            return SimpleNamespace(returncode=0, stdout=pixels)

        user32 = SimpleNamespace(IsHungAppWindow=lambda _: False, SendMessageTimeoutW=answer)
        monkeypatch.setattr(window_capture, "_user32", user32)
        monkeypatch.setattr(window_capture.subprocess, "run", run)
        monkeypatch.setattr(window_capture, "_own_size", lambda _, width, height: (width, height))
        monkeypatch.setattr(
            window_capture.win32gui, "GetWindowRect", lambda _: (100, 100, 500, 400)
        )
        target = window(1, z_order=9)
        menus = [window(n, z_order=n, is_menu=True) for n in (2, 3, 4)]

        with pytest.raises(ValueError, match="did not finish drawing in time"):
            capture_window(target, [*menus, target], screen)

        # Window: asked, drawn. First menu: asked, drawn with what is left. Second menu: only asked.
        assert waits == pytest.approx([2.0, 3.0, 2.0, 0.5, 0.001])
        assert clock.now == pytest.approx(105.001)

    def test_worker_does_not_inherit_the_stdin_of_the_server(self, monkeypatch) -> None:
        run = MagicMock(return_value=SimpleNamespace(returncode=1, stdout=b""))
        monkeypatch.setattr(window_capture.subprocess, "run", run)

        assert window_capture._print_window(1, 40, 30, time.monotonic() + 5) is None

        assert run.call_args.kwargs["stdin"] is subprocess.DEVNULL


class TestPrintWindow:
    """Every GDI object is released, and GetDIBits gets a bitmap that is not selected."""

    @pytest.fixture
    def gdi(self, monkeypatch: pytest.MonkeyPatch) -> MagicMock:
        gdi = MagicMock()
        gdi.GetDC.return_value = 11
        gdi.CreateCompatibleDC.return_value = 12
        gdi.CreateCompatibleBitmap.return_value = 13
        gdi.SelectObject.return_value = 14
        monkeypatch.setattr(_print_worker, "_user32", gdi)
        monkeypatch.setattr(_print_worker, "_gdi32", gdi)
        gdi.GetDIBits.return_value = 30
        return gdi

    @staticmethod
    def calls(gdi: MagicMock) -> list[str]:
        return [call[0] for call in gdi.method_calls]

    def test_order_and_cleanup(self, gdi: MagicMock) -> None:
        assert len(_print_worker._print_window(1, 40, 30)) == 40 * 30 * 4

        assert self.calls(gdi) == [
            "GetDC",
            "CreateCompatibleDC",
            "CreateCompatibleBitmap",
            "SelectObject",
            "PrintWindow",
            "SelectObject",
            "GetDIBits",
            "DeleteObject",
            "DeleteDC",
            "ReleaseDC",
        ]
        assert gdi.SelectObject.call_args.args == (12, 14)

    @pytest.mark.parametrize("failing", ["PrintWindow", "GetDIBits", "CreateCompatibleDC"])
    def test_cleanup_after_a_failure(self, gdi: MagicMock, failing: str) -> None:
        getattr(gdi, failing).return_value = 0

        assert _print_worker._print_window(1, 40, 30) is None

        released = {"DeleteObject", "ReleaseDC"}
        if failing != "CreateCompatibleDC":
            released.add("DeleteDC")
        assert released <= set(self.calls(gdi))

    def test_window_without_a_size(self, gdi: MagicMock) -> None:
        assert _print_worker._print_window(1, 0, 30) is None
        assert self.calls(gdi) == []
