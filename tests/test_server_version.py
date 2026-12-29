"""The server reports the windows-mcp package version, not FastMCP's."""

from importlib.metadata import version as installed_version

import windows_mcp.__main__ as cli


def test_server_version_is_the_installed_package_version():
    assert cli._server_version() == installed_version("windows-mcp")


def test_clients_get_the_package_version():
    assert cli._build_mcp().version == installed_version("windows-mcp")


def test_server_version_is_none_when_the_package_is_missing(monkeypatch):
    def missing(_name):
        raise cli.PackageNotFoundError("windows-mcp")

    monkeypatch.setattr(cli, "package_version", missing)
    assert cli._server_version() is None


def test_clients_get_the_package_version():
    assert cli._build_mcp().version == installed_version("windows-mcp")
