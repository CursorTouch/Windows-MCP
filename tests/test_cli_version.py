"""`windows-mcp --version` prints the installed package version (issue #925)."""

from importlib.metadata import version

from click.testing import CliRunner

from windows_mcp.__main__ import main


def test_version_option_prints_the_installed_version():
    result = CliRunner().invoke(main, ["--version"])

    assert result.exit_code == 0
    assert result.output.strip() == f"windows-mcp, version {version('windows-mcp')}"


def test_group_help_lists_the_version_option():
    result = CliRunner().invoke(main, ["--help"])

    assert result.exit_code == 0
    assert "--version" in result.output
