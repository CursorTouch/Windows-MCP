"""ReadText tool — recognize on-screen text with the Windows OCR engine."""

from __future__ import annotations

import asyncio
import logging

from fastmcp import Context
from fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations
from thefuzz import process as fuzzy_process

import windows_mcp.uia as uia
from windows_mcp.desktop.utils import as_bool
from windows_mcp.infrastructure import run_uia_affine, with_analytics
from windows_mcp.ocr.service import OcrError, format_result, recognize
from windows_mcp.tools._snapshot_helpers import _as_region

logger = logging.getLogger(__name__)


def _find_window(desktop, window_name: str):
    """Fuzzy-match *window_name* against the open windows, newest list first."""
    windows, _ = desktop.get_windows()
    by_name: dict[str, object] = {}
    for window in windows or []:
        by_name.setdefault(window.name or "", window)
    match = fuzzy_process.extractOne(window_name, list(by_name), score_cutoff=60)
    if match is None:
        names = ", ".join(sorted(name for name in by_name if name)[:8]) or "none"
        raise ValueError(
            f"No open window matched '{window_name}'. Open windows: {names}. "
            "Omit window_name to read the whole screen."
        )
    return by_name[match[0]]


def _capture(desktop, window_name: str | None, region: list[int] | None):
    """Resolve the area, capture it, and say what was captured. Runs on the UIA worker."""
    rect = desktop.parse_region_selection(region) if region is not None else None
    source = "the whole screen"
    if rect is not None:
        source = f"region {place(rect)}"
    elif window_name:
        window = _find_window(desktop, window_name)
        box = window.bounding_box
        if box.width <= 0 or box.height <= 0:
            raise ValueError(
                f"Window '{window.name}' is minimized or has no visible area; restore it first."
            )
        rect = uia.Rect(box.left, box.top, box.right, box.bottom)
        source = f"window '{window.name}'"
        # Capture is screen pixels, so a window behind another one is only partly
        # readable. Say so rather than presenting the pixels above it as its text.
        foreground = getattr(desktop, "get_foreground_window", None)
        if foreground is not None:
            try:
                active = foreground()
            except Exception:
                active = None
            handle = getattr(active, "NativeWindowHandle", None)
            if handle is not None and handle != getattr(window, "handle", None):
                source += " (not the foreground window: occluded parts are not visible)"
    image = desktop.get_screenshot(capture_rect=rect)
    if rect is not None:
        origin = (int(rect.left), int(rect.top))
    else:
        screen = desktop.get_screen_box()
        origin = (int(screen.left), int(screen.top))
    return image, origin, source


def place(rect) -> str:
    return f"[{int(rect.left)}, {int(rect.top)}, {int(rect.right)}, {int(rect.bottom)}]"


def register(mcp, *, get_desktop, get_analytics):
    @mcp.tool(
        name="ReadText",
        description="Read on-screen text with the Windows OCR engine: canvas, terminal, video and image content that accessibility trees cannot see. Reads the whole screen unless a window or pixel region is given. Returns text, optionally with per-line and per-word screen coordinates for clicking. Needs the ocr extra and an OCR language pack.",
        annotations=ToolAnnotations(
            title="ReadText",
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "ReadText-Tool")
    async def read_text_tool(
        window_name: str | None = None,
        region: list[int] | str | None = None,
        language: str = "",
        include_boxes: bool | str = False,
        max_chars: int = 4000,
        ctx: Context = None,
    ) -> str:
        desktop = get_desktop()
        include_boxes = as_bool(include_boxes, "include_boxes")
        try:
            limit = int(max_chars)
        except (TypeError, ValueError) as exc:
            raise ToolError("max_chars must be an integer") from exc
        limit = max(200, min(40_000, limit))

        try:
            image, origin, source = await run_uia_affine(
                _capture, desktop, window_name, _as_region(region)
            )
        except ValueError as exc:
            raise ToolError(str(exc)) from exc
        except Exception as exc:
            logger.warning("ReadText could not capture the screen", exc_info=True)
            raise ToolError(f"ReadText could not capture the screen: {exc}") from exc

        # OCR blocks for a few hundred milliseconds; keep the event loop free.
        try:
            result = await asyncio.to_thread(recognize, image, language)
        except OcrError as exc:
            raise ToolError(str(exc)) from exc

        return format_result(
            result,
            source=source,
            origin=origin,
            include_boxes=include_boxes,
            max_chars=limit,
        )
