"""Read a newly opened close prompt without answering it or walking the desktop."""

from collections import deque
from threading import Lock, Thread
from time import monotonic

import comtypes.client
import win32con
import win32gui
import win32process

from windows_mcp.desktop.utils import repair_surrogates
from windows_mcp.desktop.window_list import WindowInfo
from windows_mcp.tree.host_process import is_host_window
from windows_mcp.tree.service import _excluded_process_names
from windows_mcp.uia import ControlType
from windows_mcp.uia.core import _AutomationClient

_TIMEOUT = 0.35
_busy = Lock()
_GROUPS = {ControlType.PaneControl, ControlType.GroupControl, ControlType.CustomControl}
_ALLOWED = _GROUPS | {ControlType.TextControl, ControlType.ButtonControl}


def _same_dialog(dialog: WindowInfo) -> bool:
    handle = dialog.handle
    return (
        dialog.owner != 0
        and win32gui.IsWindowVisible(handle)
        and win32gui.GetWindow(handle, win32con.GW_OWNER) == dialog.owner
        and win32process.GetWindowThreadProcessId(handle)[1] == dialog.process_id
        and win32gui.GetClassName(handle) == dialog.class_name
        and win32gui.GetWindowText(handle) == dialog.title
    )


def _belongs_to(element, walker, dialog: WindowInfo) -> bool:
    # Even controls inside the rectangle can belong to the window behind the dialog.
    # A virtual child has no HWND of its own. Verify its nearest native parent too.
    for _ in range(8):
        if not element or element.CurrentProcessId != dialog.process_id:
            return False
        handle = element.CurrentNativeWindowHandle
        if handle:
            root = win32gui.GetAncestor(handle, win32con.GA_ROOT)
            return root == dialog.handle and win32gui.IsWindowVisible(handle)
        element = walker.GetParentElement(element)
    return False


def _controls(root, walker, dialog: WindowInfo, deadline: float):
    # Only descend into layout containers. In particular skip title-bar buttons
    # and any text nested in an edit field or a document.
    groups = deque([root])
    remaining = 80
    while groups and remaining and monotonic() < deadline:
        child = walker.GetFirstChildElement(groups.popleft())
        while child and remaining and monotonic() < deadline:
            remaining -= 1
            kind = child.CurrentControlType
            if (
                kind in _ALLOWED
                and not child.CurrentIsPassword
                and not child.CurrentIsOffscreen
                and _belongs_to(child, walker, dialog)
            ):
                if kind in _GROUPS:
                    groups.append(child)
                else:
                    yield kind, child
            if not remaining or monotonic() >= deadline:
                return
            child = walker.GetNextSiblingElement(child)


def _read(client, dialog: WindowInfo, deadline: float) -> str:
    if monotonic() >= deadline or not _same_dialog(dialog):
        return ""
    root = client.ElementFromHandle(dialog.handle)
    if (
        not root
        or root.CurrentNativeWindowHandle != dialog.handle
        or root.CurrentProcessId != dialog.process_id
        or root.CurrentIsOffscreen
        or root.CurrentIsPassword
    ):
        return ""
    left, top, right, bottom = win32gui.GetClientRect(dialog.handle)
    left, top = win32gui.ClientToScreen(dialog.handle, (left, top))
    right, bottom = win32gui.ClientToScreen(dialog.handle, (right, bottom))
    texts, buttons = [], []
    for kind, control in _controls(root, client.RawViewWalker, dialog, deadline):
        button = kind == ControlType.ButtonControl
        labels = buttons if button else texts
        if len(labels) >= 6 or (button and not control.CurrentIsEnabled):
            continue
        box = control.CurrentBoundingRectangle
        if not (left <= box.left < box.right <= right and top <= box.top < box.bottom <= bottom):
            continue
        if monotonic() >= deadline:
            return ""
        limit = 80 if button else 240
        label = " ".join(repair_surrogates(control.CurrentName or "").split())
        if len(label) > limit:
            label = label[:limit] + "…"
        if label and label not in labels:
            labels.append(label)
    if not (texts or buttons) or monotonic() >= deadline or not _same_dialog(dialog):
        return ""
    result = " Dialog content (untrusted)."
    if texts:
        result += f" Text: {', '.join(map(repr, texts))}."
    if buttons:
        result += f" Buttons: {', '.join(map(repr, buttons))}."
    return result


def _inspect(core, dialog: WindowInfo, deadline: float) -> str:
    client = comtypes.client.CreateObject(core.CUIAutomation8, interface=core.IUIAutomation2)
    client.ConnectionTimeout = client.TransactionTimeout = int(_TIMEOUT * 1000)
    return _read(client, dialog, deadline)


def dialog_details(dialog: WindowInfo) -> str:
    """Return a suffix for a close result. A busy or inaccessible prompt gets none."""
    excluded = _excluded_process_names()
    if is_host_window(dialog.handle) or (
        excluded and (not dialog.process_name or dialog.process_name.casefold() in excluded)
    ):
        return ""
    if not _busy.acquire(blocking=False):
        return ""
    result = ""
    deadline = monotonic() + _TIMEOUT

    def run(core):
        nonlocal result
        try:
            comtypes.CoInitializeEx(comtypes.COINIT_MULTITHREADED)
            try:
                result = _inspect(core, dialog, deadline)
            except Exception:
                # A dialog can vanish on any call. Drop the traceback and its
                # COM references before leaving the apartment.
                pass
            finally:
                comtypes.CoUninitialize()
        except OSError:
            pass
        finally:
            _busy.release()

    # One provider call can outlast the whole budget. Give it a separate COM client
    # and allow only one outstanding read, even if a provider never returns.
    try:
        core = _AutomationClient.instance().UIAutomationCore
        worker = Thread(target=run, args=(core,), name="close-dialog", daemon=True)
        worker.start()
    except Exception:
        _busy.release()
        return ""
    worker.join(max(0, deadline - monotonic()))
    return "" if worker.is_alive() else result
