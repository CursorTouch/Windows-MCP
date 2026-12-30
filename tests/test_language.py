"""Tool descriptions and server instructions follow the Windows display language.

Each language has one JSON file of variants. A tag reads the variant that lists it,
else the file's "*" variant, and everything a variant leaves out comes from English.
Chinese has no "*" variant, so Simplified and Traditional never stand in for each
other. Unless a file says otherwise, the server shows exactly the English it
registers.
"""

import asyncio
import copy
import json
import re
from importlib import resources
from pathlib import Path

import pytest
from click.testing import CliRunner
from fastmcp import Client, FastMCP

from windows_mcp import __main__ as cli
from windows_mcp import language
from windows_mcp.infrastructure.config import (
    ControlConfig,
    ServerConfig,
    WindowsMCPConfig,
    load_config,
    write_config,
)
from windows_mcp.tools import register_all

ZH = {
    "language": "zh",
    "variants": [
        {
            "tags": ["zh-CN", "zh-SG"],
            "instructions": "简体说明",
            "tools": {"Click": {"description": "简体点击"}},
        },
        {
            "tags": ["zh-TW", "zh-HK", "zh-MO"],
            "instructions": "繁體說明",
            "tools": {"Click": {"description": "繁體點擊"}},
        },
    ],
}

ES = {
    "language": "es",
    "variants": [
        {
            "tags": ["*"],
            "instructions": "instrucciones",
            "tools": {
                "Click": {"description": "clic"},
                "Type": {"description": "escribir"},
            },
        },
        {"tags": ["es-MX"], "tools": {"Click": {"description": "clic MX"}}},
    ],
}

DE = {
    "language": "de",
    "variants": [{"tags": ["*"], "tools": {"Notification": {"params": {"title": "Titel"}}}}],
}


@pytest.fixture
def files(monkeypatch: pytest.MonkeyPatch) -> dict[str, dict]:
    """Language files added for a test; English stays the real en.json."""
    real = language._read
    extra: dict[str, dict] = {}
    monkeypatch.setattr(
        language, "_read", lambda lang: extra[lang] if lang in extra else real(lang)
    )
    return extra


def english() -> dict:
    return language._read("en")["variants"][0]


@pytest.mark.parametrize("tag", ["en", "en-US", "en-GB", "en-AU", "EN-in"])
def test_every_english_tag_changes_nothing(tag: str) -> None:
    assert language.text_for(tag) is None


def test_a_language_without_a_file_changes_nothing() -> None:
    assert not resources.files("windows_mcp.language").joinpath("it.json").is_file()

    assert language.text_for("it-IT") is None


@pytest.mark.parametrize(
    "tag",
    ["zh-CN", "zh-TW", "ja-JP", "ko-KR", "es-MX", "pt-BR", "pt-PT", "de-DE", "fr-CA", "ru-RU"],
)
def test_each_shipped_language_translates_every_tool(tag: str) -> None:
    text = language.text_for(tag)
    en = english()

    assert text.instructions != en["instructions"]
    for name, tool in en["tools"].items():
        assert text.descriptions[name] != tool["description"], name


@pytest.mark.parametrize(
    ("tag", "instructions", "click"),
    [
        ("zh-CN", "简体说明", "简体点击"),
        ("zh-SG", "简体说明", "简体点击"),
        ("zh-TW", "繁體說明", "繁體點擊"),
        ("zh-HK", "繁體說明", "繁體點擊"),
        ("ZH-hk", "繁體說明", "繁體點擊"),
    ],
)
def test_each_chinese_tag_reads_its_own_script(files, tag, instructions, click) -> None:
    files["zh"] = ZH

    text = language.text_for(tag)

    assert text.instructions == instructions
    assert text.descriptions["Click"] == click
    # Not translated in either variant: English, never the other script.
    assert text.descriptions["Type"] == english()["tools"]["Type"]["description"]


def test_an_unlisted_chinese_tag_gets_english_not_another_script(files) -> None:
    files["zh"] = ZH

    assert language.text_for("zh-XX") is None


