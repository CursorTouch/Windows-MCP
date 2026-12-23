"""Every locked package that has a wheel for x64 Windows needs one for ARM64 too.

The desktop extension and `uv sync --frozen` install exactly what uv.lock names. Without
an ARM64 wheel, uv compiles the package on the user's PC. For cryptography that takes
Rust, a C compiler and OpenSSL, so the server didn't start there (#711). Nothing on x64
shows that an update has lost such a wheel.
"""

import tomllib
from pathlib import Path

from packaging.tags import compatible_tags, cpython_tags
from packaging.utils import parse_wheel_filename

LOCK = Path(__file__).resolve().parent.parent / "uv.lock"


def _has_wheel(package: dict, platform: str) -> bool:
    """Return whether Python 3.14 can install the package from a wheel on this platform."""
    supported = {
        *cpython_tags((3, 14), abis=["cp314"], platforms=[platform]),
        *compatible_tags((3, 14), interpreter="cp314", platforms=[platform]),
    }
    return any(
        supported & parse_wheel_filename(wheel["url"].rsplit("/", 1)[-1])[3]
        for wheel in package.get("wheels", [])
    )


def test_windows_arm64_needs_no_compiler():
    packages = tomllib.loads(LOCK.read_text(encoding="utf-8"))["package"]
    missing = [
        f"{package['name']} {package['version']}"
        for package in packages
        if _has_wheel(package, "win_amd64") and not _has_wheel(package, "win_arm64")
    ]
    # dxcam's ARM64 build has no compiled part.
    assert [name for name in missing if not name.startswith("dxcam ")] == []
