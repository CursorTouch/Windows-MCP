"""language/en.json must hold exactly the English text the server registers.

The tool descriptions and server instructions are still written in the code; en.json
is the copy translations are made from. If either side changes alone, this fails, so
the two cannot drift apart.
"""

import inspect
import json
import typing
from collections.abc import Callable
from importlib import resources

from pydantic.fields import FieldInfo

from windows_mcp import __main__ as wm
from windows_mcp.tools import register_all


class FakeMCP:
    def __init__(self) -> None:
        self.tools: dict[str, tuple[str, Callable]] = {}

    def tool(self, *, name: str, description: str, **kwargs: object) -> Callable:
        def decorator(func: Callable) -> Callable:
            self.tools[name] = (description, func)
            return func

        return decorator


def _load_en() -> dict:
    # Read it the way the installed package would, so a file left out of the
    # wheel's package data fails here too.
    text = resources.files("windows_mcp.language").joinpath("en.json").read_text("utf-8")
    data = json.loads(text)
    assert data["language"] == "en"
    # English is one variant that serves every English tag.
    assert [variant["tags"] for variant in data["variants"]] == [["*"]]
    return data["variants"][0]


def _param_descriptions(func: Callable) -> dict[str, str]:
    found = {}
    for name, param in inspect.signature(func).parameters.items():
        for extra in typing.get_args(param.annotation)[1:]:
            if isinstance(extra, FieldInfo) and extra.description:
                found[name] = extra.description
    return found


def test_en_json_matches_the_on_screen_prompts() -> None:
    # The prompts are also written in the code, so a change to one side alone
    # would leave the copy translations come from describing the old text.
    from windows_mcp.desktop import control_consent, control_overlay_art

    prompts = _load_en()["gui"]
    notice = control_overlay_art._NOTICE_DEFAULTS

    assert prompts["title"] == notice["title"]
    assert prompts["mouse_hint"] == notice["mouse_hint"]
    # The notice holds the shortcut in a placeholder the code fills in.
    assert prompts["hint"].replace("{shortcut}", notice["shortcut"]) == notice["hint"].replace(
        "{shortcut}", notice["shortcut"]
    )
    for key, value in control_consent._TEXT.items():
        assert prompts[key] == value, key


def test_the_run_server_sets_the_prompt_language(monkeypatch) -> None:
    # The prompts read the tag set here, so dropping this call would leave them
    # in English on a translated desktop without failing any other test.
    import windows_mcp.language as text_language

    class FakeServer:
        def run(self, **kwargs: object) -> None:
            pass

    monkeypatch.setattr(wm, "_build_mcp", FakeServer)
    monkeypatch.setattr(wm.asyncio, "run", lambda coroutine: coroutine.close())
    monkeypatch.setattr(text_language, "apply", typing_async_noop)

    wm._run_server(transport="stdio", host="", port=0, language="zh-TW")

    assert text_language.gui_tag() == "zh-TW"


async def typing_async_noop(*args: object, **kwargs: object) -> None:
    return None


def test_en_json_matches_the_registered_tools(preserve_snapshot_tools) -> None:
    mcp = FakeMCP()
    register_all(mcp, get_desktop=lambda: None, get_analytics=lambda: None)
    en = _load_en()["tools"]

    assert sorted(en) == sorted(mcp.tools)
    for name, (description, func) in mcp.tools.items():
        assert en[name]["description"] == description, name
        assert en[name].get("params", {}) == _param_descriptions(func), name


def test_en_json_matches_the_server_instructions() -> None:
    assert _load_en()["instructions"] == wm.instructions
