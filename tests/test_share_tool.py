"""Share: URL and drive normalisation, formatting, validation and dispatch.

Unit tests replace the netapi32/mpr layer; the live tests use the real spooler
shares and skip when they cannot create one.
"""

from __future__ import annotations

import asyncio
import os
import string

import pytest
from fastmcp.exceptions import ToolError

from windows_mcp.share import api, service
from windows_mcp.share.api import MappingInfo, ShareError, ShareInfo
from windows_mcp.tools import share as share_tool


def _share(
    name: str = "C$",
    *,
    path: str = "C:\\",
    kind: str = "special, disk",
    remark: str = "Default share",
    current: int = 0,
    maximum: int = 0,
) -> ShareInfo:
    return ShareInfo(
        name=name,
        path=path,
        remark=remark,
        kind=kind,
        current_uses=current,
        max_uses=maximum,
    )


def _patch(monkeypatch, *, shares=None, mappings=None):
    monkeypatch.setattr(service.api, "list_shares", lambda server="": list(shares or []))
    monkeypatch.setattr(service.api, "list_mappings", lambda: list(mappings or []))


class TestToUnc:
    @pytest.mark.parametrize(
        ("url", "expected"),
        [
            ("http://host/dav", r"\\host@80\DavWWWRoot\dav"),
            ("http://host:8098/", r"\\host@8098\DavWWWRoot"),
            ("https://host/share/a", r"\\host@SSL\DavWWWRoot\share\a"),
            ("https://host:8443/x", r"\\host@SSL@8443\DavWWWRoot\x"),
            ("https://host/share/", r"\\host@SSL\DavWWWRoot\share"),
        ],
    )
    def test_webdav_urls_become_the_redirector_unc(self, url, expected):
        assert service.to_unc(url) == expected

    def test_unc_passes_through(self):
        assert service.to_unc(r"\\server\share") == r"\\server\share"

    def test_a_url_without_a_host_is_rejected(self):
        with pytest.raises(ValueError):
            service.to_unc("http:///nohost")


class TestNormalizeDrive:
    @pytest.mark.parametrize(
        ("raw", "expected"), [("x", "X:"), ("X:", "X:"), (" y ", "Y:"), ("", "")]
    )
    def test_drive_letters_are_normalised(self, raw, expected):
        assert service.normalize_drive(raw) == expected

    @pytest.mark.parametrize("raw", ["XY", "1", "X:\\"])
    def test_bad_drive_letters_are_rejected(self, raw):
        with pytest.raises(ValueError):
            service.normalize_drive(raw)


class TestKind:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            (0, "disk"),
            (1, "print"),
            (3, "ipc"),
            (0x80000000, "special, disk"),
            (0x80000001, "special, print"),
        ],
    )
    def test_share_types_are_named(self, raw, expected):
        assert api._kind(raw) == expected


class TestListAndInfo:
    def test_rows_show_path_kind_and_uses(self, monkeypatch):
        _patch(monkeypatch, shares=[_share(), _share("docs", path="D:\\docs", current=2, maximum=5)])

        lines = service.run_list().splitlines()

        assert lines[0] == "2 shares"
        assert lines[1] == "C$ | C:\\ | special, disk | Default share | 0/-"
        assert lines[2] == "docs | D:\\docs | special, disk | Default share | 2/5"

    def test_the_unlimited_max_uses_sentinel_is_shown_as_unlimited(self, monkeypatch):
        _patch(monkeypatch, shares=[_share(maximum=0xFFFFFFFF)])

        assert service.run_list().splitlines()[1].endswith("| 0/-")

    def test_no_shares_is_a_sentence(self, monkeypatch):
        _patch(monkeypatch, shares=[])

        assert service.run_list() == "No shares are defined."

    def test_info_lists_the_fields(self, monkeypatch):
        _patch(monkeypatch, shares=[_share("docs", path="D:\\docs", remark="team", current=1, maximum=3)])

        out = service.run_info("DOCS")

        assert out.splitlines()[0] == "docs"
        assert "path: D:\\docs" in out
        assert "kind: special, disk" in out
        assert "remark: team" in out
        assert "uses: 1/3" in out

    def test_unknown_share_lists_the_known_ones(self, monkeypatch):
        _patch(monkeypatch, shares=[_share("docs")])

        with pytest.raises(ValueError) as excinfo:
            service.run_info("nope")

        assert "docs" in str(excinfo.value)