def test_a_partial_variant_falls_back_to_star_then_english(files) -> None:
    files["es"] = ES

    mexico = language.text_for("es-MX")
    spain = language.text_for("es-ES")

    assert mexico.descriptions["Click"] == "clic MX"
    assert mexico.descriptions["Type"] == "escribir"
    assert mexico.descriptions["Scroll"] == english()["tools"]["Scroll"]["description"]
    assert mexico.instructions == "instrucciones"
    assert spain.descriptions["Click"] == "clic"


def test_parameter_descriptions_fall_back_one_by_one(files) -> None:
    files["de"] = DE

    text = language.text_for("de-DE")

    params = english()["tools"]["Notification"]["params"]
    assert text.params["Notification"] == {**params, "title": "Titel"}
    assert text.instructions == english()["instructions"]


def test_apply_changes_what_a_client_sees(files, preserve_snapshot_tools) -> None:
    files["zh"] = copy.deepcopy(ZH)
    files["zh"]["variants"][0]["tools"]["Notification"] = {"params": {"title": "标题"}}
    mcp = FastMCP("windows-mcp", instructions=cli.instructions)
    register_all(mcp, get_desktop=lambda: None, get_analytics=lambda: None)
    cli._apply_tool_filter(mcp, None, ["Type"])

    async def seen():
        await language.apply(mcp, language.text_for("zh-CN"))
        async with Client(mcp) as client:
            tools = {tool.name: tool for tool in await client.list_tools()}
            return client.instructions, tools

    instructions, tools = asyncio.run(seen())

    assert instructions == "简体说明"
    assert tools["Click"].description == "简体点击"
    assert tools["Scroll"].description == english()["tools"]["Scroll"]["description"]
    title = tools["Notification"].input_schema["properties"]["title"]
    assert title["description"] == "标题"
    assert "Type" not in tools  # removed by the tool filter, and skipped


def test_shipped_language_files_are_well_formed() -> None:
    en = english()["tools"]
    folder = resources.files("windows_mcp.language")
    names = [entry.name for entry in folder.iterdir() if entry.name.endswith(".json")]
    assert "en.json" in names
    for name in names:
        data = json.loads(folder.joinpath(name).read_text("utf-8"))
        code = name.removesuffix(".json")
        assert data["language"] == code, name
        seen: list[str] = []
        for variant in data["variants"]:
            for tag in variant["tags"]:
                assert tag == "*" or tag.lower().split("-")[0] == code, (name, tag)
            seen += [tag.lower() for tag in variant["tags"]]
            for tool, entry in variant.get("tools", {}).items():
                assert tool in en, (name, tool)
                assert set(entry.get("params", {})) <= set(en[tool].get("params", {})), (name, tool)
        assert len(seen) == len(set(seen)), f"{name}: a tag is listed in two variants"


def test_on_screen_prompts_are_english_until_translated() -> None:
    assert language.gui_text("en-US") == {}
    assert language.gui_text("it-IT") == {}

    prompts = language.gui_text("zh-CN")
    english = language._read("en")["variants"][0]["gui"]

    assert prompts["consent_allow"] != english["consent_allow"]
    # A placeholder holds a value the code fills in, so a translation keeps it.
    assert "{shortcut}" in prompts["hint"] and prompts["hint"] != english["hint"]


@pytest.mark.parametrize(
    "tag",
    ["zh-CN", "zh-TW", "ja-JP", "ko-KR", "es-MX", "pt-BR", "pt-PT", "de-DE", "fr-CA", "ru-RU"],
)
def test_each_shipped_language_translates_every_on_screen_prompt(tag: str) -> None:
    english = language._read("en")["variants"][0]["gui"]
    prompts = language.gui_text(tag)

    assert set(prompts) == set(english)
    for key, text in prompts.items():
        assert text != english[key], key
        # The code fills a placeholder in, so a translation keeps each one.
        for placeholder in re.findall(r"\{\w+\}", english[key]):
            assert placeholder in text, (key, placeholder)


def test_on_screen_prompts_follow_the_language_setting(monkeypatch) -> None:
    monkeypatch.setattr(language, "display_language", lambda: "zh-CN")
    monkeypatch.setattr(language, "_gui_tag", "")

    assert language.gui_tag() == "zh-CN"  # "" reads the display language

    language.set_gui_tag("auto")
    assert language.gui_tag() == "zh-CN"
    language.set_gui_tag("en")
    assert language.gui_tag() == "en"


