"""Read on-screen text with the Windows OCR engine (``Windows.Media.Ocr``).

Used by Snapshot's ``ocr`` option. Accessibility trees expose text only for
controls that implement a text pattern; canvas, terminal, video and image
content has none of it, so the pixels are the only source. The Windows OCR
engine ships with Windows 10/11 and runs locally; the Python bindings are the
``ocr`` extra because they are only needed here.
"""

from __future__ import annotations

import asyncio
import io
import logging
import threading
from dataclasses import dataclass

from PIL import Image

logger = logging.getLogger(__name__)

#: What to tell a caller who asks for OCR but lacks the bindings.
INSTALL_HINT = (
    "OCR needs the optional extra: run 'uv sync --extra ocr', "
    "'pip install \"windows-mcp[ocr]\"', or "
    "'uvx --from \"windows-mcp[ocr]\" windows-mcp', and restart the server."
)

#: Windows downloads an OCR model per installed display language.
LANGUAGE_HINT = (
    "Add the language under Settings > Time & language > Language & region, "
    "then Language options > Optional features > Optical character recognition."
)


#: Upper bound for one OCR call so a stalled WinRT operation cannot hang the tool.
OCR_TIMEOUT_SECONDS = 30.0


class OcrError(RuntimeError):
    """OCR could not run: missing bindings, missing language pack, or engine failure."""


@dataclass(frozen=True)
class OcrWord:
    text: str
    left: int
    top: int
    width: int
    height: int


@dataclass(frozen=True)
class OcrLine:
    text: str
    left: int
    top: int
    width: int
    height: int
    words: tuple[OcrWord, ...] = ()


@dataclass(frozen=True)
class OcrResult:
    lines: tuple[OcrLine, ...]
    language: str

    @property
    def text(self) -> str:
        return "\n".join(line.text for line in self.lines)


def _imports():
    """Import the Windows Runtime bindings, naming the install step when absent.

    Kept in one place so the rest of the module can be imported (and tested)
    without the extra installed.
    """
    try:
        from winrt.windows.globalization import Language
        from winrt.windows.graphics.imaging import BitmapDecoder
        from winrt.windows.media.ocr import OcrEngine
        from winrt.windows.storage.streams import DataWriter, InMemoryRandomAccessStream
    except ImportError as exc:  # pragma: no cover - depends on the install
        raise OcrError(INSTALL_HINT) from exc
    return Language, BitmapDecoder, OcrEngine, DataWriter, InMemoryRandomAccessStream


def available_languages() -> list[str]:
    """Return the BCP-47 tags of the OCR models installed on this machine."""
    _, _, OcrEngine, _, _ = _imports()
    try:
        return sorted(
            language.language_tag for language in OcrEngine.available_recognizer_languages
        )
    except Exception:  # pragma: no cover - defensive: a broken WinRT install
        logger.warning("Could not enumerate the Windows OCR languages", exc_info=True)
        return []


def _no_engine_error(requested: str) -> OcrError:
    installed = ", ".join(available_languages()) or "none"
    if requested:
        return OcrError(
            f"Windows has no OCR model for '{requested}'. Installed: {installed}. {LANGUAGE_HINT}"
        )
    return OcrError(f"No Windows OCR language is installed. {LANGUAGE_HINT}")


def _create_engine(language: str, OcrEngine, Language):
    """Pick an OCR engine for *language*, or for the user's profile languages."""
    if language:
        try:
            language_tag = Language(language)
        except Exception as exc:
            raise OcrError(f"'{language}' is not a valid BCP-47 language tag: {exc}") from exc
        if not OcrEngine.is_language_supported(language_tag):
            raise _no_engine_error(language)
        engine = OcrEngine.try_create_from_language(language_tag)
    else:
        engine = OcrEngine.try_create_from_user_profile_languages()
    if engine is None:
        raise _no_engine_error(language)
    return engine


def _box(rect, scale: float) -> tuple[int, int, int, int]:
    """Turn a WinRT rect into integer pixels, undoing a downscale of the capture."""
    return (
        round(rect.x / scale),
        round(rect.y / scale),
        round(rect.width / scale),
        round(rect.height / scale),
    )


def _line_of(text: str, words: tuple[OcrWord, ...]) -> OcrLine:
    if not words:
        return OcrLine(text=text, left=0, top=0, width=0, height=0)
    left = min(word.left for word in words)
    top = min(word.top for word in words)
    right = max(word.left + word.width for word in words)
    bottom = max(word.top + word.height for word in words)
    return OcrLine(
        text=text, left=left, top=top, width=right - left, height=bottom - top, words=words
    )