class TestAddModifyDelete:
    def test_add_passes_the_normalised_arguments(self, monkeypatch, tmp_path):
        seen = {}
        _patch(monkeypatch, shares=[])
        monkeypatch.setattr(
            service.api,
            "add_share",
            lambda name, path, remark, max_uses: seen.update(
                name=name, path=path, remark=remark, max_uses=max_uses
            ),
        )

        out = service.run_add("  team  ", str(tmp_path), remark="shared", max_users=4)

        assert seen == {"name": "team", "path": str(tmp_path), "remark": "shared", "max_uses": 4}
        assert out == f"Created share 'team' for '{tmp_path}'."

    def test_add_requires_an_existing_directory(self, monkeypatch, tmp_path):
        _patch(monkeypatch, shares=[])

        with pytest.raises(ValueError) as excinfo:
            service.run_add("team", str(tmp_path / "missing"))

        assert "not an existing directory" in str(excinfo.value)

    def test_add_requires_a_name(self, monkeypatch, tmp_path):
        _patch(monkeypatch, shares=[])

        with pytest.raises(ValueError):
            service.run_add("", str(tmp_path))

    def test_add_explains_access_denied(self, monkeypatch, tmp_path):
        _patch(monkeypatch, shares=[])
        monkeypatch.setattr(
            service.api,
            "add_share",
            lambda *a, **k: (_ for _ in ()).throw(ShareError("Access is denied.", 5)),
        )

        with pytest.raises(ShareError) as excinfo:
            service.run_add("team", str(tmp_path))

        assert "admin endpoint" in str(excinfo.value)

    def test_modify_reports_the_changes(self, monkeypatch):
        _patch(monkeypatch, shares=[_share("docs")])
        seen = {}
        monkeypatch.setattr(
            service.api, "modify_share", lambda name, **kw: seen.update(name=name, **kw)
        )

        out = service.run_modify("docs", remark="new", max_users=9)

        assert seen == {"name": "docs", "remark": "new", "max_uses": 9}
        assert "remark='new'" in out and "max_users=9" in out

    def test_modify_needs_a_field(self, monkeypatch):
        _patch(monkeypatch, shares=[_share("docs")])

        with pytest.raises(ValueError):
            service.run_modify("docs")

    def test_delete_is_exact_and_reports(self, monkeypatch):
        _patch(monkeypatch, shares=[_share("docs")])
        seen = []
        monkeypatch.setattr(service.api, "delete_share", seen.append)

        assert service.run_delete("DOCS") == "Deleted share 'docs'."
        assert seen == ["docs"]


class TestMappings:
    def test_rows_show_drive_path_provider_and_state(self, monkeypatch):
        _patch(
            monkeypatch,
            mappings=[
                MappingInfo("Y:", r"\\srv\docs", "Microsoft Windows Network", True),
                MappingInfo("Z:", r"\\srv\old", "", False),
            ],
        )

        lines = service.run_mappings().splitlines()

        assert lines[0] == "2 mappings"
        assert lines[1] == r"Y: | \\srv\docs | Microsoft Windows Network | connected"
        assert lines[2] == r"Z: | \\srv\old | - | remembered"

    def test_no_mappings_is_a_sentence(self, monkeypatch):
        _patch(monkeypatch, mappings=[])

        assert service.run_mappings() == "No network drives are connected."


