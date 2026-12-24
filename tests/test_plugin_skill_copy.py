"""The plugin ships a copy of the skill the server serves; the two must not drift."""

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SERVED = REPO_ROOT / "src/windows_mcp/skills/windows-desktop-control"
PLUGIN = REPO_ROOT / "plugins/windows-mcp/skills/windows-desktop-control"


def _files(root: Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): path.read_text(encoding="utf-8")
        for path in root.rglob("*")
        if path.is_file()
    }


def test_plugin_skill_matches_served_skill():
    if not SERVED.is_dir():
        pytest.skip("the served skill is not in this tree yet (#713)")
    assert _files(PLUGIN) == _files(SERVED)
