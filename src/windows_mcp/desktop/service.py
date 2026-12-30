from windows_mcp.desktop.utils import (
    as_bool,
    find_app_name,
    find_window_title,
    is_program_file,
    is_shared_file,
    normalize_window_title,
    repair_surrogates,
    resolve_known_folder_guid_path,
)
from windows_mcp.powershell import PowerShellExecutor
from windows_mcp.powershell.service import _prepare_env
from windows_mcp.vdm.core import (
    get_all_desktops,
    get_current_desktop,
    is_window_on_current_desktop,
)
from windows_mcp.desktop.views import DesktopState, Window, Browser, Status, Size, Display
from windows_mcp.tree.views import (
    BoundingBox,
    TreeElementNode,
    TreeState,
    SemanticNode,
    ScrollElementNode,
)
from PIL import ImageFont, ImageDraw, Image
from windows_mcp.tree.service import Tree, _excluded_process_names, _window_process_name
from windows_mcp.tree.host_process import (
    FOCUSED_HOST_WINDOW_NOTE,
    count_host_windows,
    host_exclusion_enabled,
    host_windows_note,
    is_host_window,
)
from windows_mcp.desktop import screenshot as screenshot_capture
from windows_mcp.desktop.control import ControlBlocked, get_controller
from windows_mcp.desktop.control_context import current_request_closed, get_step_count
from windows_mcp.desktop import flash_overlay
from windows_mcp.desktop import window_capture
from windows_mcp.desktop import window_list as win32_windows
from windows_mcp.infrastructure import safe_get
from windows_mcp.desktop import control_overlay
from collections.abc import Callable, Iterator
from contextlib import contextmanager, nullcontext
from dataclasses import replace
from itertools import pairwise
from locale import getpreferredencoding
from typing import TYPE_CHECKING, Literal
from markdownify import MarkdownConverter
from rapidfuzz import fuzz, process
from rapidfuzz.utils import default_process
from threading import RLock
from time import monotonic, sleep, time, perf_counter
from psutil import Process, pid_exists
from win32com.shell import shell, shellcon
import comtypes.client
import pywintypes
import math
import win32process
import win32api
import win32gui
import win32con
import requests
import logging
import random
import ctypes
import ctypes.wintypes
import codecs
import re
import os
import io

_LATIN1_DROP = {code: None for code in range(128, 256)}


def _similar_names(query: str, choices: list[str]) -> list[str]:
    """Return up to three choices close to *query*, using the previous matcher.

    RapidFuzz's default processor keeps characters that the old matcher stripped
    from Latin-1, and its raw WRatio scores then fall under the cutoff of 70.
    """

    def prepare(value: str) -> str:
        return default_process(str(value).translate(_LATIN1_DROP)) or ""

    prepared = [prepare(choice) for choice in choices]
    matches = process.extract(
        prepare(query),
        prepared,
        scorer=fuzz.WRatio,
        processor=None,
        score_cutoff=70,
        limit=3,
    )
    return [choices[index] for _, _, index in matches]


logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

import windows_mcp.uia as uia  # noqa: E402

if TYPE_CHECKING:
    from windows_mcp.infrastructure.application_scope import ApplicationScope

# Key name aliases for shortcut keys that differ from UIA SpecialKeyNames
_KEY_ALIASES = {
    "backspace": "Back",
    "capslock": "Capital",
    "scrolllock": "Scroll",
    "windows": "Win",
    "command": "Win",
    "option": "Alt",
    # Natural names for punctuation keys (US layout).
    "comma": ",",
    "period": ".",
    "dot": ".",
    "minus": "-",
    "dash": "-",
    "hyphen": "-",
    "equal": "=",
    "equals": "=",
    # "+" itself needs Shift and would be typed as a Unicode packet, not a key chord;
    # the "=/+" key is what apps bind for Ctrl+Plus (zoom in).
    "plus": "=",
    "semicolon": ";",
    "slash": "/",
    "backslash": "\\",
    "grave": "`",
    "backtick": "`",
    "bracketleft": "[",
    "lbracket": "[",
    "bracketright": "]",
    "rbracket": "]",
    "apostrophe": "'",
    "quote": "'",
}

# Scrape converts only these to Markdown; any other text is returned as fetched.
_HTML_MEDIA_TYPES = frozenset({"text/html", "application/xhtml+xml"})

# A NUL among this many leading characters marks a body as binary, as it does for Git.
_BINARY_CHECK_CHARS = 8000

# Capture can run on a different worker from a held gesture. get_state re-enters
# this guard through get_screenshot so its cursor sample belongs to the image.
_held_input_capture_lock = RLock()
_HELD_INPUT_WAIT_SECONDS = 1.0
_CAPTURE_WAIT_SECONDS = 15.0  # Allow a normal drag of up to 10 seconds to finish.
_CAPTURE_LOCK_POLL_SECONDS = 0.05


@contextmanager
def _capture_input_guard(*, for_input: bool = False) -> Iterator[None]:
    owner = get_controller()
    request_closed = current_request_closed.get()
    deadline = monotonic() + (_HELD_INPUT_WAIT_SECONDS if for_input else _CAPTURE_WAIT_SECONDS)

    def preempted() -> ControlBlocked:
        return ControlBlocked(
            "CONTROL_PREEMPTED", {**owner.status(), "executed_steps": get_step_count()}
        )

    while True:
        remaining = deadline - monotonic()
        if remaining <= 0 or (request_closed is not None and request_closed.is_set()):
            raise preempted()
        if _held_input_capture_lock.acquire(timeout=min(remaining, _CAPTURE_LOCK_POLL_SECONDS)):
            break
        if for_input:
            owner.checkpoint_current()
    try:
        if request_closed is not None and request_closed.is_set():
            raise preempted()
        yield
    finally:
        _held_input_capture_lock.release()


def _is_binary(text: str) -> bool:
    """Return whether a fetched body, decoded to *text*, is a binary file.

    The body decides, not its Content-Type: text files are often served as
    application/octet-stream, those on GitHub release pages for example. Images,
    archives, Office files and programs have NUL bytes near the start. Text has none
    once it is decoded with the right charset, UTF-16 included, except that some text
    files, such as the RTF licenses in Windows, end with one. A PDF may have none, so its
    signature counts.
    """
    return text.startswith("%PDF-") or "\0" in text[:_BINARY_CHECK_CHARS].rstrip("\0")


# Modifier names accepted in shortcut() input, mapped to their left-hand VKs.
_MODIFIER_VKS = {
    "ctrl": uia.Keys.VK_CONTROL,
    "control": uia.Keys.VK_CONTROL,
    "shift": uia.Keys.VK_SHIFT,
    "alt": uia.Keys.VK_MENU,
    "win": uia.Keys.VK_LWIN,
    "windows": uia.Keys.VK_LWIN,
    "command": uia.Keys.VK_LWIN,
    "cmd": uia.Keys.VK_LWIN,
    "meta": uia.Keys.VK_LWIN,
    "super": uia.Keys.VK_LWIN,
}

# Keys that carry the extended-key flag: Cancel, the navigation block, Print
# Screen/Insert/Delete, the Win keys, Apps, Numpad /, Num Lock, and right
# Ctrl/right Alt. Sending them without the flag makes apps treat the event as
# the numeric-keypad twin (e.g. Delete as decimal point).
_EXTENDED_VKS = frozenset(
    (0x03,)
    + (0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28)
    + (0x2C, 0x2D, 0x2E)
    + (0x5B, 0x5C, 0x5D)
    + (0x6F, 0x90, 0xA3, 0xA5)
)


# The symbols that need Shift on a US keyboard, and the character on the same key without it.
_US_SHIFTED = dict(zip('~!@#$%^&*()_{}|:"<>?', "`1234567890-[]\\;',./"))


def _char_shortcut_vks(char: str) -> tuple[int, list[int]]:
    """Resolve a single character to its VK plus any modifiers it needs.

    CharacterCodes covers the unshifted US layout. Characters that need Shift
    (``(`` is Shift+9) go through VkKeyScanW, whose high byte reports the
    modifiers the layout requires. A layout without Latin letters (Thai, Russian,
    Greek) has these symbols on other keys or not at all, so the US key is used there.
    """
    vk = uia.CharacterCodes.get(char)
    if vk is not None:
        return vk, []
    key_scan = ctypes.windll.user32.VkKeyScanW
    if char in _US_SHIFTED and key_scan(ctypes.c_short(ord("a"))) == -1:
        return uia.CharacterCodes[_US_SHIFTED[char]], [uia.Keys.VK_SHIFT]
    res = key_scan(ctypes.c_short(ord(char)))
    if res == -1:
        raise ValueError(f"Character {char!r} cannot be typed as a shortcut key")
    modifiers = []
    state = (res >> 8) & 0x07
    if state & 0x01:
        modifiers.append(uia.Keys.VK_SHIFT)
    if state & 0x02:
        modifiers.append(uia.Keys.VK_CONTROL)
    if state & 0x04:
        modifiers.append(uia.Keys.VK_MENU)
    return res & 0xFF, modifiers


def _shortcut_to_vks(shortcut: str) -> list[int]:
    """Resolve "ctrl+shift+comma" style input to Win32 virtual-key codes.

    Modifiers come first, left to right, then the key; shortcut() presses in
    this order and releases in reverse. Raises ValueError before any input is
    sent for empty parts (e.g. "ctrl++"; use "plus") or unknown key names.
    """
    parts = [part.strip() for part in shortcut.split("+")]
    if not shortcut.strip() or any(not part for part in parts):
        raise ValueError(
            f"Invalid shortcut {shortcut!r}: empty key name. "
            'Use names such as "plus", "comma", "minus" for punctuation keys.'
        )
    vks: list[int] = []
    for part in parts:
        key = part.lower()
        if key in _MODIFIER_VKS:
            vks.append(_MODIFIER_VKS[key])
            continue
        name = _KEY_ALIASES.get(key, part)
        if len(name) == 1:
            vk, implicit = _char_shortcut_vks(name)
            for modifier in implicit:
                if modifier not in vks:
                    vks.append(modifier)
        else:
            vk = uia.SpecialKeyNames.get(name.upper())
        if vk is None:
            raise ValueError(f"Invalid shortcut {shortcut!r}: unknown key name {part!r}.")
        vks.append(vk)
    return vks


def _shortcut_event_flags(vk: int, down: bool) -> int:
    flags = uia.KeyboardEventFlag.KeyDown if down else uia.KeyboardEventFlag.KeyUp
    if vk in _EXTENDED_VKS:
        flags |= uia.KeyboardEventFlag.ExtendedKey
    return flags


def _send_shortcut_vk(vk: int, down: bool) -> None:
    """Inject one key event through SendInput, the path Type uses.

    WebView2/Chromium pages accept synthetic SendInput events but ignore the
    legacy keybd_event stream, so hotkeys must not go through uia.SendKeys.
    SendInput inserts nothing when another thread has blocked the input; raise
    instead of reporting a shortcut that never reached the target.
    """
    scan = ctypes.windll.user32.MapVirtualKeyW(vk, 0) & 0xFF
    inserted = uia.SendInput(uia.KeyboardInput(vk, scan, _shortcut_event_flags(vk, down)))
    if not inserted:
        raise RuntimeError(
            f"SendInput inserted no events for vk=0x{vk:02X} (down={down}); "
            "another thread blocked the input"
        )


def _snapshot_profile_enabled() -> bool:
    value = os.getenv("WINDOWS_MCP_PROFILE_SNAPSHOT", "")
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _escape_text_for_sendkeys(text: str) -> str:
    """Escape special characters so uia.SendKeys types them correctly."""
    result = []
    for ch in text:
        if ch == "{":
            result.append("{{}")
        elif ch == "}":
            result.append("{}}")
        elif ch == "\n":
            result.append("{Enter}")
        elif ch == "\t":
            result.append("{Tab}")
        elif ch == "\r":
            continue
        else:
            result.append(ch)
    return "".join(result)


# A data: URL. The part before the comma names the type, as in "data:image/png;base64".
_DATA_URL = re.compile(r"^\s*(data:[^,]{0,100}).*", re.IGNORECASE | re.DOTALL)

# A link's data can be a short text to read, as in "data:text/plain,Hello". Up to this
# many characters the URL is kept.
_MAX_DATA_LINK = 200


class _PageConverter(MarkdownConverter):
    """Converts a web page to Markdown without the data of embedded files.

    A page can hold an image, a video or a download as text, in a ``data:`` URL. The
    charts of one Jupyter notebook come to hundreds of thousands of characters, which
    no model can read.
    """

    def convert_soup(self, soup):
        for attribute in ("src", "poster", "href"):
            for element in soup.find_all(attrs={attribute: _DATA_URL}):
                url = element[attribute]
                if attribute != "href" or len(url) > _MAX_DATA_LINK:
                    element[attribute] = _DATA_URL.sub(r"\1,...", url)
        return super().convert_soup(soup)


def markdownify(html: str) -> str:
    """Convert a web page to Markdown, leaving out the data of embedded files."""
    return _PageConverter().convert(html)


def _shell_application():
    """Return the Shell.Application COM object.

    Not through win32com.client: importing that reads a cache in %TEMP%, and a damaged
    one stops the import or prints to stdout, which stdio clients read as JSON-RPC.
    """
    return comtypes.client.CreateObject("Shell.Application", dynamic=True)


@contextmanager
def _repaired_process_environment() -> Iterator[None]:
    """Let a program started by the shell inherit the environment a PowerShell command gets.

    ShellExecuteEx takes no environment, it passes on that of this process. So the
    process has the repaired one, without PYTHONHOME (#350), only while the call runs.
    os.environ keeps its values: the server's own settings and libraries must not
    suddenly see, for example, the proxy variables of the user.
    """
    repaired = _prepare_env()
    inherited = {name: os.environ.get(name) for name in {*os.environ, *repaired}}
    changed = [name for name, value in inherited.items() if repaired.get(name) != value]
    try:
        for name in changed:
            win32api.SetEnvironmentVariable(name, repaired.get(name))
        yield
    finally:
        for name in changed:
            win32api.SetEnvironmentVariable(name, inherited[name])


