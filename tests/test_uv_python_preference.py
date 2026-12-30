"""Regression tests ensuring uv only resolves uv-managed Python interpreters.

Pinning an exact version in `.python-version` is not sufficient on its own:
if a system or Microsoft Store Python matches the pinned version and uv has no
managed copy installed yet, uv's default `python-preference = "managed"` falls
back to that system interpreter. When Microsoft Store later patch-updates it,
the extension `.venv` breaks (#345).

Setting `[tool.uv] python-preference = "only-managed"` in `pyproject.toml`
prevents uv from ever selecting a system/Store Python for the project.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
PYPROJECT_PATH = REPO_ROOT / "pyproject.toml"


def _uv_config() -> dict:
    data = tomllib.loads(PYPROJECT_PATH.read_text(encoding="utf-8"))
    return data.get("tool", {}).get("uv", {})


def _uv_env_without_managed_pythons(
    empty_managed_dir: Path, system_python_dir: Path
) -> dict[str, str]:
    """Build an env where a matching Python exists on PATH, but no uv-managed Python exists."""
    env = {
        k: v
        for k, v in os.environ.items()
        if k
        not in {
            "VIRTUAL_ENV",
            "UV_PYTHON",
            "UV_PYTHON_PREFERENCE",
            "UV_MANAGED_PYTHON",
            "UV_NO_MANAGED_PYTHON",
            "UV_PROJECT_ENVIRONMENT",
        }
    }
    env["UV_PYTHON_INSTALL_DIR"] = str(empty_managed_dir)
    env["PATH"] = os.pathsep.join(filter(None, [str(system_python_dir), env.get("PATH", "")]))
    return env


def test_pyproject_enforces_only_managed_python() -> None:
    """pyproject.toml must configure uv to use only managed Python interpreters."""
    assert _uv_config().get("python-preference") == "only-managed"


def test_uv_refuses_matching_system_python_with_project_preference(tmp_path: Path) -> None:
    """With the repo's [tool.uv] preference, uv must not fall back to a matching PATH Python."""
    uv = shutil.which("uv")
    if uv is None:
        pytest.skip("uv is not installed")

    base_exe = Path(getattr(sys, "_base_executable", sys.executable)).resolve()
    version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"

    empty_managed = tmp_path / "managed"
    empty_managed.mkdir()
    env = _uv_env_without_managed_pythons(empty_managed, base_exe.parent)

    project = tmp_path / "project"
    project.mkdir()
    (project / ".python-version").write_text(f"{version}\n", encoding="utf-8")

    # Sanity check: without python-preference, uv falls back to the PATH Python
    # matching .python-version — reproducing the bug in #345.
    (project / "pyproject.toml").write_text(
        '[project]\nname = "probe"\nversion = "0.1.0"\n',
        encoding="utf-8",
    )
    baseline = subprocess.run(
        [uv, "python", "find", "--no-python-downloads"],
        cwd=project,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert baseline.returncode == 0, (
        f"expected baseline uv to find PATH Python {version}: {baseline.stderr}"
    )

    # Apply the repo's [tool.uv] python-preference setting and verify uv refuses
    # the matching PATH Python when no managed installation exists.
    preference = _uv_config().get("python-preference")
    uv_section = f'\n[tool.uv]\npython-preference = "{preference}"\n' if preference else ""
    (project / "pyproject.toml").write_text(
        f'[project]\nname = "probe"\nversion = "0.1.0"\n{uv_section}',
        encoding="utf-8",
    )
    enforced = subprocess.run(
        [uv, "python", "find", "--no-python-downloads"],
        cwd=project,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert enforced.returncode != 0, (
        f"uv unexpectedly selected a non-managed interpreter: {enforced.stdout.strip()}"
    )