def test_display_language_is_a_windows_tag() -> None:
    assert re.fullmatch(r"[a-z]{2,3}(-[A-Za-z0-9]+)*", language.display_language())


def test_display_language_falls_back_to_english(monkeypatch) -> None:
    monkeypatch.setattr(language.ctypes, "windll", None, raising=False)

    assert language.display_language() == "en"


def test_auto_reads_the_display_language(monkeypatch) -> None:
    monkeypatch.setattr(language, "display_language", lambda: "zh-TW")

    assert language.resolve("auto") == "zh-TW"
    assert language.resolve("AUTO") == "zh-TW"
    assert language.resolve("en") == "en"


def test_config_language(tmp_path: Path) -> None:
    # English until native speakers have reviewed the translations; "auto" opts in.
    assert ServerConfig().language == "en"
    path = tmp_path / "config.toml"
    path.write_text('[server]\nlanguage = "zh-CN"\n', encoding="utf-8")
    assert load_config(path).server.language == "zh-CN"

    out = tmp_path / "out.toml"
    write_config(WindowsMCPConfig(server=ServerConfig(language="zh-TW")), out)
    assert load_config(out).server.language == "zh-TW"
    write_config(WindowsMCPConfig(), out)
    assert "language" not in out.read_text(encoding="utf-8")
    write_config(WindowsMCPConfig(server=ServerConfig(language="auto")), out)
    assert load_config(out).server.language == "auto"


@pytest.mark.parametrize("value", ['"chinese please"', '"z"', "1", '""'])
def test_config_rejects_a_bad_language(tmp_path: Path, value: str) -> None:
    path = tmp_path / "config.toml"
    path.write_text(f"[server]\nlanguage = {value}\n", encoding="utf-8")

    with pytest.raises(ValueError, match="server.language"):
        load_config(path)


@pytest.fixture
def serve(monkeypatch, tmp_path):
    path = tmp_path / "config.toml"
    path.write_text('[server]\nlanguage = "zh-CN"\n', encoding="utf-8")
    captured: list[str] = []
    monkeypatch.setattr(cli, "_control_config", ControlConfig())
    monkeypatch.setattr(cli, "install_selfpipe_guard", lambda: None)
    monkeypatch.setattr(cli.asyncio, "set_event_loop_policy", lambda _: None)
    monkeypatch.setattr(cli.text_language, "display_language", lambda: "ja-JP")
    monkeypatch.setattr(cli, "_run_server", lambda **kw: captured.append(kw["language"]))

    def run(args=(), env=None, config=True):
        result = CliRunner().invoke(
            cli.main,
            ["serve", *(["--config", str(path)] if config else []), *args],
            env={"WINDOWS_MCP_LANGUAGE": None, **(env or {})},
        )
        return result, captured

    return run


@pytest.mark.parametrize(
    ("args", "env", "config", "expected"),
    [
        ([], {}, False, "en"),  # default: English, whatever the display language
        # The extension passes its empty default; with no config.toml that is English too.
        ([], {"WINDOWS_MCP_LANGUAGE": ""}, False, "en"),
        # "auto" opts in to the Windows display language.
        ([], {"WINDOWS_MCP_LANGUAGE": "auto"}, False, "ja-JP"),
        (["--language", "auto"], {}, False, "ja-JP"),
        ([], {}, True, "zh-CN"),  # config file
        ([], {"WINDOWS_MCP_LANGUAGE": "zh-TW"}, True, "zh-TW"),  # env over config
        # The extension passes its empty default; that must not hide config.toml.
        ([], {"WINDOWS_MCP_LANGUAGE": ""}, True, "zh-CN"),
        (["--language", "en"], {"WINDOWS_MCP_LANGUAGE": "zh-TW"}, True, "en"),  # CLI over env
        (["--language", "auto"], {}, True, "ja-JP"),
    ],
)
def test_language_precedence(serve, monkeypatch, tmp_path, args, env, config, expected) -> None:
    if not config:
        monkeypatch.setattr(cli, "discover_config_path", lambda explicit: None)

    result, captured = serve(args, env, config)

    assert result.exit_code == 0, result.output
    assert captured == [expected]


def test_cli_rejects_a_bad_language(serve) -> None:
    result, captured = serve(["--language", "chinese please"])

    assert result.exit_code != 0
    assert "server.language" in result.output
    assert captured == []