class Desktop:
    #: The applications that window captures and App may reach, or None for no restriction.
    application_scope: "ApplicationScope | None" = None

    def __init__(self):
        self.encoding = getpreferredencoding()
        self.tree = Tree(self)
        self.desktop_state = None

    def get_state(
        self,
        use_annotation: bool | str = True,
        use_vision: bool | str = False,
        use_dom: bool | str = False,
        use_ui_tree: bool | str = True,
        as_bytes: bool | str = False,
        scale: float = 1.0,
        grid_lines: tuple[int, int] | None = None,
        display_indices: list[int] | None = None,
        region: list[int] | tuple[int, ...] | None = None,
        max_image_size: Size | None = None,
        update_labels: bool = False,
        walk_tree: bool = True,  # False lists the windows without reading what is in them
        tree_deadline: float | None = None,  # a time.monotonic() value
        tree_window_name: str | None = None,
        max_tree_elements: int | None = None,
        window: int | str | None = None,
    ) -> DesktopState:
        use_annotation = use_annotation is True or (
            isinstance(use_annotation, str) and use_annotation.lower() == "true"
        )
        use_vision = use_vision is True or (
            isinstance(use_vision, str) and use_vision.lower() == "true"
        )
        use_dom = use_dom is True or (isinstance(use_dom, str) and use_dom.lower() == "true")
        use_ui_tree = use_ui_tree is True or (
            isinstance(use_ui_tree, str) and use_ui_tree.lower() == "true"
        )
        as_bytes = as_bytes is True or (isinstance(as_bytes, str) and as_bytes.lower() == "true")

        if use_dom and not use_ui_tree:
            raise ValueError("use_dom=True requires use_ui_tree=True")

        if window is not None and window != "":
            if display_indices or region:
                raise ValueError("window cannot be combined with display or region")
            return self._get_window_state(
                window,
                use_annotation=use_annotation,
                use_vision=use_vision,
                use_dom=use_dom,
                use_ui_tree=use_ui_tree,
                scale=scale,
                grid_lines=grid_lines,
                max_image_size=max_image_size,
                update_labels=update_labels,
                tree_deadline=tree_deadline,
                max_tree_elements=max_tree_elements,
            )
        if self.application_scope is not None:
            raise ValueError(
                "Access is limited to certain applications, so window is required: "
                "the desktop cannot be captured as a whole."
            )

        start_time = time()
        profile_enabled = _snapshot_profile_enabled()
        profile_started_at = perf_counter()
        stage_started_at = profile_started_at
        desktop_context_ms = 0.0
        tree_capture_ms = 0.0
        region_filter_ms = 0.0
        screenshot_capture_ms = 0.0
        screenshot_resize_ms = 0.0
        state_build_ms = 0.0
        displays = self.get_displays()
        available_displays = [self._display_to_view(display) for display in displays]
        region_rect = self.parse_region_selection(region)
        capture_rect = (
            region_rect
            if region_rect is not None
            else (
                self.get_display_union_rect(display_indices, displays) if display_indices else None
            )
        )
        screenshot_region = self._rect_to_bounding_box(capture_rect) if capture_rect else None

        # Fast path for Screenshot tool (use_ui_tree=False): list the windows with Win32.
        # UIAutomation calls (get_controls_handles / get_windows / get_active_window)
        # can hang when an app is launching and not responding to WM messages.
        window_list = None
        if use_ui_tree:
            controls_handles = self.get_controls_handles()  # Taskbar,Program Manager,Apps, Dialogs
            windows, windows_handles = self.get_windows(controls_handles=controls_handles)  # Apps
            slow_browsers = self._slow_browser_windows(controls_handles, windows_handles)
            if slow_browsers:
                windows = sorted([*windows, *slow_browsers], key=lambda window: window.depth)
                windows_handles = windows_handles | {window.handle for window in slow_browsers}
            active_window = self.get_active_window(windows=windows)  # Active Window
            active_window_handle = active_window.handle if active_window else None
            # Host windows are left out on purpose. Say so, or the lists read as if the
            # windows were not there: the one in front under the focused window, the
            # others with the window list.
            host_handles = [handle for handle in controls_handles if is_host_window(handle)]
            focused_host_handle = (
                self.get_foreground_host_window() if active_window is None else None
            )
        else:
            controls_handles = []
            windows = []
            windows_handles = set()
            active_window = None
            active_window_handle = None
            host_handles = []
            focused_host_handle = None
            try:
                window_list = win32_windows.list_windows()
                if screenshot_region:
                    window_list = win32_windows.windows_in_region(window_list, screenshot_region)
            except Exception:
                # The picture is what was asked for, so it is returned without the list.
                logger.warning("Could not list the windows", exc_info=True)

        try:
            active_desktop = get_current_desktop()
            all_desktops = get_all_desktops()
        except Exception:
            # The virtual desktop calls raise COMError, not RuntimeError, for example after
            # explorer.exe restarts. Report the default desktop instead of failing the capture.
            logger.warning("Could not read the virtual desktops", exc_info=True)
            active_desktop = {
                "id": "00000000-0000-0000-0000-000000000000",
                "name": "Default Desktop",
            }
            all_desktops = [active_desktop]

        if active_window is not None and active_window in windows:
            windows.remove(active_window)

        if profile_enabled:
            desktop_context_ms = (perf_counter() - stage_started_at) * 1000
            stage_started_at = perf_counter()

        logger.debug(f"Active window: {active_window or 'No Active Window Found'}")
        logger.debug(f"Windows: {windows}")

        if use_ui_tree and walk_tree:
            other_windows_handles = set(controls_handles) - windows_handles
            if active_window_handle is not None:
                other_windows_handles.discard(active_window_handle)
            tree_active_window_handle = active_window_handle
            covered_windows: dict[int, str] = {}
            background_browsers: dict[int, str] = {}
            if screenshot_region:
                active_window_in_region = (
                    self._filter_window_to_region(active_window, screenshot_region) is not None
                )
                tree_active_window_handle = (
                    active_window_handle if active_window_in_region else None
                )
                listed_windows = windows if active_window is None else [active_window, *windows]
                window_boxes = {window.handle: window.bounding_box for window in listed_windows}
                window_boxes.update(self._window_boxes(host_handles))
                for window in windows:
                    clipped_window = self._filter_window_to_region(window, screenshot_region)
                    if clipped_window is None:
                        continue
                    if self._is_window_covered(clipped_window, window_boxes):
                        covered_windows[window.handle] = window.name
                    elif window.is_browser and not use_dom:
                        background_browsers[window.handle] = window.name
                    else:
                        other_windows_handles.add(window.handle)
                # A focused window that isn't listed as an app, such as a dialog, is still read.
                if (
                    active_window_in_region
                    and active_window.is_browser
                    and active_window_handle in windows_handles
                    and not use_dom
                ):
                    background_browsers[active_window_handle] = active_window.name
                    tree_active_window_handle = None
                if background_browsers:
                    # Reading a browser keeps it slower until it is restarted (#660), so read
                    # only one that is in front in an area the call asks for.
                    app_windows = [w for w in listed_windows if w.handle in windows_handles]
                    for area in self._capture_areas(
                        capture_rect, None if region_rect else display_indices, displays
                    ):
                        front = self._front_window(app_windows, area, covered_windows)
                        if front is None or front.handle not in background_browsers:
                            continue
                        del background_browsers[front.handle]
                        if front.handle == active_window_handle:
                            tree_active_window_handle = front.handle
                        else:
                            other_windows_handles.add(front.handle)
            if tree_window_name is not None:
                # Walk the windows the caller asked about rather than the focused one.
                # WaitFor uses this so a condition can match a background window, which
                # the default walk (active window plus non-application handles) omits.
                # Every window whose title contains the name is walked, active first:
                # two windows with similar titles can both be candidates, and the same
                # substring rule WaitFor uses on a node's window_name applies here.
                needle = normalize_window_title(tree_window_name)
                matching_windows = []
                if active_window is not None and needle in normalize_window_title(
                    active_window.name
                ):
                    matching_windows.append(active_window)
                matching_windows.extend(
                    window for window in windows if needle in normalize_window_title(window.name)
                )
                for window in matching_windows:
                    covered_windows.pop(window.handle, None)
                    background_browsers.pop(window.handle, None)
                if matching_windows:
                    primary = matching_windows[0]
                    tree_active_window_handle = primary.handle
                    other_windows_handles.discard(primary.handle)
                    for window in matching_windows[1:]:
                        other_windows_handles.add(window.handle)
            # controls_handles is in z-order, front first. Keep that order: the tree walks the
            # windows in the order given and skips the rest once the element limit is reached.
            z_order = {handle: index for index, handle in enumerate(controls_handles)}
            tree_state = self.tree.get_state(
                tree_active_window_handle,
                sorted(other_windows_handles, key=lambda h: z_order.get(h, len(z_order))),
                deadline=tree_deadline,
                use_dom=use_dom,
                max_tree_elements=max_tree_elements,
            )
            tree_state.covered_windows = covered_windows
            tree_state.background_browsers = background_browsers
            if tree_state.failed_handles:
                known_windows = windows if active_window is None else [active_window, *windows]
                failed_set = set(tree_state.failed_handles)
                tree_state.failed_windows = {
                    window.handle: window.name
                    for window in known_windows
                    if window.handle in failed_set and window.name
                }
        else:
            root_box = screenshot_region or self.tree.screen_box
            tree_state = TreeState(
                status=True,
                root_node=TreeElementNode(
                    name="Desktop",
                    control_type="PaneControl",
                    bounding_box=root_box,
                    center=root_box.get_center(),
                    window_name="Desktop",
                    metadata={},
                ),
            )

        if profile_enabled:
            tree_capture_ms = (perf_counter() - stage_started_at) * 1000
            stage_started_at = perf_counter()

        if screenshot_region:
            active_window = self._filter_window_to_region(active_window, screenshot_region)
            windows = self._filter_windows_to_region(windows, screenshot_region)
            # Outside the region a host window would not be listed either way.
            host_handles = [
                handle
                for handle in host_handles
                if self._window_handle_in_region(handle, screenshot_region)
            ]
            if focused_host_handle is not None and not self._window_handle_in_region(
                focused_host_handle, screenshot_region
            ):
                focused_host_handle = None
            if use_ui_tree:
                tree_state = self._filter_tree_state_to_region(tree_state, screenshot_region)

        if profile_enabled:
            region_filter_ms = (perf_counter() - stage_started_at) * 1000
            stage_started_at = perf_counter()

        # Sample after tree collection and any capture wait. Keep the sample and
        # pixel read together so a held gesture cannot move the cursor in between.
        screenshot = None
        with _capture_input_guard() if use_vision else nullcontext():
            cursor_position = self.get_cursor_location()
            if screenshot_region and not self._point_in_region(cursor_position, screenshot_region):
                cursor_position = None
            if use_vision:
                if use_annotation:
                    screenshot = self.get_annotated_screenshot(
                        nodes=tree_state.interactive_nodes,
                        cursor_pos=cursor_position,
                        grid_lines=grid_lines,
                        capture_rect=capture_rect,
                    )
                else:
                    screenshot = self.get_screenshot(capture_rect=capture_rect)

        screenshot_original_size = None
        applied_scale = None
        if screenshot is not None:
            if grid_lines and not use_annotation:
                # use_annotation=False leaves out the element boxes, not a requested grid.
                screenshot = screenshot.copy()
                self._draw_grid_lines(screenshot, grid_lines)

            screenshot_original_size = Size(width=screenshot.width, height=screenshot.height)

            if profile_enabled:
                screenshot_capture_ms = (perf_counter() - stage_started_at) * 1000
                stage_started_at = perf_counter()

            screenshot, applied_scale = self._scale_screenshot(screenshot, scale, max_image_size)

            if profile_enabled:
                screenshot_resize_ms = (perf_counter() - stage_started_at) * 1000
                stage_started_at = perf_counter()

            if as_bytes:
                buffered = io.BytesIO()
                screenshot.save(buffered, format="PNG", optimize=True, compress_level=6)
                screenshot = buffered.getvalue()
                buffered.close()
        desktop_state = DesktopState(
            active_window=active_window,
            windows=windows,
            active_desktop=active_desktop,
            all_desktops=all_desktops,
            screenshot=screenshot,
            cursor_position=cursor_position,
            screenshot_original_size=screenshot_original_size,
            screenshot_scale=applied_scale,
            screenshot_region=screenshot_region,
            screenshot_displays=display_indices,
            available_displays=available_displays,
            tree_state=tree_state,
            screenshot_backend=getattr(self, "_last_screenshot_backend", None)
            if use_vision
            else None,
            capture_sec=time() - start_time,
            host_windows_not_listed=sum(
                1 for handle in host_handles if handle != focused_host_handle
            ),
            active_window_is_host=focused_host_handle is not None,
            window_list=window_list,
        )
        if update_labels:
            # Click, Type, Scroll, Move and the Multi tools resolve label=<id> against the
            # elements of this state, so only a Snapshot that lists them replaces it. A
            # Screenshot, WaitFor or Scrape capture must not renumber what the caller saw.
            self.desktop_state = desktop_state
        if profile_enabled:
            state_build_ms = (perf_counter() - stage_started_at) * 1000
            total_profile_ms = (perf_counter() - profile_started_at) * 1000
            logger.info(
                "Snapshot profile: desktop_context_ms=%.1f tree_capture_ms=%.1f region_filter_ms=%.1f screenshot_capture_ms=%.1f screenshot_resize_ms=%.1f state_build_ms=%.1f total_ms=%.1f use_vision=%s use_dom=%s use_ui_tree=%s use_annotation=%s displays=%s",
                desktop_context_ms,
                tree_capture_ms,
                region_filter_ms,
                screenshot_capture_ms,
                screenshot_resize_ms,
                state_build_ms,
                total_profile_ms,
                use_vision,
                use_dom,
                use_ui_tree,
                use_annotation,
                display_indices,
            )
        # Log the time taken to capture the state
        end_time = time()
        logger.info(f"Desktop State capture took {end_time - start_time:.2f} seconds")
        return desktop_state

    @staticmethod
    def _scale_screenshot(
        screenshot: Image.Image, scale: float, max_image_size: Size | None
    ) -> tuple[Image.Image, float]:
        """Scale a screenshot down by *scale*, or further if it is still above the cap.

        Returns:
            The screenshot and the scale that was applied.
        """
        if max_image_size:
            scale = min(
                scale,
                max_image_size.width / screenshot.width,
                max_image_size.height / screenshot.height,
            )
        if scale != 1.0:
            screenshot = screenshot.resize(
                (max(1, int(screenshot.width * scale)), max(1, int(screenshot.height * scale))),
                Image.LANCZOS,
            )
        return screenshot, scale

    def _list_windows(self) -> list[win32_windows.WindowInfo]:
        """List the windows with Win32, only those of permitted programs if a scope is set."""
        windows = win32_windows.list_windows()
        scope = self.application_scope
        if scope is None:
            return windows
        # The process name is empty if it could not be read. Such a window is not permitted.
        return [w for w in windows if w.process_name and scope.permits(w.process_name)]

    def _has_same_process(self, handle: int, process_id: int) -> bool:
        """Tell whether a listed window still belongs to the process it was listed with.

        Windows can give the handle of a closed window to another program. Always True without a
        scope.
        """
        if self.application_scope is None:
            return True
        try:
            if win32gui.GetClassName(handle) == win32_windows._STORE_FRAME_CLASS:
                # list_windows() reports the Store app, not the process that owns its frame.
                handle = win32_windows._store_app_window(
                    handle, win32gui.GetWindowText(handle), win32_windows._enumerate_handles()
                )
        except win32gui.error:
            return False  # Closed meanwhile.
        return process_id != 0 and self._window_pid(handle) == process_id

    def _require_same_process(self, handle: int, process_id: int) -> None:
        """Raise ValueError if _has_same_process() is False."""
        if not self._has_same_process(handle, process_id):
            raise ValueError("The window has closed or changed its process. Try again.")

    @staticmethod
    def _refuse_screen_copy(_: BoundingBox) -> Image.Image:
        """Stand in for the screen copy of a window capture while a scope is set."""
        raise ValueError(
            "The window did not draw itself, and copying it from the screen is not allowed "
            "while access is limited to certain applications."
        )

    def _get_window_state(
        self,
        target: int | str,
        *,
        use_annotation: bool,
        use_vision: bool,
        use_dom: bool,
        use_ui_tree: bool,
        scale: float,
        grid_lines: tuple[int, int] | None,
        max_image_size: Size | None,
        update_labels: bool,
        tree_deadline: float | None = None,
        max_tree_elements: int | None = None,
    ) -> DesktopState:
        """Capture one window with its open menus instead of the desktop.

        The window may be covered or minimized, and it stays that way. The UI tree holds only
        elements that a click reaches: those of other windows, and those that another window
        covers, are left out.

        Args:
            target: Handle, process ID, process name or title, see find_windows().

        Returns:
            The state of that window. Its position is the screenshot_region, which is None for a
            minimized window.

        Raises:
            ValueError: If there is no such window or no picture of it can be taken.
        """
        start_time = time()
        windows = self._list_windows()
        matches = win32_windows.find_windows(target, windows)
        if not matches:
            names = ", ".join(f"{w.title} ({w.process_name})" for w in windows if w.title)
            raise ValueError(f"No window found for {target!r}. Open windows: {names or 'none'}")
        window = matches[0]

        capture = None
        menus = window_capture.open_menus_of(window, windows)
        box = window_capture.union_box([window.bounding_box, *(m.bounding_box for m in menus)])
        notes = []
        for part in (window, *menus):
            self._require_same_process(part.handle, part.process_id)
        if use_vision:
            capture = window_capture.capture_window(
                window,
                windows,
                self._refuse_screen_copy
                if self.application_scope is not None
                else lambda part: self.get_screenshot(
                    uia.Rect(part.left, part.top, part.right, part.bottom)
                ),
            )
            menus, box, notes = capture.menus, capture.bounding_box, capture.notes
            # A menu's pixels are already part of the image. Discard the whole
            # capture if any of its handles changed hands while it was drawing.
            for part in (window, *menus):
                self._require_same_process(part.handle, part.process_id)
        minimized = window.status == Status.MINIMIZED
        if capture is not None and not capture.from_screen and not minimized:
            # get_screenshot() shows the flash for a picture that was copied from the screen.
            flash_overlay.show_capture_flash(uia.Rect(box.left, box.top, box.right, box.bottom))

        tree_state = TreeState(
            status=True,
            root_node=TreeElementNode(
                name="Desktop",
                control_type="PaneControl",
                bounding_box=box,
                center=box.get_center(),
                window_name="Desktop",
                metadata={},
            ),
        )
        if use_ui_tree and minimized:
            notes.append("UI elements are not available while the window is minimized.")
        elif use_ui_tree:
            own_handles = {window.handle, *(menu.handle for menu in menus)}
            tree_state = self.tree.get_state(
                window.handle,
                [menu.handle for menu in menus],
                use_dom=use_dom,
                deadline=tree_deadline,
                max_tree_elements=max_tree_elements,
            )
            inside = self._filter_tree_state_to_region(tree_state, box)
            tree_state = self._filter_tree_state_to_region(
                tree_state, box, lambda x, y: win32_windows.window_at(x, y) in own_handles
            )
            covered = (len(inside.interactive_nodes) + len(inside.scrollable_nodes)) - (
                len(tree_state.interactive_nodes) + len(tree_state.scrollable_nodes)
            )
            if covered:
                notes.append(
                    f"{covered} UI elements are left out because other windows cover them. "
                    'App mode="switch" brings the window to the front.'
                )
        if not minimized and window.visible_percent < 100:
            notes.append(
                f"Only {window.visible_percent}% of the window is visible on the screen. "
                "A click reaches only the visible part."
            )
            if capture is not None and window.visible_percent == 0:
                notes.append(
                    "The window is completely covered. Programs such as browsers may stop drawing "
                    "then, so the picture can be out of date."
                )

        cursor_position = self.get_cursor_location()
        if minimized or not self._point_in_region(cursor_position, box):
            cursor_position = None

        screenshot = original_size = applied_scale = None
        if capture is not None:
            screenshot = capture.image
            if use_annotation and not minimized:
                screenshot = self.get_annotated_screenshot(
                    nodes=tree_state.interactive_nodes,
                    cursor_pos=cursor_position,
                    grid_lines=grid_lines,
                    capture_rect=uia.Rect(box.left, box.top, box.right, box.bottom),
                    screenshot=screenshot,
                )
            elif grid_lines:
                self._draw_grid_lines(screenshot, grid_lines)
            original_size = Size(width=screenshot.width, height=screenshot.height)
            screenshot, applied_scale = self._scale_screenshot(screenshot, scale, max_image_size)

        desktop_state = DesktopState(
            active_desktop={},
            all_desktops=[],
            active_window=None,
            windows=[],
            screenshot=screenshot,
            cursor_position=cursor_position,
            screenshot_original_size=original_size,
            screenshot_scale=applied_scale,
            screenshot_region=None if minimized else box,
            screenshot_backend=self._window_backend(capture),
            tree_state=tree_state,
            capture_sec=time() - start_time,
            window_list=matches,
            captured_window=window,
            capture_notes=notes,
        )
        if update_labels:
            self.desktop_state = desktop_state
        logger.info(f"Window capture took {desktop_state.capture_sec:.2f} seconds")
        return desktop_state

    def _window_backend(self, capture: "window_capture.WindowCapture | None") -> str | None:
        if capture is None:
            return None
        if capture.from_screen:
            return getattr(self, "_last_screenshot_backend", None)
        return "printwindow"

    def get_window_status(self, control: uia.Control) -> Status:
        if uia.IsIconic(control.NativeWindowHandle):
            return Status.MINIMIZED
        elif uia.IsZoomed(control.NativeWindowHandle):
            return Status.MAXIMIZED
        elif uia.IsWindowVisible(control.NativeWindowHandle):
            return Status.NORMAL
        else:
            return Status.HIDDEN

    def get_cursor_location(self) -> tuple[int, int]:
        return uia.GetCursorPos()

    def get_apps_from_start_menu(self) -> dict[str, str]:
        """Get installed apps from the AppsFolder, falling back to shortcut scanning."""
        apps = self._get_apps_folder_display_names()
        if not apps:
            # Fallback: scan Start Menu shortcut folders (works on all Windows versions)
            logger.info("AppsFolder unavailable, falling back to Start Menu folder scan")
            apps = self._get_apps_from_shortcuts()
        return apps

    def _get_apps_folder_display_names(self) -> dict[str, str]:
        """Return localized Start Menu display names mapped to AppUserModelIDs."""
        try:
            folder = _shell_application().NameSpace(
                "shell:::{4234d49b-0245-4df3-b780-3893943456e1}"
            )
            return {
                item.Name.lower(): item.Path for item in folder.Items() if item.Name and item.Path
            }
        except Exception as e:
            logger.warning(f"Error reading AppsFolder display names: {e}")
        return {}

    def _get_apps_from_shortcuts(self) -> dict[str, str]:
        """Scan Start Menu folders for .lnk shortcuts as a fallback for the AppsFolder."""
        import glob

        apps = {}
        start_menu_paths = [
            os.path.join(
                os.environ.get("PROGRAMDATA", r"C:\ProgramData"),
                r"Microsoft\Windows\Start Menu\Programs",
            ),
            os.path.join(
                os.environ.get("APPDATA", ""),
                r"Microsoft\Windows\Start Menu\Programs",
            ),
        ]
        for base_path in start_menu_paths:
            if not os.path.isdir(base_path):
                continue
            for lnk_path in glob.glob(os.path.join(base_path, "**", "*.lnk"), recursive=True):
                name = os.path.splitext(os.path.basename(lnk_path))[0].lower()
                if name and name not in apps:
                    apps[name] = lnk_path
        return apps

    def execute_command(
        self, command: str, timeout: int = 10, shell: str | None = None
    ) -> tuple[str, int]:
        return PowerShellExecutor.execute_command(command, timeout, shell)

    def is_window_browser(self, node: uia.Control):
        """Give any node of the app and it will return True if the app is a browser, False otherwise."""
        try:
            process = Process(node.ProcessId)
            return Browser.has_process(process.name())
        except Exception:
            return False

    def _find_window_by_name(
        self, name: str, refresh_state: bool = False
    ) -> tuple["Window | None", str]:
        """Find a window by program, title, handle or process ID. Returns (window, error_msg).
        If the returned window is None, error_msg describes the failure reason.

        If refresh_state is True, always list the windows again before searching;
        otherwise do so only when desktop_state is absent or empty.
        """
        if self.application_scope is not None:
            # The UI Automation list and the last capture are not limited to the scope.
            if window := self._find_unlisted_window(name):
                return window, ""
            return None, f"No window of a permitted application found for {name!r}."
        if win32_windows.is_window_id(name) and (window := self._find_unlisted_window(name)):
            return window, ""
        if refresh_state or self.desktop_state is None or not self.desktop_state.windows:
            # Matching a title needs only the top-level windows. get_state() would also walk
            # the UI tree of every window, and one app that does not answer a UIA request
            # can hold that walk for minutes (#577).
            window_list, _ = self.get_windows()
        else:
            window_list = [
                w
                for w in [self.desktop_state.active_window] + (self.desktop_state.windows or [])
                if w is not None
            ]
        if not window_list:
            if window := self._find_unlisted_window(name):
                return window, ""
            return None, f"No windows found on the desktop.{self._host_windows_suffix()}"

        window = self._match_window(name, window_list)
        if window is None:
            if window := self._find_unlisted_window(name):
                return window, ""
            titles = [window.name for window in window_list]
            message = f"Application {name.title()} not found."
            similar = _similar_names(name, list(dict.fromkeys(titles)))
            if similar:
                listed = ", ".join(f"'{window_title}'" for window_title in similar)
                message += f" Similar windows: {repair_surrogates(listed)}."
            return None, message + self._host_windows_suffix()
        return window, ""

    @staticmethod
    def _match_window(
        name: str, windows: list[Window], program_only: bool = False
    ) -> Window | None:
        """Return the window that *name* means, as find_window_title decides, or None."""
        titles = [window.name for window in windows]
        browser_titles = {window.name for window in windows if window.is_browser}
        title = find_window_title(name, titles, browser_titles, program_only)
        # Windows can have the same title. The list is in z-order, so this is the front one.
        return None if title is None else windows[titles.index(title)]

    @staticmethod
    def _is_window_of(window: Window, name: str) -> bool:
        """Tell by its process whether *window* is a main window of the program *name*.

        A loading screen is not: it usually has neither a title bar nor a border to resize it.
        """
        file_name = _window_process_name(window.handle) or ""
        if not window.name or not is_program_file(file_name, name) or is_shared_file(file_name):
            return False
        style = uia.GetWindowLong(window.handle, win32con.GWL_STYLE)
        has_title_bar = style & win32con.WS_CAPTION == win32con.WS_CAPTION
        return bool(has_title_bar or style & win32con.WS_THICKFRAME)

    def _wait_for_launched_window(
        self,
        name: str,
        pid: int,
        open_before: set[int],
        front_before: int,
        new_window_time: float = 3.0,
        timeout: float = 10.0,
    ) -> int | None:
        """Return the handle of the window that launching *name* opened or brought back.

        Args:
            name: The program that was launched.
            pid: The process that the launch started, or 0 if it is not known.
            open_before: The handles of the windows open before the launch.
            front_before: The handle of the window in front before the launch, or 0.
            new_window_time: Seconds to wait for a new window before one that the program
                had open already counts.
            timeout: Seconds to wait for any window.
        """
        start = perf_counter()
        while True:
            waited = perf_counter() - start
            windows, _ = self.get_windows()
            for window in windows:
                if pid and window.process_id == pid:
                    return window.handle

            # Store apps have no process ID here, and some programs hand over to another
            # process: look for the window by its title.
            front = win32gui.GetForegroundWindow()
            changed = [
                window
                for window in windows
                if window.handle not in open_before
                or (window.handle == front and front_before and front != front_before)
            ]
            window = self._match_window(name, changed)
            # A program that is open already can still open a second window, and one whose
            # process is running has yet to open its own.
            if window is None and (
                waited >= timeout or (waited >= new_window_time and not (pid and pid_exists(pid)))
            ):
                # A window that was there already only counts if it is one of the program: a
                # page or a file with the name in its title says nothing about the launch. The
                # process tells for titles that go on after the name, such as "Adobe Photoshop
                # 2026".
                window = self._match_window(name, windows, program_only=True) or self._match_window(
                    name,
                    [
                        w
                        for w in windows
                        if is_program_file(_window_process_name(w.handle) or "", name)
                    ],
                )
                if window is None:
                    # Some titles never have the name, such as "Band - Song" of Spotify. Then the
                    # process is enough for a window that this launch opened or brought back.
                    window = next((w for w in changed if self._is_window_of(w, name)), None)
            if window is not None:
                return window.handle
            if waited >= timeout:
                return None
            sleep(0.25)

    def _host_windows_suffix(self) -> str:
        """Return the "Not listed" note to add when a window could not be found by name.

        The name may be the launching program's own window, which is in no window list.
        Empty when no such window is open.
        """
        if not host_exclusion_enabled():
            return ""
        note = host_windows_note(count_host_windows(self.get_controls_handles()))
        return f" {note}" if note else ""

    @staticmethod
    def _find_win32_window(
        name: str, windows: list[win32_windows.WindowInfo]
    ) -> win32_windows.WindowInfo | None:
        """Find a window by handle, process ID, process name or title in the Win32 list.

        Titles follow the same rules as in _find_window_by_name(): a similar name is not enough,
        since the caller wants to change the window. A number is never a part of a title: the
        handle of a closed window must not hit "Report 200".
        """
        if win32_windows.is_window_id(name):
            return next(iter(win32_windows.find_windows(name, windows)), None)
        if found := win32_windows.windows_of_process(name, windows):
            return found[0]
        browsers = {w.title for w in windows if Browser.has_process(w.process_name)}
        title = find_window_title(name, [w.title for w in windows if w.title], browsers)
        return next((w for w in windows if title and w.title == title), None)

    def _find_unlisted_window(self, name: str) -> "Window | None":
        """Find a window that UI Automation does not list, such as a minimized Qt program.

        The windows of the program that launched the server stay out, see is_host_window().
        """
        windows = [w for w in self._list_windows() if not is_host_window(w.handle)]
        window = self._find_win32_window(name, windows)
        if window is None:
            return None
        return Window(
            name=window.title or window.process_name,
            is_browser=Browser.has_process(window.process_name),
            depth=window.z_order,
            status=window.status,
            bounding_box=window.bounding_box,
            handle=window.handle,
            process_id=window.process_id,
        )

    def resize_app(
        self, name: str | None = None, size: tuple[int, int] = None, loc: tuple[int, int] = None
    ) -> tuple[str, int]:
        if name is not None:
            target_window, error = self._find_window_by_name(name, refresh_state=True)
            if target_window is None:
                return error, 1
        else:
            # No name: resize the window in front now. The last capture's active window
            # is out of date after a switch or launch, and before any capture or after a
            # Screenshot (which lists windows with Win32 only) there is none.
            target_window = self.get_active_window()

            if target_window is None:
                if self.get_foreground_host_window() is not None:
                    return f"No active window found. {FOCUSED_HOST_WINDOW_NOTE}", 1
                return "No active window found", 1

        # target_window is guaranteed to be non-None here
        self._require_same_process(target_window.handle, target_window.process_id)
        if target_window.status == Status.MINIMIZED:
            return f"{target_window.name} is minimized", 1
        elif target_window.status == Status.MAXIMIZED:
            return f"{target_window.name} is maximized", 1
        else:
            window_control = uia.ControlFromHandle(target_window.handle)
            if loc is None:
                x = window_control.BoundingRectangle.left
                y = window_control.BoundingRectangle.top
                loc = (x, y)
            if size is None:
                width = window_control.BoundingRectangle.width()
                height = window_control.BoundingRectangle.height()
                size = (width, height)
            x, y = loc
            width, height = size
            # Reading the position waits for the program, so check again.
            self._require_same_process(target_window.handle, target_window.process_id)
            if not window_control.MoveWindow(x, y, width, height):
                return (
                    f"Windows did not let {target_window.name} be moved or resized. "
                    "It may have closed, or it runs as administrator and this server does not.",
                    1,
                )
            # A window can keep to a smallest, largest or fixed size of its own.
            left, top, right, bottom = win32gui.GetWindowRect(target_window.handle)
            if (left, top, right - left, bottom - top) != (x, y, width, height):
                return (
                    f"{target_window.name} is now {right - left}x{bottom - top} at {left},{top}. "
                    f"It did not take {width}x{height} at {x},{y}.",
                    0,
                )
            return (f"{target_window.name} resized to {width}x{height} at {x},{y}.", 0)

    def change_window_state(
        self, mode: Literal["minimize", "maximize", "restore"], name: str | None = None
    ) -> str:
        """Minimize, maximize or restore a window.

        Restore works like the button in the title bar: a minimized window comes back as it was
        before, which may be maximized, and a maximized one becomes a normal window.

        Args:
            mode: What to do.
            name: Title, process name, handle or process ID. None means the window in front.

        Returns:
            What the window is now.

        Raises:
            ValueError: If there is no such window, it is a dialog without that button, it did not
                change within a second, or it is the window of the program that launched the
                server and was not named.
        """
        windows = self._list_windows()
        if name is not None:
            window = self._find_win32_window(name, windows)
            if window is None:
                raise ValueError(f"No window found for {name!r}.")
        else:
            window = next((window for window in windows if window.is_foreground), None)
            if window is None:
                raise ValueError("No active window found")
            if is_host_window(window.handle):
                raise ValueError(f"No active window found. {FOCUSED_HOST_WINDOW_NOTE}")
        handle, title = window.handle, window.title or window.process_name
        self._require_same_process(handle, window.process_id)
        # Without the button, a dialog shrinks to a stub that has no taskbar button, and the program
        # behind a modal one then looks frozen.
        button = {"minimize": win32con.WS_MINIMIZEBOX, "maximize": win32con.WS_MAXIMIZEBOX}.get(mode)
        if window.owner and button and not win32gui.GetWindowLong(handle, win32con.GWL_STYLE) & button:
            raise ValueError(f"{title} is a dialog without a {mode} button.")

        def current() -> Status:
            if not win32gui.IsWindow(handle):
                raise ValueError(f"The window {title} has closed.")
            if uia.IsIconic(handle):
                return Status.MINIMIZED
            return Status.MAXIMIZED if uia.IsZoomed(handle) else Status.NORMAL

        before = current()
        reached = {
            "minimize": {Status.MINIMIZED},
            "maximize": {Status.MAXIMIZED},
            "restore": {Status.NORMAL, Status.MAXIMIZED} - {before},
        }[mode]
        if before in reached or (mode == "restore" and before == Status.NORMAL):
            return f"{title} is already {before.value.lower()}."

        command = {
            "minimize": win32con.SW_MINIMIZE,
            "maximize": win32con.SW_MAXIMIZE,
            "restore": win32con.SW_RESTORE,
        }[mode]
        # ShowWindow waits for the program. The Async version only asks it, so a hung program
        # cannot hold the call, and the state is read back instead.
        if not ctypes.windll.user32.ShowWindowAsync(handle, command):
            raise ValueError(f"Windows could not change the state of {title}.")
        deadline = perf_counter() + 1.0
        while (status := current()) not in reached:
            if perf_counter() >= deadline:
                raise ValueError(
                    f"{title} is still {status.value.lower()} after 1 second. "
                    "The program may be busy or not support this."
                )
            sleep(0.05)
        return f"{title} is now {status.value.lower()}."

    def app(
        self,
        mode: Literal["launch", "switch", "resize", "minimize", "maximize", "restore"],
        name: str | None = None,
        loc: tuple[int, int] | None = None,
        size: tuple[int, int] | None = None,
    ):
        if self.application_scope is not None:
            if mode == "launch":
                raise ValueError(
                    "Launching is not available while access is limited to certain applications."
                )
            if not name or not name.strip():
                raise ValueError(
                    f'mode="{mode}" requires name while access is limited to certain applications.'
                )
        match mode:
            case "launch":
                open_before = set(self.get_controls_handles())
                front_before = win32gui.GetForegroundWindow()
                response, status, pid = self.launch_app(name)
                if status != 0:
                    return response

                handle = self._wait_for_launched_window(name, pid, open_before, front_before)
                if handle is None:
                    return (
                        f"Launching {name.title()} sent, but window not detected yet."
                        f"{self._host_windows_suffix()}"
                    )
                # Windows may open the new window behind the current foreground window. Say so:
                # the next Click or Type would otherwise reach whatever is in front of it.
                if not self._wait_until_foreground(handle):
                    return (
                        f"{name.title()} launched, but its window is not in the foreground. "
                        f'Use App(mode="switch", name="{name}") before typing or clicking.'
                    )
                return f"{name.title()} launched."
            case "resize":
                response, status = self.resize_app(name=name, size=size, loc=loc)
                if status != 0:
                    return response
                else:
                    return response
            case "switch":
                response, status = self.switch_app(name)
                if status != 0:
                    raise ValueError(response)
                else:
                    return response
            case "minimize" | "maximize" | "restore":
                return self.change_window_state(mode, name)

    def _check_app_exists(self, app_id: str) -> bool:
        """Check if an app with the given AppID exists in shell:AppsFolder."""
        try:
            folder = _shell_application().NameSpace("shell:AppsFolder")
            return folder is not None and folder.ParseName(app_id) is not None
        except Exception:
            return False

    def launch_app(self, name: str) -> tuple[str, int, int]:
        apps_map = self.get_apps_from_start_menu()
        app_name = find_app_name(name, apps_map)
        if app_name is None:
            message = f"{name.title()} not found in start menu."
            similar = _similar_names(name, list(apps_map))
            if similar:
                message += f" Similar names: {', '.join(similar)}."
            return (message, 1, 0)
        appid = apps_map.get(app_name)
        if appid is None:
            return (f"{name.title()} not found in start menu.", 1, 0)

        if os.path.exists(appid) or "\\" in appid:
            target = resolve_known_folder_guid_path(appid)
        elif self._check_app_exists(appid):
            target = f"shell:AppsFolder\\{appid}"
        else:
            return (f"Invalid app identifier: {appid}", 1, 0)

        try:
            with _repaired_process_environment():
                info = shell.ShellExecuteEx(
                    # The UIA worker has no message loop, so the launch must finish
                    # before the call returns (SEE_MASK_NOASYNC, alias FLAG_DDEWAIT).
                    fMask=shellcon.SEE_MASK_NOCLOSEPROCESS
                    | shellcon.SEE_MASK_FLAG_NO_UI
                    | shellcon.SEE_MASK_FLAG_DDEWAIT,
                    lpFile=target,
                    lpDirectory=os.path.expanduser("~"),
                    nShow=win32con.SW_SHOWNORMAL,
                )
        except pywintypes.error as e:
            return (f"Failed to launch {name.title()}: {e.strerror}", 1, 0)

        pid = 0
        if info["hProcess"]:
            pid = win32process.GetProcessId(info["hProcess"])
            info["hProcess"].Close()
        return ("", 0, pid)

    @staticmethod
    def _window_pid(handle: int) -> int:
        """Return the process id that owns *handle*, or 0 if the window is already gone."""
        try:
            return win32process.GetWindowThreadProcessId(handle)[1]
        except win32gui.error:
            # The window closed between the lookup and this call: it has no owner to match.
            return 0

    def _wait_until_foreground(self, handle: int, timeout: float = 1.0) -> bool:
        """Return True once *handle*, or a window of its process, is the foreground window.

        Windows can open a launched app behind the current foreground window, so a
        window that exists is not yet one that receives the next click or keystroke.
        Another window of the same process counts, e.g. a splash screen or a dialog
        the app opened first.
        """
        target_pid = self._window_pid(handle)
        deadline = perf_counter() + timeout
        while True:
            foreground = win32gui.GetForegroundWindow()
            if foreground == handle:
                return True
            if foreground and target_pid and self._window_pid(foreground) == target_pid:
                return True
            if perf_counter() >= deadline:
                return False
            sleep(0.05)

    def switch_app(self, name: str):
        try:
            # Match against the windows open now, as resize does. The last capture's list misses
            # windows opened or reopened since, and everything outside a display/region capture.
            window, error = self._find_window_by_name(name, refresh_state=True)
            if window is None:
                return error, 1

            target_handle = window.handle
            self._require_same_process(target_handle, window.process_id)

            was_minimized = uia.IsIconic(target_handle)
            self.bring_window_to_top(target_handle)
            # Windows can deny activation without raising; verify the foreground HWND.
            deadline = perf_counter() + 1.0
            while win32gui.GetForegroundWindow() != target_handle:
                if perf_counter() >= deadline:
                    return (
                        f"Failed to bring {window.name} to the foreground within 1 second.",
                        1,
                    )
                sleep(0.05)
            if was_minimized:
                content = f"Restored {window.name.title()} from minimized and switched to it."
            else:
                content = f"Switched to {window.name.title()} window."
            return content, 0
        except Exception as e:
            return (f"Error switching app: {str(e)}", 1)

    def bring_window_to_top(self, target_handle: int):
        if not win32gui.IsWindow(target_handle):
            raise ValueError("Invalid window handle")

        try:
            if win32gui.IsIconic(target_handle):
                win32gui.ShowWindow(target_handle, win32con.SW_RESTORE)

            foreground_handle = win32gui.GetForegroundWindow()

            # Validate both handles before proceeding
            if not win32gui.IsWindow(foreground_handle):
                # No valid foreground window, just try to set target as foreground
                win32gui.SetForegroundWindow(target_handle)
                win32gui.BringWindowToTop(target_handle)
                return

            # We attach our own thread (current_tid) to both the foreground and
            # target window threads to make focus change succeed.
            #
            # Simply attaching foreground_thread to target_thread is not sufficient:
            # SetForegroundWindow is called from our MCP thread, and Windows requires
            # the calling process to satisfy the "received the last input event"
            # criterion. Without attaching current_tid, the system may only bring the
            # target window to the front but refuse to transfer keyboard
            # focus, causing subsequent keyboard input to remain in the previous window.
            #
            # By attaching current_tid to both threads, our thread shares
            # their input state and inherits that eligibility, allowing the system to
            # grant the focus switch.
            foreground_thread, _ = win32process.GetWindowThreadProcessId(foreground_handle)
            target_thread, _ = win32process.GetWindowThreadProcessId(target_handle)
            current_tid = ctypes.windll.kernel32.GetCurrentThreadId()

            if not foreground_thread or not target_thread or foreground_thread == target_thread:
                win32gui.SetForegroundWindow(target_handle)
                win32gui.BringWindowToTop(target_handle)
                return

            ctypes.windll.user32.AllowSetForegroundWindow(-1)

            attached_threads = []
            try:
                for thread in (foreground_thread, target_thread):
                    if thread and thread != current_tid:
                        try:
                            win32process.AttachThreadInput(current_tid, thread, True)
                            attached_threads.append(thread)
                        except Exception as e:
                            # AttachThreadInput fails with Access Denied for elevated
                            # processes (e.g. Settings, Task Manager). Skip the attach
                            # and still attempt SetForegroundWindow below.
                            logger.debug(
                                f"AttachThreadInput failed for thread {thread} "
                                f"(likely elevated process), skipping: {e}"
                            )

                win32gui.SetForegroundWindow(target_handle)
                win32gui.BringWindowToTop(target_handle)

                win32gui.SetWindowPos(
                    target_handle,
                    win32con.HWND_TOP,
                    0,
                    0,
                    0,
                    0,
                    win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_SHOWWINDOW,
                )

            finally:
                for tid in reversed(attached_threads):
                    win32process.AttachThreadInput(current_tid, tid, False)

        except Exception as e:
            logger.exception(f"Failed to bring window to top: {e}")

    def get_coordinates_from_label(self, label: int) -> tuple[int, int]:
        tree_state = self.desktop_state.tree_state
        if label < 0:
            raise IndexError(f"Label {label} out of range")
        if label < len(tree_state.interactive_nodes):
            element_node = tree_state.interactive_nodes[label]
        else:
            scroll_idx = label - len(tree_state.interactive_nodes)
            if scroll_idx < len(tree_state.scrollable_nodes):
                element_node = tree_state.scrollable_nodes[scroll_idx]
            else:
                raise IndexError(f"Label {label} out of range")
        return element_node.center.x, element_node.center.y

    def get_coordinates_from_labels(self, labels: list[int]) -> list[tuple[int, int]]:
        """Resolve multiple UI element labels to screen coordinates in bulk."""
        tree_state = self.desktop_state.tree_state
        interactive_nodes = tree_state.interactive_nodes
        scrollable_nodes = tree_state.scrollable_nodes
        interactive_len = len(interactive_nodes)

        results = []
        for label in labels:
            if label < 0:
                raise IndexError(f"Label {label} out of range")
            if label < interactive_len:
                element_node = interactive_nodes[label]
            else:
                scroll_idx = label - interactive_len
                if scroll_idx < len(scrollable_nodes):
                    element_node = scrollable_nodes[scroll_idx]
                else:
                    raise IndexError(f"Label {label} out of range")
            results.append((element_node.center.x, element_node.center.y))
        return results

    @staticmethod
    def _validate_screen_point(x: int, y: int) -> None:
        """Reject a point no window can receive input at.

        SetCursorPos and absolute mouse events both clamp an out-of-range
        point to the nearest reachable pixel, so input aimed past the edge of
        the desktop lands somewhere else entirely while the tool still reports
        success. Bounds come from the virtual desktop rather than the primary
        monitor, so a secondary monitor left of or above the primary one keeps
        its legitimate negative coordinates.

        Raises:
            ValueError: If (x, y) is not on any monitor.
        """
        left, top, width, height = uia.GetVirtualScreenRect()
        right = left + width - 1
        bottom = top + height - 1
        if not (left <= x <= right and top <= y <= bottom):
            raise ValueError(
                f"Coordinates ({x},{y}) are outside the desktop bounds "
                f"x={left}..{right}, y={top}..{bottom}"
            )
        # The virtual screen is a bounding rectangle. Offset monitors leave gaps inside it.
        if win32api.MonitorFromPoint((x, y), win32con.MONITOR_DEFAULTTONULL) is None:
            raise ValueError(f"Coordinates ({x},{y}) are not on any monitor")

    @staticmethod
    def _modal_dialog_warning(x: int, y: int) -> str:
        """Name the modal dialog that would swallow a click at (x, y), if any (#557)."""
        try:
            root = win32gui.GetAncestor(win32gui.WindowFromPoint((x, y)), win32con.GA_ROOT)
            if not root or win32gui.IsWindowEnabled(root):
                return ""
            popup = win32gui.GetWindow(root, win32con.GW_ENABLEDPOPUP)
            title = win32gui.GetWindowText(popup) if popup != root else ""
            dialog = f"the modal dialog '{title}'" if title else "an open modal dialog"
            return f"Warning: the window there is disabled by {dialog}, so the click went nowhere."
        except Exception:
            return ""

    @staticmethod
    def _blocking_popup(x: int, y: int) -> str | None:
        """Describe the enabled popup that blocks the disabled window at (x, y), else None.

        None also covers a failed lookup and a disabled window with no distinct enabled
        popup, so only a confirmed block is reported (#700).
        """
        try:
            root = win32gui.GetAncestor(win32gui.WindowFromPoint((x, y)), win32con.GA_ROOT)
            if not root or win32gui.IsWindowEnabled(root):
                return None
            popup = win32gui.GetWindow(root, win32con.GW_ENABLEDPOPUP)
            if not popup or popup == root:
                return None
            title = win32gui.GetWindowText(popup)
            return f"the modal dialog '{title}'" if title else "an open modal dialog"
        except Exception:
            return None

    def _refuse_if_blocked(self, x: int, y: int, action: str = "typed") -> None:
        popup = self._blocking_popup(x, y)
        if popup:
            raise RuntimeError(
                f"The window at ({x},{y}) is disabled by {popup}. Nothing was {action}; "
                "target the dialog instead."
            )

    def click(self, loc: tuple[int, int] | list[int], button: str = "left", clicks: int = 1) -> str:
        owner = get_controller()
        owner.checkpoint_current()
        if isinstance(loc, list):
            x, y = loc[0], loc[1]
        else:
            x, y = loc
        self._validate_screen_point(x, y)
        if clicks == 0:
            owner.checkpoint_current()
            uia.SetCursorPos(x, y)
            return ""
        # A modal dialog has disabled the window, so Windows would drop the click (#690).
        self._refuse_if_blocked(x, y, action="clicked")
        # Ask before clicking: a click that opens its own dialog must not look blocked.
        blocked = self._modal_dialog_warning(x, y)
        control_overlay.ripple(x, y)
        match button:
            case "left":
                if clicks >= 2:
                    dbl_wait = uia.GetDoubleClickTime() / 2000.0
                    for i in range(clicks):
                        owner.checkpoint_current()
                        uia.Click(x, y, waitTime=dbl_wait if i < clicks - 1 else 0.5)
                        owner.record_step_current()
                else:
                    owner.checkpoint_current()
                    uia.Click(x, y)
                    owner.record_step_current()
            case "right":
                for _ in range(clicks):
                    owner.checkpoint_current()
                    uia.RightClick(x, y)
                    owner.record_step_current()
            case "middle":
                for _ in range(clicks):
                    owner.checkpoint_current()
                    uia.MiddleClick(x, y)
                    owner.record_step_current()
        return blocked

    # Strings longer than this typed via clipboard paste instead of
    # per-key SendKeys. SendKeys at high cadence loses keystrokes on
    # slower / loaded systems (Win11 VMs in particular) — observed
    # "hello from windows-mcp drive test" rendering as
    # "hello tttttttttttttttttttttttttt" on a 4-core Win11 VM. The
    # paste path is reliable because it bypasses the scan-code queue
    # entirely. Plain-text only; control chars route through SendKeys
    # so escape sequences ({Enter}, {Tab}, …) still work.
    _LONG_TEXT_PASTE_THRESHOLD = 20

    def type(
        self,
        loc: tuple[int, int],
        text: str,
        caret_position: Literal["start", "idle", "end"] = "idle",
        clear: bool | str = False,
        press_enter: bool | str = False,
    ) -> str:
        """Click a field, optionally empty it, type the text and report what landed.

        Returns a short note for the tool's answer: how the field was cleared and
        what it reads back, when the focused element exposes its text.

        Raises:
            RuntimeError: The field can be read and the typed text is not in it
                (wrong characters or nothing arrived). Enter is then not pressed, so a
                wrong value is never submitted.
            RuntimeError: The window at loc is disabled by an enabled popup. No input
                is sent.
        """
        clear = as_bool(clear, "clear")
        press_enter = as_bool(press_enter, "press_enter")
        owner = get_controller()
        owner.checkpoint_current()
        x, y = loc
        self._validate_screen_point(x, y)
        # The modal's focused field would take the keys, so refuse before any input.
        self._refuse_if_blocked(x, y)
        uia.Click(x, y)
        owner.record_step_current()
        if caret_position in ("start", "end"):
            key = "{Home}" if caret_position == "start" else "{End}"
            # In a multi-line field Home and End stop at the ends of the clicked
            # line; Ctrl+Home and Ctrl+End reach the start and end of the text.
            # Ctrl+End means something else in a grid or list, so only use it
            # once the focused element is the multi-line one that was clicked.
            field = self._focused_element_at(x, y)
            if field is not None and self._is_multiline(field):
                key = "{Ctrl}" + key
            owner.checkpoint_current()
            uia.SendKeys(key, waitTime=0.05)
            owner.record_step_current()
        notes: list[str] = []
        target = None
        if clear:
            sleep(0.5)
            target = self._focused_control()
            notes.append(self._clear_field(target))
        # Per-key SendKeys for short text (so escape sequences keep working);
        # clipboard paste for long text (so the scan-code queue can't race).
        has_control_chars = any(c in text for c in ("\n", "\t", "{", "}"))
        pasted = None
        if len(text) >= self._LONG_TEXT_PASTE_THRESHOLD and not has_control_chars:
            pasted = self._paste_text(text, target, clear)
        if pasted is None:
            # Bump interval from 0.02 → 0.04. Keeps short-text speed acceptable
            # while reducing key-loss; each character is a cancellation point.
            for ch in text:
                owner.checkpoint_current()
                uia.SendKeys(_escape_text_for_sendkeys(ch), interval=self._KEY_SECONDS, waitTime=0)
                owner.record_step_current()
            if text:
                sleep(0.05)
        if clear or text:
            note, landed = pasted or self._read_back(target, text, clear, has_control_chars)
            notes.append(note)
            if not landed:
                if press_enter:
                    notes.append("Enter was not pressed.")
                raise RuntimeError(" ".join(note for note in notes if note))
        if press_enter:
            owner.checkpoint_current()
            uia.SendKeys("{Enter}", waitTime=0.05)
            owner.record_step_current()
        return " ".join(note for note in notes if note)

    # Win32 Edit styles (WinUser.h) used to tell multi-line and password fields apart.
    _ES_MULTILINE = 0x0004
    _ES_PASSWORD = 0x0020
    _READ_BACK_LIMIT = 200
    # What an editor keeps in an empty field: line breaks and zero-width characters.
    _BLANK = "\r\n\u200b\ufeff"
    # A placeholder is a short hint, so longer text isn't checked for one.
    _PLACEHOLDER_LIMIT = 500
    # A slow app can still be working through the keys when the last one is sent.
    _LATE_TEXT_SECONDS = 1.0

    @staticmethod
    def _focused_control():
        """The element with keyboard focus, or None when UIA cannot say."""
        try:
            return uia.GetFocusedControl()
        except Exception:
            return None

    # How long a click may take to move keyboard focus before Type stops
    # waiting to learn which element it reached.
    _FOCUS_SETTLE_SECONDS = 0.5

    def _focused_element_at(self, x: int, y: int) -> "uia.Control | None":
        """The focused element once it is the element at (x, y), else None.

        UIA can still report the element focused before the click. That may be
        a document that contains the point (a whole web page) while the click
        went to a grid inside it.
        """
        try:
            clicked = uia.ControlFromPoint(x, y)
        except Exception:
            return None
        if clicked is None:
            return None
        deadline = perf_counter() + self._FOCUS_SETTLE_SECONDS
        while True:
            focused = self._focused_control()
            try:
                if focused is not None and uia.ControlsAreSame(focused, clicked):
                    return focused
            except Exception:
                return None
            if perf_counter() >= deadline:
                return None
            sleep(0.05)

    @staticmethod
    def _describe(control) -> str:
        try:
            kind = control.ControlTypeName
            name = control.Name
        except Exception:
            return "an unknown element"
        return f"{kind} '{name[:40]}'" if name else kind

    def _edit_style(self, control) -> int | None:
        """Window style of a native Win32 Edit (any class name containing 'Edit'), else None."""
        try:
            handle = control.NativeWindowHandle
            class_name = control.ClassName
        except Exception:
            return None
        if not handle or "edit" not in (class_name or "").lower():
            return None
        try:
            return uia.GetWindowLong(handle, win32con.GWL_STYLE)
        except Exception:
            return None

    def _is_password(self, control) -> bool:
        try:
            if control.IsPassword:
                return True
        except Exception:
            pass
        style = self._edit_style(control)
        return bool(style is not None and style & self._ES_PASSWORD)

    def _is_multiline(self, control) -> bool:
        try:
            if control.ControlType == uia.ControlType.DocumentControl:
                return True
        except Exception:
            pass
        style = self._edit_style(control)
        return bool(style is not None and style & self._ES_MULTILINE)

    def _is_text_field(self, control) -> bool:
        """Whether the element takes text: an edit, a document, or anything with a writable value."""
        try:
            if control.ControlType in (
                uia.ControlType.EditControl,
                uia.ControlType.DocumentControl,
            ):
                return True
        except Exception:
            pass
        if self._edit_style(control) is not None:
            return True
        try:
            pattern = control.GetPattern(uia.PatternId.ValuePattern)
            return pattern is not None and not pattern.IsReadOnly
        except Exception:
            return False

    def _read_value(self, control) -> str | None:
        """The field's text through UIA ValuePattern, else WM_GETTEXT for a native Edit."""
        if control is None or self._is_password(control):
            return None
        try:
            pattern = control.GetPattern(uia.PatternId.ValuePattern)
            if pattern is not None:
                return pattern.Value
        except Exception:
            pass
        if self._edit_style(control) is not None:
            try:
                return uia.GetEditText(control.NativeWindowHandle)
            except Exception:
                return None
        return None

    def _is_empty(self, control, value: str | None) -> bool:
        """Whether *value*, the text read from *control*, has nothing that was typed.

        Chat boxes made with editors like TipTap or Quill show a placeholder while they are
        empty, and Chromium reports it as the text of the field. There it is read-only, next
        to an empty piece of text for the caret that isn't. Without that piece, it can be a
        block that the page doesn't let the user edit.
        """
        if not value or not value.strip(self._BLANK):
            return True
        if len(value) > self._PLACEHOLDER_LIMIT:
            return False
        try:
            texts = control.FindAll(
                uia.TreeScope.TreeScope_Descendants,
                uia.CreatePropertyCondition(
                    uia.PropertyId.ControlTypeProperty, uia.ControlType.TextControl
                ),
            )
            editable = [
                text.Name or ""
                for text in texts
                if "readonly=true" not in (text.AriaProperties or "").split(";")
            ]
            return bool(editable) and not "".join(editable).strip(self._BLANK)
        except Exception:
            return False

    def _clear_field(self, control) -> str:
        """Empty the focused field without Ctrl+A.

        Ctrl+A is an application shortcut in many programs (in list views it often
        means "mark every record"), so it is never sent. The caret goes to the start,
        Shift+End (Ctrl+Shift+End for multi-line fields) selects to the end, and
        Backspace deletes the selection. If the field still holds text afterwards and
        exposes a writable UIA ValuePattern, the value is set to "" directly.
        """
        owner = get_controller()
        if control is not None and not self._is_text_field(control):
            # Home, Shift+End and Backspace would move or extend a selection in a grid
            # or list and might delete from whatever the app routes them to.
            return (
                f"Warning: did not clear: the focused element is {self._describe(control)},"
                " not a text field. The text was typed there; check where it landed."
            )
        if control is not None and self._is_multiline(control):
            keys = ("{Ctrl}{Home}", "{Ctrl}{Shift}{End}", "{Back}")
            how = "Ctrl+Home, Ctrl+Shift+End, Backspace"
        else:
            keys = ("{Home}", "{Shift}{End}", "{Back}")
            how = "Home, Shift+End, Backspace"
        before = self._read_value(control)
        for key in keys:
            owner.checkpoint_current()
            uia.SendKeys(key, waitTime=0.05)
            owner.record_step_current()
        if control is None:
            return f"Cleared with {how} (focused element unknown)."
        # A busy app gets to the keys later. Until then the field still holds its text, and
        # setting the value as well would delete what is typed next.
        remaining = self._wait_for_value(
            control,
            lambda value: value != before,
            0 if self._is_empty(control, before) else self._BUSY_SECONDS,
        )
        if not self._is_empty(control, remaining):
            try:
                pattern = control.GetPattern(uia.PatternId.ValuePattern)
                if pattern is not None and not pattern.IsReadOnly:
                    owner.checkpoint_current()
                    pattern.SetValue("", waitTime=0.05)
                    owner.record_step_current()
                    remaining = self._wait_for_value(
                        control, lambda value: self._is_empty(control, value), self._BUSY_SECONDS
                    )
                    how += ", then UIA ValuePattern"
            except Exception:
                pass
        if not self._is_empty(control, remaining):
            return f"Warning: {self._describe(control)} still held text after clearing ({how})."
        return f"Cleared {self._describe(control)} with {how}."

    def _ime_composition_pending(self, control) -> bool:
        """Whether an IME is still composing text into *control*.

        Under a Chinese IME the keystrokes can land in the IME's candidate window
        instead of the field (#655), so the field reads back empty although
        nothing was lost. Only TSF-based editors (Notepad, Word, WinUI text
        boxes) implement IUIAutomationTextEditPattern: Chromium and classic Edit
        controls answer False, and _read_back goes by the keyboard layout there.
        """
        if control is None:
            return False
        try:
            pattern = control.GetPattern(uia.PatternId.TextEditPattern)
            return pattern is not None and pattern.GetActiveComposition() is not None
        except Exception:
            return False

    #: Primary language IDs of Chinese, Japanese and Korean, whose layouts are IMEs.
    _IME_LANGUAGES = frozenset({0x04, 0x11, 0x12})

    def _ime_layout_active(self) -> bool:
        """Whether the foreground window types through a Chinese, Japanese or Korean layout."""
        try:
            thread = win32process.GetWindowThreadProcessId(win32gui.GetForegroundWindow())[0]
            # The low word of the layout handle is a language ID; its low 10 bits
            # are the primary language.
            return win32api.GetKeyboardLayout(thread) & 0x3FF in self._IME_LANGUAGES
        except Exception:
            return False
    def _read_back(
        self, control, text: str, clear: bool, has_control_chars: bool
    ) -> tuple[str, bool]:
        """Say what the field holds after typing, and whether focus moved away.

        control is the element focused before typing (known only after a clear, which
        waits for focus to settle); without it the element focused now is read.

        Returns the note and whether the text landed. It counts as not landed only when
        the field was read and the typed letters and digits are nowhere in it, ignoring
        case: fields that autocomplete, change case, keep text a clear could not remove,
        or format what is typed (a phone mask, thousands separators, a date picker's
        dashes) still hold the typed text, and those stay warnings.
        """
        now = self._focused_control()
        if control is None:
            control = now
            if control is None:
                return "", True
        elif now is not None:
            try:
                moved = not uia.ControlsAreSame(control, now)
            except Exception:
                moved = False
            if moved:
                return (
                    f"Warning: focus moved to {self._describe(now)} while typing;"
                    " some keystrokes may have gone there.",
                    True,
                )
        if self._is_password(control) or (not clear and self._is_multiline(control)):
            return "", True
        value = self._read_value(control)
        if value is None:
            if clear or self._is_text_field(control):
                return "", True
            return (
                f"Could not read the text back: the focused element is {self._describe(control)}.",
                True,
            )
        deadline = perf_counter() + self._LATE_TEXT_SECONDS
        while not has_control_chars:
            landed = self._holds(value, text)
            # In a cleared field, only the start of the text means the rest is on its way.
            partial = clear and value != text and text.startswith(value)
            if (landed and not partial) or perf_counter() >= deadline:
                break
            sleep(0.05)
            later = self._read_value(control)
            if later is None:
                break
            value = later
        limit = self._READ_BACK_LIMIT
        shown = value if len(value) <= limit else value[:limit] + "…"
        if has_control_chars:
            return f"Field reads back '{shown}'.", True
        if not landed:
            note = f"The typed text did not arrive: the field reads back '{shown}'."
            if self._ime_composition_pending(control):
                note += (
                    " An IME composition may be pending: the keys went to the IME's"
                    " candidate window, not the field. Switch the IME to English mode,"
                    " or type 20 or more characters, then try again."
                )
            elif self._ime_layout_active():
                # The Run dialog of #655 is a classic Edit control, which cannot say
                # whether a composition is pending, so go by the keyboard layout.
                note += (
                    " The keyboard layout is Chinese, Japanese or Korean: its input method"
                    " editor (IME) can hold the typed keys back. Switch it to English mode"
                    " and try again."
                )
            return note, False
        if clear and value != text:
            return f"Warning: the field reads back '{shown}', not the typed text.", True
        return f"Field reads back '{shown}'.", True

    @staticmethod
    def _letters_and_digits(text: str) -> str:
        """Lower-cased letters and digits of *text*, dropping spaces and punctuation."""
        return "".join(char for char in text.casefold() if char.isalnum())

    def _holds(self, value: str, text: str) -> bool:
        """Whether the typed text is in the value of a field."""
        if text in value:
            return True
        wanted = self._letters_and_digits(text)
        # Text with no letter or digit (only symbols) has nothing left to compare, so it is
        # compared as typed, ignoring case.
        return (
            wanted in self._letters_and_digits(value)
            if wanted
            else text.casefold() in value.casefold()
        )

    # How long the app gets to paste if its field doesn't show when that is done.
    _PASTE_SECONDS = 0.5
    # How long a busy app gets to show in its field that it got to the keys.
    _BUSY_SECONDS = 3.0
    # The pause after each character that is typed key by key.
    _KEY_SECONDS = 0.04
    # So many letters and digits from the start of a text show that it was pasted.
    _START_LENGTH = 5

    def _wait_for_value(
        self, control: "uia.Control | None", done: Callable[[str | None], bool], seconds: float
    ) -> str | None:
        """Read a field until done accepts its text, for at most seconds. Return the last text."""
        deadline = perf_counter() + seconds
        while True:
            # Checked before the read: most apps answer that only when they are free, and
            # they get to the keys before it.
            late = perf_counter() >= deadline
            value = self._read_value(control)
            if late or done(value):
                return value
            sleep(0.05)

    def _paste_text(
        self, text: str, control: "uia.Control | None" = None, clear: bool = False
    ) -> tuple[str, bool] | None:
        """Stash text on the clipboard, Ctrl+V, read the field back, restore prior clipboard.
        Plain-text only — control chars (newlines, tabs, braces) need to
        route through SendKeys instead so escape sequences are honored.

        The app reads the clipboard only when it gets to Ctrl+V. While it is busy, the
        text has to stay there: the app would paste the prior clipboard instead.

        The prior clipboard is restored in every format held in memory, not
        just as text: an image or files copied in Explorer read as "" through
        GetClipboardText, so the user's clipboard was left holding empty text.

        control and clear are for _read_back, and its answer is returned. None means
        that nothing was typed, because another program was using the clipboard.
        """
        owner = get_controller()
        field = self._focused_control() if control is None else control
        before = self._read_value(field)
        # Another program can use the clipboard for a moment. Typing a long text key by key
        # takes much longer than that.
        deadline = perf_counter() + min(self._KEY_SECONDS * len(text), self._BUSY_SECONDS)
        while True:
            owner.checkpoint_current()
            try:
                prior = uia.GetClipboardSnapshot()
            except Exception:
                prior = None
            if prior is not None and uia.SetClipboardText(text):
                break
            if perf_counter() >= deadline:
                return None
            sleep(0.05)
        # Tiny pause so the OS clipboard write settles before Ctrl+V reads.
        sleep(0.05)
        try:
            owner.checkpoint_current()
            uia.SendKeys("{Ctrl}v", waitTime=0.05)
            owner.record_step_current()
            self._wait_for_paste(field, before, text)
            return self._read_back(control, text, clear, has_control_chars=False)
        finally:
            # Do not overwrite a clipboard value changed by the user.
            try:
                if uia.GetClipboardText() == text:
                    uia.SetClipboardSnapshot(prior)
            except Exception:
                pass

    def _wait_for_paste(self, field: "uia.Control | None", before: str | None, text: str) -> None:
        """Wait until the field shows the pasted text, or for _PASTE_SECONDS if it can't be read.

        The text has to be in the field once more than before: the same text can have been there
        already, and a document can change by itself. A field can also shorten the text. If only
        its start is there, the app gets _PASTE_SECONDS for the rest.
        """
        if before is None:
            self._wait_for_value(field, lambda value: False, self._PASTE_SECONDS)
            return
        # Text with only symbols is compared as typed, ignoring case, as in _holds.
        plain = self._letters_and_digits if self._letters_and_digits(text) else str.casefold
        whole = plain(text)
        start = whole[: self._START_LENGTH]
        started_at = None

        def done(value: str | None) -> bool:
            nonlocal started_at
            if value in (None, before):
                return False
            # Mostly the text arrives as it is, and a long document is searched quickly.
            if value.count(text) > before.count(text):
                return True
            old, now = plain(before), plain(value)
            if now.count(whole) > old.count(whole):
                return True
            if now.count(start) <= old.count(start):
                return False
            if started_at is None:
                started_at = perf_counter()
            return perf_counter() >= started_at + self._PASTE_SECONDS

        self._wait_for_value(field, done, self._BUSY_SECONDS)

    def scroll(
        self,
        loc: tuple[int, int] = None,
        type: Literal["horizontal", "vertical"] = "vertical",
        direction: Literal["up", "down", "left", "right"] = "down",
        wheel_times: int = 1,
    ) -> None:
        owner = get_controller()
        owner.checkpoint_current()
        # Check the request before the pointer moves. A direction that does not
        # fit the type was answered with a successful reply after hovering loc,
        # and a count below 1 hovered loc without scrolling.
        directions = {"vertical": ("up", "down"), "horizontal": ("left", "right")}
        if type not in directions:
            raise ValueError('Invalid type. Use "horizontal" or "vertical".')
        if direction not in directions[type]:
            first, second = directions[type]
            raise ValueError(f'Invalid direction. Use "{first}" or "{second}".')
        if wheel_times < 1:
            raise ValueError("wheel_times must be 1 or more")
        if loc:
            self.move(loc)

        def _wheel_steps(wheel_fn) -> None:
            for i in range(wheel_times):
                owner.checkpoint_current()
                wheel_fn(1, waitTime=0.0 if i < wheel_times - 1 else uia.OPERATION_WAIT_TIME)
                owner.record_step_current()

        match type:
            case "vertical":
                _wheel_steps(uia.WheelUp if direction == "up" else uia.WheelDown)
            case "horizontal":
                wheel_fn = uia.WheelUp if direction == "left" else uia.WheelDown
                with _capture_input_guard(for_input=True):
                    owner.checkpoint_current()
                    try:
                        owner.input_ledger.press(
                            "key:shift",
                            lambda: uia.PressKey(uia.Keys.VK_SHIFT, waitTime=0.05),
                            lambda: uia.ReleaseKey(uia.Keys.VK_SHIFT, waitTime=0.05),
                            lambda: owner.physical_key_down(uia.Keys.VK_SHIFT),
                        )
                        _wheel_steps(wheel_fn)
                    finally:
                        owner.input_ledger.release("key:shift")

    def _normalize_drag_duration(self, duration: float | int | str | None) -> float | None:
        if duration is None:
            return None
        if isinstance(duration, bool):
            raise ValueError("duration must be a finite number of seconds")
        try:
            effective_duration = float(duration)
        except (TypeError, ValueError) as exc:
            raise ValueError("duration must be a finite number of seconds") from exc
        if not math.isfinite(effective_duration):
            raise ValueError("duration must be a finite number of seconds")
        if effective_duration < 0 or effective_duration > 10:
            raise ValueError("duration must be between 0 and 10 seconds")
        return effective_duration

    @staticmethod
    def _normalize_drag_point(value: object, name: str) -> tuple[int, int]:
        if not isinstance(value, (list, tuple)) or len(value) != 2:
            raise ValueError(f"{name} must be a list or tuple of exactly 2 integers [x, y]")
        x, y = value
        if any(isinstance(item, bool) or not isinstance(item, int) for item in (x, y)):
            raise ValueError(f"{name} must contain exactly 2 integers")
        return x, y

    def drag(
        self,
        loc: tuple[int, int] | list[int],
        from_loc: tuple[int, int] | list[int] | None = None,
        duration: float | int | str | None = None,
    ) -> dict[str, object]:
        owner = get_controller()
        x, y = self._normalize_drag_point(loc, "loc")
        normalized_from_loc = (
            None if from_loc is None else self._normalize_drag_point(from_loc, "from_loc")
        )
        effective_duration = self._normalize_drag_duration(duration)
        # Check both ends before the wait and the button press: SetCursorPos would
        # clamp a point off the desktop to its edge.
        if normalized_from_loc is not None:
            self._validate_screen_point(*normalized_from_loc)
        self._validate_screen_point(x, y)
        owner.checkpoint_current()
        sleep(0.5)
        with _capture_input_guard(for_input=True):
            owner.checkpoint_current()
            if normalized_from_loc is None:
                cx, cy = uia.GetCursorPos()
            else:
                cx, cy = normalized_from_loc
            try:
                owner.input_ledger.press(
                    "mouse:left",
                    lambda: uia.PressMouse(cx, cy, waitTime=0.05),
                    lambda: uia.ReleaseMouse(waitTime=0.05),
                    lambda: owner.physical_mouse_down("left"),
                )
                owner.record_step_current()
                # Keep both the legacy drag and duration-based drag interruptible.
                steps = (
                    max(1, min(80, max(abs(x - cx), abs(y - cy)) // 20))
                    if effective_duration is None
                    else max(1, min(200, math.ceil(effective_duration / 0.01)))
                )
                interval = 0.01 if effective_duration is None else effective_duration / steps
                for step in range(1, steps + 1):
                    owner.checkpoint_current()
                    uia.SetCursorPos(
                        cx + round((x - cx) * step / steps), cy + round((y - cy) * step / steps)
                    )
                    owner.record_step_current()
                    if interval:
                        sleep(interval)
            finally:
                owner.input_ledger.release("mouse:left")
        return {"start": [cx, cy], "end": [x, y], "duration": effective_duration}

    def move(self, loc: tuple[int, int]):
        owner = get_controller()
        x, y = loc
        self._validate_screen_point(x, y)
        owner.checkpoint_current()
        cx, cy = uia.GetCursorPos()
        steps = max(1, min(80, max(abs(x - cx), abs(y - cy)) // 20))
        for step in range(1, steps + 1):
            owner.checkpoint_current()
            uia.SetCursorPos(cx + (x - cx) * step // steps, cy + (y - cy) * step // steps)
            owner.record_step_current()
            sleep(0.003)

    def shortcut(self, shortcut: str):
        vks = _shortcut_to_vks(shortcut)
        owner = get_controller()
        owner.checkpoint_current()
        held: list[int] = []
        failure: Exception | None = None
        try:
            for vk in vks[:-1]:
                _send_shortcut_vk(vk, True)
                held.append(vk)
                sleep(0.02)
            _send_shortcut_vk(vks[-1], True)
            sleep(0.02)
            _send_shortcut_vk(vks[-1], False)
            sleep(0.02)
        except Exception as error:
            failure = error
        finally:
            # Release whatever is still held even if delivery failed midway, so a
            # modifier is never left latched down. Each release keeps its own try:
            # one blocked injection must not skip the keys above it still coming
            # up, and the first fault is the one worth reporting.
            for vk in reversed(held):
                try:
                    _send_shortcut_vk(vk, False)
                    sleep(0.02)
                except Exception as error:
                    failure = failure or error
        if failure is not None:
            raise failure
        owner.record_step_current()

    def multi_select(self, press_ctrl: bool | str = False, locs: list[tuple[int, int]] = []):
        owner = get_controller()
        owner.checkpoint_current()
        press_ctrl = press_ctrl is True or (
            isinstance(press_ctrl, str) and press_ctrl.lower() == "true"
        )
        # Validate every point before Ctrl goes down, so bad input fails without
        # touching the keyboard (and without clicking half of the list).
        points = [self._normalize_drag_point(loc, f"locs[{i}]") for i, loc in enumerate(locs)]
        for x, y in points:
            self._validate_screen_point(x, y)
            self._refuse_if_blocked(x, y, action="clicked")
        with _capture_input_guard(for_input=True) if press_ctrl else nullcontext():
            try:
                if press_ctrl:
                    owner.checkpoint_current()
                    owner.input_ledger.press(
                        "key:ctrl",
                        lambda: uia.PressKey(uia.Keys.VK_CONTROL, waitTime=0.05),
                        lambda: uia.ReleaseKey(uia.Keys.VK_CONTROL, waitTime=0.05),
                        lambda: owner.physical_key_down(uia.Keys.VK_CONTROL),
                    )
                for x, y in points:
                    owner.checkpoint_current()
                    uia.Click(x, y, waitTime=0.2)
                    owner.record_step_current()
                    sleep(0.5)
            finally:
                if press_ctrl:
                    owner.input_ledger.release("key:ctrl")

    def multi_edit(self, locs: list[tuple[int, int, str]]) -> list[str]:
        # Check every field first. Type checks its own point too, but only after
        # the fields before it have been cleared and retyped, and it fails on a
        # text that is not a string only after clicking and clearing its field.
        for x, y, text in locs:
            if not isinstance(text, str):
                raise ValueError(f"Text for the field at ({x},{y}) must be a string, not {text!r}")
            self._validate_screen_point(x, y)
            self._refuse_if_blocked(x, y)
        notes = []
        for loc in locs:
            get_controller().checkpoint_current()
            x, y, text = loc
            try:
                note = self.type((x, y), text=text, clear=True)
            except ControlBlocked:
                raise  # The person took over. The control guard reports that.
            except (RuntimeError, OSError) as e:  # OSError: Windows refused the click
                if len(locs) == 1:
                    raise
                raise type(e)(self._describe_partial_edit(locs, notes, e)) from e
            # Type's own warnings start a sentence; elsewhere the word is the field's text or name.
            notes.append(re.sub(r"(?:^|(?<=\. ))Warning:", f"Warning at ({x},{y}):", note))
        return notes

    @staticmethod
    def _describe_partial_edit(
        locs: list[tuple[int, int, str]], notes: list[str], error: Exception
    ) -> str:
        """Say which fields MultiEdit had filled when Type failed at the next one.

        Type's message is about its own field, so "Nothing was typed" would read as if no
        field had changed.
        """
        points = [f"({x},{y})" for x, y, _ in locs]
        filled = len(notes)
        done = f": {', '.join(points[:filled])}" if filled else ""
        lines = [f"Filled {filled} of {len(locs)} fields{done}."]
        lines += [note for note in notes if "Warning at (" in note]
        lines.append(f"Failed at {points[filled]}: {error}")
        if points[filled + 1 :]:
            lines.append(f"Not reached: {', '.join(points[filled + 1 :])}.")
        return "\n".join(lines)

    def scrape(self, url: str) -> str:
        current_url = url
        try:
            for _ in range(5):
                response = safe_get(current_url, timeout=10)
                if response.next is None:
                    break
                # Not the Location header itself: requests reads it as Latin-1, but servers
                # send a non-ASCII address in it as UTF-8. The next request has it decoded.
                current_url = response.next.url
            else:
                raise ValueError("Too many redirects while fetching URL")
            response.raise_for_status()
        except requests.exceptions.HTTPError as e:
            raise ValueError(f"HTTP error for {current_url}: {e}") from e
        except requests.exceptions.ConnectionError as e:
            raise ConnectionError(f"Failed to connect to {current_url}: {e}") from e
        except requests.exceptions.Timeout as e:
            raise TimeoutError(f"Request timed out for {current_url}: {e}") from e
        has_charset = "charset" in response.headers.get("content-type", "").lower()
        if not has_charset and response.encoding == "ISO-8859-1":
            # requests assumes ISO-8859-1 for ``text/*`` without a charset
            # (RFC 2616) and ignores the in-document ``<meta charset>``, so
            # non-ASCII pages come back as mojibake. Sniff the body instead.
            response.encoding = response.apparent_encoding or "utf-8"
        body = response.content
        if body.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)) and not body.startswith(
            codecs.BOM_UTF32_LE  # begins with the same two bytes
        ):
            # As in a browser, a byte order mark wins over the charset the server declares.
            response.encoding = "utf-16"
        elif body.startswith(codecs.BOM_UTF8):
            response.encoding = "utf-8-sig"  # also drops the mark from the text
        # markdownify reads any other body as one HTML text node: it collapses
        # line breaks and indentation and escapes "_" and "*", which mangles
        # JSON, source files and plain text. A missing type keeps the old path.
        media_type = response.headers.get("content-type", "").split(";")[0].strip().lower()
        text = response.text
        if media_type not in _HTML_MEDIA_TYPES and _is_binary(text):
            raise ValueError(
                "This URL is a binary file such as a PDF or an image, which Scrape cannot read. "
                "Open it in a browser, or download it, for example with Invoke-WebRequest -OutFile."
            )
        if media_type and media_type not in _HTML_MEDIA_TYPES:
            return text
        return markdownify(html=text)

    def is_overlay_window(self, element: uia.Control) -> bool:
        """Return True if the window is a decorative overlay rather than a real app window.

        "No children" alone is deliberately not enough. When UIA child
        enumeration degrades — as it does on Windows ARM64 under x86-emulated
        Python — every window looks childless, and treating that as an overlay
        filters out the entire desktop and leaves the caller blind. A real app
        window always has a title, so require both signals.

        The word "Overlay" in the title is not enough either: "CSS Overlay - Google Chrome"
        is an app window. It has a title bar, which the overlays of NVIDIA or Steam lack.
        """
        name = element.Name.strip()
        if "Overlay" in name:
            return not self._has_title_bar(element.NativeWindowHandle)
        return not name and len(element.GetChildren()) == 0

    @staticmethod
    def _has_title_bar(hwnd: int) -> bool:
        """Whether the window has the title bar style, also if it draws the bar itself."""
        try:
            style = win32gui.GetWindowLong(hwnd, win32con.GWL_STYLE)
        except win32gui.error:
            return False
        return style & win32con.WS_CAPTION == win32con.WS_CAPTION

    @staticmethod
    def _whole_window_title(hwnd: int) -> str:
        user32 = ctypes.windll.user32
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return ""
        buffer = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buffer, length + 1)
        return buffer.value

    @staticmethod
    def _is_cloaked(hwnd: int) -> bool:
        """Whether Windows keeps the window off the screen although it is visible."""
        DWMWA_CLOAKED = 14
        cloaked = ctypes.c_int(0)
        result = ctypes.windll.dwmapi.DwmGetWindowAttribute(
            ctypes.c_void_p(hwnd), DWMWA_CLOAKED, ctypes.byref(cloaked), ctypes.sizeof(cloaked)
        )
        return result == 0 and cloaked.value != 0

    @staticmethod
    def visible_window_titles() -> list[str]:
        """Titles of the visible top-level windows, on any virtual desktop.

        Read with EnumWindows rather than the UI tree, so dialogs and message
        boxes count even where get_windows leaves them out, and no tree capture
        is needed. A window missed here reads as closed, so only these are left
        out: this server's own overlays, the windows of the program that launched
        it (a terminal title can quote the title waited for), and windows that are
        cloaked on the current desktop, such as Windows Input Experience. A window
        on another virtual desktop is cloaked too, but it is open, so a cloaked
        window whose desktop is unknown stays in the list. The desktop alone
        decides nothing, as it can answer false for a window just opened.
        Each title is read whole (pywin32's GetWindowText stops at 511 characters).
        """
        titles: list[str] = []
        own_pid = os.getpid()

        def callback(hwnd, _):
            try:
                if (
                    win32gui.IsWindowVisible(hwnd)
                    and win32process.GetWindowThreadProcessId(hwnd)[1] != own_pid
                    and not is_host_window(hwnd)
                    and not (
                        Desktop._is_cloaked(hwnd)
                        and is_window_on_current_desktop(hwnd, default=False)
                    )
                    and (title := Desktop._whole_window_title(hwnd))
                ):
                    titles.append(title)
            except Exception:
                pass
            return True

        win32gui.EnumWindows(callback, None)
        return titles

    def get_controls_handles(self, optimized: bool = False) -> list[int]:
        handles = []
        own_pid = os.getpid()

        def owned_by_this_server(hwnd) -> bool:
            # The control overlay (7 WindowsMCPControl_* windows) and the click flashes live in this
            # process. They are never a target, and the tree walk spends about a second on each one,
            # which made every Snapshot and every after-state take ~15 s. A handle whose owner cannot
            # be read is kept, as before.
            try:
                return win32process.GetWindowThreadProcessId(hwnd)[1] == own_pid
            except Exception:
                return False

        # For even more faster results (still under development)
        def callback(hwnd, _):
            try:
                # Validate handle before checking properties
                if (
                    win32gui.IsWindow(hwnd)
                    and win32gui.IsWindowVisible(hwnd)
                    and is_window_on_current_desktop(hwnd)
                    and not owned_by_this_server(hwnd)
                ):
                    handles.append(hwnd)
            except Exception:
                # Skip invalid handles without logging (common during window enumeration)
                pass

        win32gui.EnumWindows(callback, None)

        if desktop_hwnd := win32gui.FindWindow("Progman", None):
            handles.append(desktop_hwnd)
        if taskbar_hwnd := win32gui.FindWindow("Shell_TrayWnd", None):
            handles.append(taskbar_hwnd)
        if secondary_taskbar_hwnd := win32gui.FindWindow("Shell_SecondaryTrayWnd", None):
            handles.append(secondary_taskbar_hwnd)
        # EnumWindows reports the windows in z-order (front first), and get_windows() takes the
        # position as each window's depth. The shell windows are usually reported by EnumWindows
        # too, so keep each handle at its first position only.
        return list(dict.fromkeys(handles))

    # Tuned retry envelope for transient UIA empty results. The OS
    # briefly returns NULL from GetForegroundWindow during focus
    # transitions, app launches, and notification overlays — three
    # attempts at 100 ms each covers the typical race without
    # noticeably slowing the snapshot path when state is steady.
    _UIA_RETRIES = 3
    _UIA_RETRY_SLEEP_MS = 100

    def get_active_window(self, windows: list[Window] | None = None) -> Window | None:
        """Return the foreground app window, retrying briefly on transient
        empty results.

        GetForegroundWindow can return NULL during focus transitions, app
        launches, and notification-overlay flicker — even when there is a
        visible focused window on screen. Without a retry, Snapshot
        reports "No active window found" and the caller is left blind.
        """
        last_error = None
        for attempt in range(self._UIA_RETRIES):
            try:
                if windows is None:
                    windows, _ = self.get_windows()
                active_window = self.get_foreground_window()
                if active_window is None:
                    if self.get_foreground_host_window() is not None:
                        # Left out on purpose, not a transient NULL: a retry
                        # would only wait and find the same window.
                        return None
                    # NULL foreground — retry, this often clears on the
                    # next pass once whatever was transitioning settles.
                    sleep(self._UIA_RETRY_SLEEP_MS / 1000.0)
                    continue
                if active_window.ClassName == "Progman":
                    return None
                active_window_handle = active_window.NativeWindowHandle
                for window in windows:
                    if window.handle != active_window_handle:
                        continue
                    return window
                # In case active window is not present in the windows list
                return Window(
                    **{
                        "name": active_window.Name,
                        "is_browser": self.is_window_browser(active_window),
                        "depth": 0,
                        "bounding_box": BoundingBox(
                            left=active_window.BoundingRectangle.left,
                            top=active_window.BoundingRectangle.top,
                            right=active_window.BoundingRectangle.right,
                            bottom=active_window.BoundingRectangle.bottom,
                            width=active_window.BoundingRectangle.width(),
                            height=active_window.BoundingRectangle.height(),
                        ),
                        "status": self.get_window_status(active_window),
                        "handle": active_window_handle,
                        "process_id": active_window.ProcessId,
                    }
                )
            except Exception as ex:
                last_error = ex
                if uia.is_timeout_exception(ex):
                    # The foreground window is not answering UI Automation; a retry
                    # would only wait out the same timeout again.
                    break
                # Same retry policy for transient exceptions —
                # ControlFromHandle(NULL) raises during focus transitions
                # and the next attempt usually succeeds.
                sleep(self._UIA_RETRY_SLEEP_MS / 1000.0)
                continue
        if last_error is not None:
            logger.error(f"Error in get_active_window after {attempt + 1} attempt(s): {last_error}")
            # A browser in front that doesn't answer in time is still the window to read. If that
            # fails too, the capture says so.
            handle = uia.GetForegroundWindow()
            for window in windows or []:
                if window.is_browser and window.handle == handle:
                    return window
        return None

    def get_foreground_window(self) -> uia.Control | None:
        handle = uia.GetForegroundWindow()
        # NULL handle means no window has foreground focus right now —
        # don't pass that into ControlFromHandle, which would raise.
        if not handle:
            return None
        if is_host_window(handle):
            return None
        excluded_processes = _excluded_process_names()
        if excluded_processes:
            process_name = _window_process_name(handle)
            if process_name and process_name.casefold() in excluded_processes:
                return None
        return self.get_window_from_element_handle(handle)

    def get_foreground_host_window(self) -> int | None:
        """Return the foreground window's handle if the program that launched this server owns it.

        Such a window is kept out of UI Automation, so `get_foreground_window` reports
        None for it, as it does when nothing is in front.
        """
        handle = uia.GetForegroundWindow()
        if handle and is_host_window(handle):
            return handle
        return None

    def get_window_from_element_handle(self, element_handle: int) -> uia.Control:
        starting_control = uia.ControlFromHandle(element_handle)
        current = starting_control
        root_handle = uia.GetRootControl().NativeWindowHandle
        visited_rids: set[tuple[int, ...]] = set()
        visited_handles: set[int] = set()

        def _record(ctrl: uia.Control) -> bool:
            try:
                rid = ctrl.GetRuntimeId()
                if rid:
                    key = tuple(rid)
                    if key in visited_rids:
                        return False
                    visited_rids.add(key)
                    return True
            except Exception:
                pass
            try:
                hwnd = ctrl.NativeWindowHandle
                if hwnd:
                    if hwnd in visited_handles:
                        return False
                    visited_handles.add(hwnd)
            except Exception:
                pass
            return True

        _record(current)
        max_parent_walk_depth = 256
        for _ in range(max_parent_walk_depth):
            parent = current.GetParentControl()
            if parent is None or parent.NativeWindowHandle == root_handle:
                return current
            if not _record(parent):
                logger.warning(
                    "Cycle detected in get_window_from_element_handle; returning starting control."
                )
                return starting_control
            current = parent
        logger.warning(
            "Depth cap (%d) exceeded in get_window_from_element_handle; returning starting control.",
            max_parent_walk_depth,
        )
        return starting_control

    def _read_window(self, hwnd: int, depth: int) -> Window | None:
        """Read a window through UI Automation, or return None if it is not an app window."""
        child = uia.ControlFromHandle(hwnd)

        # Filter out Overlays (e.g. NVIDIA, Steam)
        if self.is_overlay_window(child):
            return None

        if not isinstance(child, (uia.WindowControl, uia.PaneControl)):
            return None

        if child.GetPattern(uia.PatternId.WindowPattern) is None:
            return None

        status = self.get_window_status(child)

        bounding_rect = child.BoundingRectangle
        if bounding_rect.isempty() and status != Status.MINIMIZED:
            return None

        return Window(
            name=child.Name,
            depth=depth,
            status=status,
            bounding_box=BoundingBox(
                left=bounding_rect.left,
                top=bounding_rect.top,
                right=bounding_rect.right,
                bottom=bounding_rect.bottom,
                width=bounding_rect.width(),
                height=bounding_rect.height(),
            ),
            handle=child.NativeWindowHandle,
            process_id=child.ProcessId,
            is_browser=self.is_window_browser(child),
        )

    def _slow_browser_window(self, hwnd: int, depth: int) -> Window | None:
        """Return the main window of a browser that UI Automation didn't report as an app window.

        A browser that answers too slowly looks like that. The tree walk reads every window that
        isn't listed as an app, which would keep the browser slow until it is restarted (#660).
        Windows knows the title and the place without asking the browser. A menu, a popup or a
        dialog has no title or has an owner window, and stays unlisted.
        """
        try:
            title = self._whole_window_title(hwnd)
            if not title.strip() or win32gui.GetWindow(hwnd, win32con.GW_OWNER):
                return None
            if not Browser.has_process(_window_process_name(hwnd) or ""):
                return None
            if win32gui.GetClassName(hwnd) == "#32770":  # A message box can lack an owner.
                return None
            if win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE) & win32con.WS_EX_TOOLWINDOW:
                return None
            if self._is_cloaked(hwnd):
                return None
            box = self._window_boxes([hwnd])[hwnd]
            if box.width <= 0 or box.height <= 0:
                return None
            _, process_id = win32process.GetWindowThreadProcessId(hwnd)
            if uia.IsIconic(hwnd):
                status = Status.MINIMIZED
            else:
                status = Status.MAXIMIZED if uia.IsZoomed(hwnd) else Status.NORMAL
        except Exception:
            logger.debug("Could not read window %s with Win32", hwnd, exc_info=True)
            return None
        return Window(
            name=title,
            depth=depth,
            status=status,
            bounding_box=box,
            handle=hwnd,
            process_id=process_id,
            is_browser=True,
        )

    def _slow_browser_windows(
        self, controls_handles: list[int], listed_handles: set[int]
    ) -> list[Window]:
        """Return the browser windows that get_windows() should have listed.

        It doesn't list them itself because of the App tool: to switch to a browser that doesn't
        answer at all takes until it answers again.
        """
        excluded_processes = _excluded_process_names()
        found = []
        for depth, hwnd in enumerate(controls_handles):
            if hwnd in listed_handles or is_host_window(hwnd):
                continue
            window = self._slow_browser_window(hwnd, depth)
            if window is None:
                continue
            if (_window_process_name(hwnd) or "").casefold() in excluded_processes:
                continue
            found.append(window)
        return found

    def get_windows(
        self, controls_handles: list[int] | None = None
    ) -> tuple[list[Window], set[int]]:
        try:
            windows = []
            window_handles = set()
            if controls_handles is None:
                controls_handles = self.get_controls_handles()
            excluded_processes = _excluded_process_names()
            for depth, hwnd in enumerate(controls_handles):
                if is_host_window(hwnd):
                    continue
                if excluded_processes:
                    process_name = _window_process_name(hwnd)
                    if process_name and process_name.casefold() in excluded_processes:
                        continue
                try:
                    window = self._read_window(hwnd, depth)
                except Exception as ex:
                    # It may have closed since it was listed. The other windows still count.
                    logger.debug("Skipping window %s that could not be read: %s", hwnd, ex)
                    continue
                if window is not None:
                    windows.append(window)
                    window_handles.add(window.handle)
        except Exception as ex:
            logger.error(f"Error in get_windows: {ex}")
            windows = []
        return windows, window_handles

    def get_screen_size(self) -> Size:
        width, height = uia.GetVirtualScreenSize()
        return Size(width=width, height=height)

    def get_screen_box(self) -> BoundingBox:
        left, top, width, height = uia.GetVirtualScreenRect()
        return BoundingBox(
            left=left,
            top=top,
            right=left + width,
            bottom=top + height,
            width=width,
            height=height,
        )

    @staticmethod
    def parse_display_selection(
        display: int | list[int] | tuple[int, ...] | None,
    ) -> list[int] | None:
        if display is None or display == "":
            return None

        if isinstance(display, bool):
            raise ValueError(
                "display must be a JSON array of zero-based active display indices, for example [0] or [0,1]"
            )

        if isinstance(display, int):
            values = [display]
        elif isinstance(display, (list, tuple)):
            values = list(display)
        else:
            raise ValueError(
                "display must be a JSON array of zero-based active display indices, for example [0] or [0,1]"
            )

        unique_values: list[int] = []
        for value in values:
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError("display must contain only zero-based active display indices")
            if value not in unique_values:
                unique_values.append(value)
        return unique_values or None

    def parse_region_selection(self, region: list[int] | tuple[int, ...] | None) -> uia.Rect | None:
        if region is None or region == "":
            return None

        if not isinstance(region, (list, tuple)) or len(region) != 4:
            raise ValueError("region must be a JSON array of 4 integers [left, top, right, bottom]")

        values = []
        for item in region:
            if isinstance(item, bool) or not isinstance(item, int):
                raise ValueError("region must contain only integers [left, top, right, bottom]")
            values.append(item)

        left, top, right, bottom = values
        if right <= left or bottom <= top:
            raise ValueError("region must satisfy right > left and bottom > top")

        candidate = uia.Rect(left, top, right, bottom)
        screen_box = self.get_screen_box()
        screen_rect = uia.Rect(screen_box.left, screen_box.top, screen_box.right, screen_box.bottom)
        overlap = candidate.intersect(screen_rect)
        if overlap.width() <= 0 or overlap.height() <= 0:
            raise ValueError(
                f"region {region} does not overlap the virtual screen bounds "
                f"{screen_box.xyxy_to_string()}"
            )

        return candidate

    @staticmethod
    def get_displays() -> list[uia.DisplayInfo]:
        return uia.GetDisplays()

    @staticmethod
    def _display_to_view(display: uia.DisplayInfo) -> Display:
        return Display(
            index=display.index,
            device_name=display.device_name,
            bounding_box=Desktop._rect_to_bounding_box(display.rect),
            primary=display.primary,
        )

    def get_display_union_rect(
        self,
        display_indices: list[int],
        displays: list[uia.DisplayInfo] | None = None,
    ) -> uia.Rect:
        displays = displays if displays is not None else self.get_displays()
        if not displays:
            logger.warning(
                "Monitor enumeration returned no monitors while display filter was requested"
            )
            raise ValueError("No displays detected")

        display_by_index = {display.index: display for display in displays}
        invalid_indices = [index for index in display_indices if index not in display_by_index]
        if invalid_indices:
            available_indices = ",".join(str(display.index) for display in displays)
            logger.warning(
                "Invalid display selection %s. Available displays: %s",
                invalid_indices,
                available_indices,
            )
            raise ValueError(
                f"Invalid display index {invalid_indices[0]}. Available displays: {available_indices}"
            )

        selected_rects = [display_by_index[index].rect for index in display_indices]
        return uia.Rect(
            left=min(rect.left for rect in selected_rects),
            top=min(rect.top for rect in selected_rects),
            right=max(rect.right for rect in selected_rects),
            bottom=max(rect.bottom for rect in selected_rects),
        )

    def get_screenshot(self, capture_rect: uia.Rect | None = None) -> Image.Image:
        controller = get_controller()
        # Let physical input through before hiding the indicator, once AI-held
        # mouse buttons or modifiers have been released.
        with _capture_input_guard():
            capture_generation = controller.pause_for_capture()
            restored = False
            try:
                with control_overlay.suspend_for_capture():
                    if not flash_overlay.cancel_active_flash():
                        raise RuntimeError("Previous screenshot flash did not close before capture")
                    image, used_backend = screenshot_capture.capture(capture_rect)
                    self._last_screenshot_backend = used_backend
                restored = True
            finally:
                controller.resume_after_capture(capture_generation, restored=restored)
            flash_overlay.show_capture_flash(capture_rect)
        return image

    @staticmethod
    def _draw_grid_lines(image: Image.Image, grid_lines: tuple[int, int]) -> None:
        """Divide the image into grid_lines = (columns, rows) equal cells with light gray lines."""
        draw = ImageDraw.Draw(image)
        image_width, image_height = image.size
        w_count, h_count = grid_lines
        for i in range(1, w_count):
            x = image_width * i // w_count
            draw.line([(x, 0), (x, image_height)], fill=(200, 200, 200, 128), width=1)
        for i in range(1, h_count):
            y = image_height * i // h_count
            draw.line([(0, y), (image_width, y)], fill=(200, 200, 200, 128), width=1)

    def get_annotated_screenshot(
        self,
        nodes: list[TreeElementNode],
        cursor_pos: tuple[int, int] | None = None,
        grid_lines: tuple[int, int] | None = None,
        capture_rect: uia.Rect | None = None,
        screenshot: Image.Image | None = None,
    ) -> Image.Image:
        if screenshot is None:
            screenshot = self.get_screenshot(capture_rect=capture_rect)
        annotated_screenshot = screenshot.copy()
        draw = ImageDraw.Draw(annotated_screenshot)
        image_width, image_height = annotated_screenshot.size
        font_size = 12
        try:
            font = ImageFont.truetype("arial.ttf", font_size)
        except IOError:
            font = ImageFont.load_default()

        def get_random_color():
            return "#{:06x}".format(random.randint(0, 0xFFFFFF))

        def clamp(value: float, minimum: float, maximum: float) -> float:
            return max(minimum, min(value, maximum))

        def get_label_size(text: str) -> tuple[int, int]:
            text_box = draw.textbbox((0, 0), text, font=font)
            return text_box[2] - text_box[0] + 4, text_box[3] - text_box[1] + 4

        def draw_label(text: str, x: float, y: float, color: str) -> None:
            label_width, label_height = get_label_size(text)
            label_x = int(clamp(x, 0, max(0, image_width - label_width)))
            label_y = int(clamp(y, 0, max(0, image_height - label_height)))
            draw.rectangle(
                [(label_x, label_y), (label_x + label_width, label_y + label_height)],
                fill=color,
            )
            draw.text((label_x + 2, label_y + 2), text, fill=(255, 255, 255), font=font)

        if capture_rect:
            left_offset, top_offset = capture_rect.left, capture_rect.top
        else:
            left_offset, top_offset, _, _ = uia.GetVirtualScreenRect()

        # Draw grid lines if requested
        if grid_lines:
            self._draw_grid_lines(annotated_screenshot, grid_lines)

        def draw_annotation(label, node: TreeElementNode):
            box = node.bounding_box
            color = get_random_color()

            adjusted_left = int(box.left - left_offset)
            adjusted_top = int(box.top - top_offset)
            adjusted_right = int(box.right - left_offset)
            adjusted_bottom = int(box.bottom - top_offset)
            clipped_box = (
                int(clamp(adjusted_left, 0, image_width - 1)),
                int(clamp(adjusted_top, 0, image_height - 1)),
                int(clamp(adjusted_right, 0, image_width - 1)),
                int(clamp(adjusted_bottom, 0, image_height - 1)),
            )
            left, top, right, bottom = clipped_box
            if right <= left or bottom <= top:
                return

            draw.rectangle(clipped_box, outline=color, width=2)

            label_text = str(label)
            label_width, label_height = get_label_size(label_text)
            label_x = right - label_width
            label_y = top - label_height - 2
            if label_y < 0:
                label_y = bottom + 2
            draw_label(label_text, label_x, label_y, color)

        # Draw annotations sequentially: PIL ImageDraw is not thread-safe and
        # drawing is GIL-bound, so parallel execution adds risk without speed.
        for i, node in enumerate(nodes):
            draw_annotation(i, node)

        # Draw cursor highlight if pos provided
        if cursor_pos:
            cx, cy = cursor_pos
            acx = int(cx - left_offset)
            acy = int(cy - top_offset)

            # Draw a distinctive marker (e.g., a circle or crosshair with a box)
            r = 15
            draw.ellipse([acx - r, acy - r, acx + r, acy + r], outline="red", width=3)
            draw.line([acx - r, acy, acx + r, acy], fill="red", width=2)
            draw.line([acx, acy - r, acx, acy + r], fill="red", width=2)

            # Draw "Cursor" label
            c_label = "CURSOR"
            draw_label(c_label, acx + r, acy - r, "red")

        return annotated_screenshot

    @staticmethod
    def _rect_to_bounding_box(rect: uia.Rect | None) -> BoundingBox | None:
        if rect is None:
            return None
        return BoundingBox(
            left=rect.left,
            top=rect.top,
            right=rect.right,
            bottom=rect.bottom,
            width=rect.width(),
            height=rect.height(),
        )

    @staticmethod
    def _point_in_region(point: tuple[int, int], region: BoundingBox) -> bool:
        x, y = point
        return region.left <= x < region.right and region.top <= y < region.bottom

    @staticmethod
    def _window_handle_in_region(handle: int, region: BoundingBox) -> bool:
        """Return whether the window overlaps `region`, asking Win32 only.

        For a window that UI Automation must not be asked about. A window whose
        rectangle cannot be read counts as inside.
        """
        try:
            left, top, right, bottom = win32gui.GetWindowRect(handle)
        except Exception:
            return True
        overlaps_across = min(right, region.right) > max(left, region.left)
        overlaps_down = min(bottom, region.bottom) > max(top, region.top)
        return overlaps_across and overlaps_down

    @staticmethod
    def _clip_bounding_box_to_region(
        box: BoundingBox | None, region: BoundingBox
    ) -> BoundingBox | None:
        if box is None:
            return None
        left = max(box.left, region.left)
        top = max(box.top, region.top)
        right = min(box.right, region.right)
        bottom = min(box.bottom, region.bottom)
        if right <= left or bottom <= top:
            return None
        return BoundingBox(
            left=left,
            top=top,
            right=right,
            bottom=bottom,
            width=right - left,
            height=bottom - top,
        )

    def _filter_window_to_region(self, window: Window | None, region: BoundingBox) -> Window | None:
        if window is None:
            return None
        clipped_box = self._clip_bounding_box_to_region(window.bounding_box, region)
        if clipped_box is None:
            return None
        return Window(
            name=window.name,
            is_browser=window.is_browser,
            depth=window.depth,
            status=window.status,
            bounding_box=clipped_box,
            handle=window.handle,
            process_id=window.process_id,
        )

    @staticmethod
    def _window_boxes(handles: list[int]) -> dict[int, BoundingBox]:
        """Read where windows are without asking UI Automation, which host windows must not be."""
        boxes: dict[int, BoundingBox] = {}
        for handle in handles:
            try:
                left, top, right, bottom = win32gui.GetWindowRect(handle)
            except Exception:
                continue
            boxes[handle] = BoundingBox(
                left=left,
                top=top,
                right=right,
                bottom=bottom,
                width=right - left,
                height=bottom - top,
            )
        return boxes

    @staticmethod
    def _is_window_covered(window: Window, window_boxes: dict[int, BoundingBox]) -> bool:
        """Return True if other windows hide the window's bounding box completely.

        A click there would hit one of the others, so the elements of a hidden window can't
        be used. In a hidden browser, reading them also turns on accessibility (#660).

        The edges of the other windows divide the box into cells that are covered as a whole
        or not at all, so one point in each is enough. Windows is asked which window is there
        rather than comparing rectangles, because it looks through transparent overlays like
        a click does. Anything but one of ``window_boxes`` counts as not covering.
        """
        box = window.bounding_box
        others = {handle: b for handle, b in window_boxes.items() if handle != window.handle}
        xs = {box.left, box.right}
        ys = {box.top, box.bottom}
        for other in others.values():
            xs.update(x for x in (other.left, other.right) if box.left < x < box.right)
            ys.update(y for y in (other.top, other.bottom) if box.top < y < box.bottom)
        try:
            for left, right in pairwise(sorted(xs)):
                for top, bottom in pairwise(sorted(ys)):
                    point = ((left + right) // 2, (top + bottom) // 2)
                    hit = win32gui.GetAncestor(win32gui.WindowFromPoint(point), win32con.GA_ROOT)
                    if hit not in others:
                        return False
        except Exception:
            logger.debug("Could not check whether a window is covered", exc_info=True)
            return False
        return True

    @classmethod
    def _capture_areas(
        cls,
        capture_rect: uia.Rect,
        display_indices: list[int] | None,
        displays: list[uia.DisplayInfo],
    ) -> list[BoundingBox]:
        """Return the part of the captured rectangle on each display.

        ``display_indices`` leaves out a display that only lies between two selected ones.
        """
        capture_box = cls._rect_to_bounding_box(capture_rect)
        areas = [
            cls._clip_bounding_box_to_region(cls._rect_to_bounding_box(display.rect), capture_box)
            for display in displays
            if display_indices is None or display.index in display_indices
        ]
        return [area for area in areas if area is not None] or [capture_box]

    def _front_window(
        self, windows: list[Window], area: BoundingBox, covered_windows: dict[int, str]
    ) -> Window | None:
        """Return the topmost of ``windows`` in ``area``, except for the covered ones.

        Only ``windows`` can hide each other here, not the taskbar or a host window.
        """
        window_boxes = {window.handle: window.bounding_box for window in windows}
        for window in sorted(windows, key=lambda window: window.depth):
            if window.handle in covered_windows:
                continue
            frame = self._visible_frame(window)
            visible = None if frame is None else self._clip_bounding_box_to_region(frame, area)
            if visible is None:
                continue
            if not self._is_window_covered(replace(window, bounding_box=visible), window_boxes):
                return window
        return None

    @staticmethod
    def _visible_frame(window: Window) -> BoundingBox | None:
        """Return where the window is drawn, or None if it isn't.

        The bounding box also has the invisible borders to resize the window. Those of a
        maximized window reach into the next display.
        """
        try:
            if Desktop._is_cloaked(window.handle):
                return None
            if win32gui.GetWindowLong(window.handle, win32con.GWL_EXSTYLE) & (
                win32con.WS_EX_TRANSPARENT
            ):
                return None  # An overlay that clicks go through.
            DWMWA_EXTENDED_FRAME_BOUNDS = 9
            rect = ctypes.wintypes.RECT()
            result = ctypes.windll.dwmapi.DwmGetWindowAttribute(
                ctypes.c_void_p(window.handle),
                DWMWA_EXTENDED_FRAME_BOUNDS,
                ctypes.byref(rect),
                ctypes.sizeof(rect),
            )
            if result == 0 and rect.right > rect.left and rect.bottom > rect.top:
                return BoundingBox(
                    left=rect.left,
                    top=rect.top,
                    right=rect.right,
                    bottom=rect.bottom,
                    width=rect.right - rect.left,
                    height=rect.bottom - rect.top,
                )
        except Exception:
            logger.debug("Could not read where window %s is drawn", window.handle, exc_info=True)
        return window.bounding_box

    def _filter_windows_to_region(self, windows: list[Window], region: BoundingBox) -> list[Window]:
        filtered_windows: list[Window] = []
        for window in windows:
            filtered_window = self._filter_window_to_region(window, region)
            if filtered_window is not None:
                filtered_windows.append(filtered_window)
        return filtered_windows

    def _filter_tree_node_to_region(
        self,
        node: TreeElementNode,
        region: BoundingBox,
        is_reachable: Callable[[int, int], bool] | None = None,
    ) -> TreeElementNode | None:
        clipped_box = self._clip_bounding_box_to_region(node.bounding_box, region)
        if clipped_box is None or not self._is_center_reachable(clipped_box, is_reachable):
            return None
        return TreeElementNode(
            name=node.name,
            control_type=node.control_type,
            window_name=node.window_name,
            bounding_box=clipped_box,
            center=clipped_box.get_center(),
            metadata=node.metadata,
        )

    @staticmethod
    def _is_center_reachable(
        box: BoundingBox, is_reachable: Callable[[int, int], bool] | None
    ) -> bool:
        center = box.get_center()
        return is_reachable is None or is_reachable(center.x, center.y)

    def _filter_scroll_node_to_region(
        self,
        node,
        region: BoundingBox,
        is_reachable: Callable[[int, int], bool] | None = None,
    ):
        clipped_box = self._clip_bounding_box_to_region(node.bounding_box, region)
        if clipped_box is None or not self._is_center_reachable(clipped_box, is_reachable):
            return None
        return node.__class__(
            name=node.name,
            control_type=node.control_type,
            window_name=node.window_name,
            bounding_box=clipped_box,
            center=clipped_box.get_center(),
            metadata=node.metadata,
        )

    def _filter_semantic_node_to_region(
        self,
        node: SemanticNode | None,
        region: BoundingBox,
        clipped_elements: dict[int, TreeElementNode | ScrollElementNode],
    ) -> SemanticNode | None:
        if node is None:
            return None

        clipped_box = None
        if node.bounding_box is not None:
            clipped_box = self._clip_bounding_box_to_region(node.bounding_box, region)
            if clipped_box is None:
                return None

        filtered_children = []
        for child in node.children:
            filtered_child = self._filter_semantic_node_to_region(child, region, clipped_elements)
            if filtered_child is not None:
                filtered_children.append(filtered_child)

        if node.element_type != "desktop" and clipped_box is None and not filtered_children:
            return None
        if node.element is not None and id(node.element) not in clipped_elements:
            if not filtered_children:
                return None  # A click does not reach it, see is_reachable.

        filtered_node = SemanticNode(
            control_type=node.control_type,
            element_type=node.element_type,
            name=node.name,
            window_name=node.window_name,
            center=clipped_box.get_center() if clipped_box is not None else node.center,
            bounding_box=clipped_box,
            metadata=dict(node.metadata),
        )
        if node.element is not None:
            # Its element's clipped copy, whose place in the filtered lists is its label.
            filtered_node.element = clipped_elements.get(id(node.element))
        filtered_node.children = filtered_children
        return filtered_node

    def _filter_tree_state_to_region(
        self,
        tree_state,
        region: BoundingBox,
        is_reachable: Callable[[int, int], bool] | None = None,
    ):
        """Keep the elements inside *region*, clipped to it.

        With *is_reachable*, elements are also left out if it returns False for their center,
        the point a click on their label goes to.
        """
        # Each kept element's clipped copy, by the original's id(), for the filtered UI tree.
        clipped_elements = {}
        filtered_interactive_nodes = []
        for node in tree_state.interactive_nodes:
            filtered_node = self._filter_tree_node_to_region(node, region, is_reachable)
            if filtered_node is not None:
                filtered_interactive_nodes.append(filtered_node)
                clipped_elements[id(node)] = filtered_node

        filtered_scrollable_nodes = []
        for node in tree_state.scrollable_nodes:
            filtered_node = self._filter_scroll_node_to_region(node, region, is_reachable)
            if filtered_node is not None:
                filtered_scrollable_nodes.append(filtered_node)
                clipped_elements[id(node)] = filtered_node

        filtered_dom_node = None
        if tree_state.dom_node is not None:
            filtered_dom_node = self._filter_scroll_node_to_region(tree_state.dom_node, region)

        filtered_texts = [
            node
            for node in tree_state.dom_informative_nodes
            if self._clip_bounding_box_to_region(node.bounding_box, region) is not None
        ]

        filtered_semantic_root = self._filter_semantic_node_to_region(
            tree_state.semantic_tree_root,
            region,
            clipped_elements,
        )
        if filtered_semantic_root is not None:
            filtered_semantic_root.bounding_box = region
            filtered_semantic_root.center = region.get_center()

        return tree_state.__class__(
            status=tree_state.status,
            root_node=TreeElementNode(
                name="Desktop",
                control_type="PaneControl",
                bounding_box=region,
                center=region.get_center(),
                window_name="Desktop",
                metadata={},
            ),
            dom_node=filtered_dom_node,
            interactive_nodes=filtered_interactive_nodes,
            scrollable_nodes=filtered_scrollable_nodes,
            dom_informative_nodes=filtered_texts,
            capture_sec=tree_state.capture_sec,
            semantic_tree_root=filtered_semantic_root,
            truncated=tree_state.truncated,
            element_limit=tree_state.element_limit,
            timed_out=tree_state.timed_out,
            timed_out_window=tree_state.timed_out_window,
            failed_handles=list(tree_state.failed_handles),
            failed_windows=dict(tree_state.failed_windows),
            covered_windows=dict(tree_state.covered_windows),
            background_browsers=dict(tree_state.background_browsers),
        )
