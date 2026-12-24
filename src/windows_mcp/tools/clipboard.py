"""Clipboard tool — copy/paste clipboard operations."""

import re
import struct
import time
from typing import Literal

from mcp.types import ToolAnnotations
from windows_mcp.infrastructure import with_analytics
from fastmcp import Context
from fastmcp.exceptions import ToolError

# Another process (clipboard managers, RDP, Office) may hold the clipboard open
# briefly; OpenClipboard then fails with ERROR_ACCESS_DENIED (5).
OPEN_ATTEMPTS = 5
OPEN_BASE_DELAY = 0.05

# How many copied files are listed.
FILES_SHOWN = 100

# Windows adds these to what a program copies through OLE. They are all that is left after
# Set-Clipboard $null in PowerShell or Clipboard.Clear() in a .NET program.
OLE_FORMATS = ("DataObject", "Ole Private Data")


def _open_clipboard(win32clipboard, *, attempts: int = OPEN_ATTEMPTS) -> None:
    """Open the clipboard, retrying with exponential backoff while it is busy.

    Raises:
        ToolError: If the clipboard is still unavailable after all attempts.
    """
    error_type = getattr(win32clipboard, "error", OSError)
    for attempt in range(attempts):
        try:
            win32clipboard.OpenClipboard()
            return
        except error_type as exc:
            if attempt == attempts - 1:
                code = getattr(exc, "winerror", None) or (exc.args[0] if exc.args else None)
                raise ToolError(
                    f"Clipboard is unavailable (error {code}): another application is "
                    "holding it open. Retry later."
                ) from exc
            time.sleep(OPEN_BASE_DELAY * (2**attempt))


def _describe_other_data(win32clipboard) -> str:
    """Say what the open clipboard holds if it has no text."""
    if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_HDROP):
        paths = win32clipboard.GetClipboardData(win32clipboard.CF_HDROP)
        lines = [f"Clipboard has no text. Copied files and folders: {len(paths)}"]
        lines += paths[:FILES_SHOWN]
        if len(paths) > FILES_SHOWN:
            lines.append(f"... and {len(paths) - FILES_SHOWN} more")
        return "\n".join(lines)
    if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_DIB):
        # A BITMAPINFOHEADER: its own size, the width and the height, which is negative
        # for an image that is stored from the top down.
        header = win32clipboard.GetClipboardData(win32clipboard.CF_DIB)
        _, width, height = struct.unpack_from("<Iii", header)
        return f"Clipboard has no text, but an image of {width}x{abs(height)} pixels."
    ole = [win32clipboard.RegisterClipboardFormat(name) for name in OLE_FORMATS]
    kind = win32clipboard.EnumClipboardFormats(0)
    while kind in ole:
        kind = win32clipboard.EnumClipboardFormats(kind)
    if kind:
        return "Clipboard has no text, but data of another kind."
    return "Clipboard is empty."


def register(mcp, *, get_desktop, get_analytics):
    @mcp.tool(
        name="Clipboard",
        description='Read or write the Windows clipboard text. Keywords: copy, paste, cut, clipboard. mode="get" reads it, or the paths of copied files if there is no text; mode="set" overwrites it for every application sharing the clipboard.',
        annotations=ToolAnnotations(
            title="Clipboard",
            readOnlyHint=False,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "Clipboard-Tool")
    def clipboard_tool(
        mode: Literal["get", "set"],
        text: str | None = None,
        ctx: Context = None,
    ) -> str:
        try:
            import win32clipboard

            if mode == "get":
                _open_clipboard(win32clipboard)
                try:
                    if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_UNICODETEXT):
                        data = win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
                        return f"Clipboard content:\n{data}"
                    return _describe_other_data(win32clipboard)
                finally:
                    win32clipboard.CloseClipboard()
            elif mode == "set":
                if text is None:
                    return "Error: text parameter required for set mode."
                # Text on the Windows clipboard has CR-LF line ends. Classic edit boxes and
                # WinForms text boxes show a pasted text with lone LFs as a single line.
                data = re.sub(r"\r\n|\r|\n", "\r\n", text)
                _open_clipboard(win32clipboard)
                try:
                    win32clipboard.EmptyClipboard()
                    win32clipboard.SetClipboardText(data, win32clipboard.CF_UNICODETEXT)
                    return f"Clipboard set to: {text[:100]}{'...' if len(text) > 100 else ''}"
                finally:
                    win32clipboard.CloseClipboard()
            else:
                return 'Error: mode must be either "get" or "set".'
        except Exception:
            raise