class TestMountUnmount:
    def test_mount_translates_a_url_and_the_drive(self, monkeypatch):
        seen = {}
        monkeypatch.setattr(
            service.api,
            "mount",
            lambda remote, **kw: seen.update(remote=remote, **kw),
        )

        out = service.run_mount("http://host:8098/dav", drive="y", persistent=True)

        assert seen == {
            "remote": r"\\host@8098\DavWWWRoot\dav",
            "drive": "Y:",
            "user": "",
            "password": "",
            "persistent": True,
        }
        assert out.startswith("Mounted 'Y:'")
        assert "(persistent)" in out

    def test_credentials_can_come_from_the_url(self, monkeypatch):
        seen = {}
        monkeypatch.setattr(service.api, "mount", lambda remote, **kw: seen.update(kw))

        service.run_mount("https://bob:secret@host/share")

        assert seen["user"] == "bob"
        assert seen["password"] == "secret"

    def test_mount_without_a_drive_only_connects(self, monkeypatch):
        monkeypatch.setattr(service.api, "mount", lambda remote, **kw: None)

        assert service.run_mount(r"\\srv\share").startswith("Connected to")

    def test_mount_requires_a_remote(self, monkeypatch):
        with pytest.raises(ValueError):
            service.run_mount("")

    @pytest.mark.parametrize(
        ("code", "fragment"),
        [(67, "WebClient"), (85, "already in use"), (1219, "conflicting credentials")],
    )
    def test_mount_errors_get_a_hint(self, monkeypatch, code, fragment):
        def boom(*a, **k):
            raise ShareError("Could not connect", code)

        monkeypatch.setattr(service.api, "mount", boom)

        with pytest.raises(ShareError) as excinfo:
            service.run_mount(r"\\srv\share")

        assert fragment in str(excinfo.value)

    def test_unmount_normalises_the_drive(self, monkeypatch):
        seen = []
        monkeypatch.setattr(service.api, "unmount", seen.append)

        assert service.run_unmount("y") == "Disconnected 'Y:'."
        assert seen == ["Y:"]

    def test_unmount_requires_a_drive(self, monkeypatch):
        with pytest.raises(ValueError):
            service.run_unmount("")


class TestDispatch:
    def test_aliases_are_accepted(self, monkeypatch):
        _patch(monkeypatch, shares=[])

        assert service.run(mode="shares") == "No shares are defined."
        assert service.run(mode="drives") == "No network drives are connected."

    def test_unknown_mode_is_rejected(self):
        with pytest.raises(ValueError):
            service.run(mode="publish")


class TestTool:
    def test_a_share_error_becomes_a_tool_error(self, monkeypatch):
        def boom(**kwargs):
            raise ShareError("Could not create share 'x': Access is denied.", 5)

        monkeypatch.setattr(share_tool.service, "run", boom)

        class FakeMCP:
            def __init__(self):
                self.tools = {}

            def tool(self, *, name, **kwargs):
                def decorator(func):
                    self.tools[name] = func
                    return func

                return decorator

        mcp = FakeMCP()
        share_tool.register(mcp, get_desktop=lambda: None, get_analytics=lambda: None)

        with pytest.raises(ToolError):
            asyncio.run(mcp.tools["Share"](mode="add", name="x", path="C:\\"))


@pytest.mark.skipif(os.name != "nt", reason="reads the real SMB shares")
class TestLive:
    def test_list_and_info(self):
        shares = api.list_shares()
        assert shares, "expected at least one share"

        out = service.run_list()
        assert out.splitlines()[0].endswith("share") or out.splitlines()[0].endswith("shares")
        assert service.run_info(shares[0].name).startswith(shares[0].name)

    def test_mappings_is_readable(self):
        assert service.run_mappings().splitlines()[0]

    def test_add_modify_delete_round_trip(self, tmp_path):
        name = "WMC Share Test"
        for share in api.list_shares():
            if share.name == name:
                api.delete_share(name)
        try:
            service.run_add(name, str(tmp_path), remark="probe")
        except ShareError as exc:
            if exc.code == 5:
                pytest.skip("creating shares needs an administrator")
            raise

        try:
            created = api.get_share(name)
            assert created.path == str(tmp_path)
            service.run_modify(name, remark="changed")
            assert api.get_share(name).remark == "changed"
            service.run_delete(name)
            assert not any(share.name == name for share in api.list_shares())
        finally:
            try:
                api.delete_share(name)
            except ShareError:
                pass

    def test_mount_and_unmount_round_trip(self):
        shares = [share for share in api.list_shares() if share.path]
        if not shares:
            pytest.skip("no disk share to map")
        drive = next(
            (f"{letter}:" for letter in string.ascii_uppercase if f"{letter}:" not in
             [mapping.local for mapping in api.list_mappings()]),
            None,
        )
        if drive is None:
            pytest.skip("no free drive letter")

        try:
            service.run_mount(f"\\\\127.0.0.1\\{shares[0].name}", drive=drive)
        except ShareError as exc:
            if exc.code in {5, 53, 67, 85, 1203, 1219}:
                pytest.skip(f"cannot map a share here ({exc.code})")
            raise

        try:
            assert os.path.isdir(drive + "\\")
        finally:
            service.run_unmount(drive)
