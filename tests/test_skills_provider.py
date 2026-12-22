"""The shipped skill is valid, listed over SEP-2640 and served byte-for-byte."""

from pathlib import Path

import pytest
from fastmcp import Client, FastMCP
from fastmcp.skills.provider import SkillsDirectoryProvider

SKILLS_DIR = Path(__file__).resolve().parents[1] / "src" / "windows_mcp" / "skills"
SKILL_NAME = "windows-desktop-control"
SKILL_URI = f"skill://{SKILL_NAME}/SKILL.md"
REFERENCE_URI = f"skill://{SKILL_NAME}/references/tool-map.md"


@pytest.fixture
def server() -> FastMCP:
    mcp = FastMCP(name="skills-test")
    mcp.add_provider(SkillsDirectoryProvider(SKILLS_DIR))
    return mcp


async def test_the_shipped_skill_folders_are_valid() -> None:
    """Construction scans the folders and raises ValueError if one is malformed."""
    provider = SkillsDirectoryProvider(SKILLS_DIR)
    catalog = await provider.load_skills()
    assert set(catalog) == {SKILL_NAME}


def test_the_skill_frontmatter_names_match_their_folders() -> None:
    for skill_md in SKILLS_DIR.glob("*/SKILL.md"):
        text = skill_md.read_text(encoding="utf-8")
        assert text.startswith("---\n"), skill_md
        frontmatter = text.split("---", 2)[1]
        fields = dict(
            line.split(":", 1) for line in frontmatter.splitlines() if ":" in line
        )
        assert fields["name"].strip() == skill_md.parent.name
        assert fields["description"].strip()


async def test_the_skill_is_listed(server: FastMCP) -> None:
    async with Client(server) as client:
        resources = await client.list_resources()
    assert SKILL_URI in {str(resource.uri) for resource in resources}


async def test_reads_return_the_shipped_bytes(server: FastMCP) -> None:
    """The client verifies digests, so served bytes must equal the file bytes."""
    async with Client(server) as client:
        for uri, relative in (
            (SKILL_URI, "SKILL.md"),
            (REFERENCE_URI, "references/tool-map.md"),
        ):
            contents = await client.read_resource(uri)
            served = "".join(getattr(item, "text", "") for item in contents)
            expected = (SKILLS_DIR / SKILL_NAME / relative).read_bytes().decode("utf-8")
            assert served == expected, uri
