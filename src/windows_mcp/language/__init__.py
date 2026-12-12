"""Text the server shows the model: its instructions and each tool's description.

One JSON file per language, named by the language part of the Windows display
language tag (``en.json``, ``zh.json``). A file holds ``variants``; each lists the
tags it serves and the text for them::

    {"language": "zh", "variants": [
        {"tags": ["zh-CN", "zh-SG"], "instructions": "...", "tools": {...}},
        {"tags": ["zh-TW", "zh-HK", "zh-MO"], "instructions": "...", "tools": {...}}]}

``"*"`` serves every tag of the language that no variant lists, so ``en.json``
needs only ``["*"]`` for en-US, en-GB and the rest. A tag takes the variant that
lists it, else the ``"*"`` variant; a file without ``"*"`` (Chinese, whose
variants are different scripts) sends unlisted tags straight to English, so one
script never stands in for another.

A variant may be partial. Text it leaves out comes from the ``"*"`` variant of
the same file, then from ``en.json``, which holds the English text the code
registers. ``tools`` maps a tool name to ``{"description": ..., "params":
{parameter: description}}``.
"""

import ctypes
import json
import logging
from dataclasses import dataclass, field
from importlib import resources

logger = logging.getLogger(__name__)

ENGLISH = "en"
AUTO = "auto"
# LOCALE_NAME_MAX_LENGTH in WinNls.h.
_LOCALE_NAME_MAX_LENGTH = 85


def display_language() -> str:
    """Return the Windows display language as a tag such as ``zh-CN``.

    GetUserDefaultUILanguage is the language Windows shows its own UI in for this
    user, so window titles, buttons and Start menu names are in it. Falls back to
    ``en`` when it cannot be read.
    """
    try:
        kernel32 = ctypes.windll.kernel32
        lang_id = kernel32.GetUserDefaultUILanguage()
        buffer = ctypes.create_unicode_buffer(_LOCALE_NAME_MAX_LENGTH)
        if kernel32.LCIDToLocaleName(lang_id, buffer, _LOCALE_NAME_MAX_LENGTH, 0):
            return buffer.value
    except (AttributeError, OSError):
        logger.debug("Could not read the Windows display language", exc_info=True)
    return ENGLISH


def resolve(setting: str) -> str:
    """Turn the ``language`` setting into a tag: ``auto`` reads the display language."""
    return display_language() if setting.lower() == AUTO else setting


@dataclass(frozen=True)
class Text:
    """The text for one language tag, complete: English fills every gap."""

    tag: str
    instructions: str
    descriptions: dict[str, str] = field(default_factory=dict)
    params: dict[str, dict[str, str]] = field(default_factory=dict)


# The tag the on-screen prompts are shown in; "" reads the display language.
_gui_tag = ""


def set_gui_tag(tag: str) -> None:
    """Choose the language of the on-screen prompts; ``auto`` reads the display language."""
    global _gui_tag
    _gui_tag = resolve(tag)


def gui_tag() -> str:
    """The tag the on-screen prompts are shown in."""
    return _gui_tag or display_language()


def gui_text(tag: str) -> dict[str, str]:
    """The prompt text a translation supplies for a tag, by key.

    The code registers each prompt in English, so a missing key or language
    returns nothing and the caller keeps its English text.
    """
    language = tag.split("-")[0].lower()
    data = _read(language) if language != ENGLISH else None
    if not data:
        return {}
    found: dict[str, str] = {}
    # A tag's own variant wins over ``"*"``, so merge the general one first.
    for variant in reversed(_variants_for(data, tag)):
        for key, value in variant.get("gui", {}).items():
            if isinstance(value, str) and value:
                found[key] = value
    return found


def _read(language: str) -> dict | None:
    """Load ``<language>.json`` from this package, or None when there is none."""
    path = resources.files(__name__).joinpath(f"{language}.json")
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _variants_for(data: dict, tag: str) -> list[dict]:
    """The variants a tag reads, most specific first: its own, then ``"*"``."""
    exact = star = None
    for variant in data.get("variants", []):
        tags = [t.lower() for t in variant.get("tags", [])]
        if tag.lower() in tags:
            exact = variant
        if "*" in tags:
            star = variant
    chosen = [exact, star] if exact is not star else [exact]
    return [variant for variant in chosen if variant is not None]


def text_for(tag: str) -> Text | None:
    """Return the text for a tag, or None when it is plain English.

    None means nothing differs from what the code registers, so there is nothing
    to apply.
    """
    english = _variants_for(_read(ENGLISH), "*")[0]
    language = tag.split("-")[0].lower()
    data = _read(language) if language != ENGLISH else None
    layers = _variants_for(data, tag) if data else []
    if not layers:
        return None
    layers.append(english)

    def first(*path: str) -> str:
        for layer in layers:
            value = layer
            for key in path:
                value = value.get(key) if isinstance(value, dict) else None
            if isinstance(value, str) and value:
                return value
        raise KeyError("/".join(path))  # en.json holds every entry

    descriptions: dict[str, str] = {}
    params: dict[str, dict[str, str]] = {}
    for name, tool in english["tools"].items():
        descriptions[name] = first("tools", name, "description")
        params[name] = {
            param: first("tools", name, "params", param) for param in tool.get("params", {})
        }
    return Text(
        tag=tag, instructions=first("instructions"), descriptions=descriptions, params=params
    )


async def apply(mcp, text: Text) -> None:
    """Show the model ``text``: the server instructions and every registered tool.

    Tools removed by the tool filter are not registered, so they are skipped.
    """
    mcp.instructions = text.instructions
    for tool in await mcp.list_tools():
        if tool.name not in text.descriptions:
            continue
        tool.description = text.descriptions[tool.name]
        properties = tool.parameters.get("properties", {})
        for param, description in text.params[tool.name].items():
            if param in properties:
                properties[param]["description"] = description
    logger.info("Tool text language: %s", text.tag)