async def _recognize_async(image: Image.Image, language: str) -> OcrResult:
    Language, BitmapDecoder, OcrEngine, DataWriter, InMemoryRandomAccessStream = _imports()
    engine = _create_engine(language, OcrEngine, Language)

    # The engine refuses images larger than max_image_dimension (10000 px), which a
    # wide multi-monitor desktop can exceed. Scale down and undo it on the boxes.
    scale = 1.0
    max_dimension = int(OcrEngine.max_image_dimension or 10000)
    longest = max(image.size)
    if longest > max_dimension:
        scale = max_dimension / longest
        image = image.resize(
            (max(1, int(image.width * scale)), max(1, int(image.height * scale))),
            Image.Resampling.LANCZOS,
        )
        logger.debug("OCR image scaled by %.3f to fit %d px", scale, max_dimension)

    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, format="PNG")

    stream = InMemoryRandomAccessStream()
    writer = DataWriter(stream)
    writer.write_bytes(buffer.getvalue())
    await writer.store_async()
    await writer.flush_async()
    stream.seek(0)

    decoder = await BitmapDecoder.create_async(stream)
    bitmap = await decoder.get_software_bitmap_async()
    recognized = await engine.recognize_async(bitmap)

    lines = []
    for line in recognized.lines:
        words = tuple(OcrWord(word.text, *_box(word.bounding_rect, scale)) for word in line.words)
        lines.append(_line_of(line.text, words))
    return OcrResult(
        lines=tuple(lines),
        language=getattr(engine.recognizer_language, "language_tag", language or ""),
    )


def _recognize_on_worker(image: Image.Image, language: str) -> OcrResult:
    """Do the Windows Runtime work on a thread whose apartment can complete it."""
    return asyncio.run(_recognize_async(image, language))


def recognize(
    image: Image.Image, language: str = "", timeout: float = OCR_TIMEOUT_SECONDS
) -> OcrResult:
    """OCR *image*, blocking, from any thread.

    The work always runs on a dedicated thread. Awaiting a WinRT operation needs
    the calling apartment to be MTA: the server's UI Automation thread is STA and
    its startup thread ends up neutral, and on either one the async completion is
    never delivered, so ``asyncio.run`` waits forever. A fresh thread is
    initialized as MTA by the runtime, which is also why the standalone probes
    worked while the server's threads did not.
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        pass
    else:  # pragma: no cover - the tool hops off the loop before calling
        raise OcrError("recognize() must not run on the event loop")

    outcome: dict[str, object] = {}

    def run() -> None:
        try:
            outcome["result"] = _recognize_on_worker(image, language)
        except BaseException as exc:  # noqa: BLE001 - re-raised on the caller
            outcome["error"] = exc

    worker = threading.Thread(target=run, name="windows-ocr", daemon=True)
    worker.start()
    worker.join(timeout)
    if worker.is_alive():
        raise OcrError(f"Windows OCR did not finish within {timeout:g} seconds")

    error = outcome.get("error")
    if isinstance(error, OcrError):
        raise error
    if isinstance(error, BaseException):
        raise OcrError(f"Windows OCR failed: {error}") from error
    return outcome["result"]  # type: ignore[return-value]


def _truncate(body: str, max_chars: int) -> tuple[str, int]:
    """Cut *body* at a line boundary, returning the text and what was dropped."""
    if len(body) <= max_chars:
        return body, 0
    kept = body[:max_chars]
    cut = kept.rfind("\n")
    if cut > 0:
        kept = kept[:cut]
    return kept, len(body) - len(kept)


def format_result(
    result: OcrResult,
    *,
    source: str,
    origin: tuple[int, int] = (0, 0),
    include_boxes: bool = False,
    max_chars: int = 20_000,
) -> str:
    """Render an OCR result for a model: text, then boxes when asked for."""
    header = (
        f"OCR text (language {result.language or 'unknown'}, {len(result.lines)} lines, {source})"
    )
    if not result.lines:
        return f"{header}: no text recognized."

    if include_boxes:
        offset_x, offset_y = origin
        rows = []
        for line in result.lines:
            rows.append(
                f"[{line.left + offset_x},{line.top + offset_y} "
                f"{line.width}x{line.height}] {line.text}"
            )
            for word in line.words:
                rows.append(
                    f"    [{word.left + offset_x},{word.top + offset_y} "
                    f"{word.width}x{word.height}] {word.text}"
                )
        body = "\n".join(rows)
        note = "coordinates are absolute screen pixels"
    else:
        body = result.text
        note = "set ocr_boxes=True for coordinates"
    body, dropped = _truncate(body, max_chars)
    if dropped:
        note = f"truncated {dropped} characters; use a smaller region to see the rest; {note}"
    return f"{header}\n{body}\n({note})"
