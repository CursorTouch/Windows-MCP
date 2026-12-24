import codecs
import ctypes
import os
import re
import stat

import pytest

from windows_mcp.filesystem.service import (
    read_file,
    write_file,
    copy_path,
    move_path,
    delete_path,
    list_directory,
    search_files,
    get_file_info,
)
from windows_mcp.filesystem.views import MAX_READ_CHARS, MAX_READ_SIZE


class TestReadFile:
    def test_read_entire_file(self, tmp_path):
        f = tmp_path / "hello.txt"
        f.write_text("hello world", encoding="utf-8")
        result = read_file(str(f))
        assert "hello world" in result

    def test_read_with_offset_and_limit(self, tmp_path):
        f = tmp_path / "lines.txt"
        f.write_text("line1\nline2\nline3\nline4\n", encoding="utf-8")
        result = read_file(str(f), offset=2, limit=2)
        assert "line2" in result
        assert "line3" in result
        assert "line4" not in result

    def test_read_nonexistent(self, tmp_path):
        result = read_file(str(tmp_path / "nope.txt"))
        assert "Error: File not found" in result

    def test_read_directory_path(self, tmp_path):
        result = read_file(str(tmp_path))
        assert "Error: Path is not a file" in result

    @pytest.mark.parametrize(
        "bom, codec",
        [
            (codecs.BOM_UTF8, "utf-8"),
            (codecs.BOM_UTF16_LE, "utf-16-le"),
            (codecs.BOM_UTF16_BE, "utf-16-be"),
            (codecs.BOM_UTF32_LE, "utf-32-le"),
        ],
        ids=["utf-8-sig", "utf-16-le", "utf-16-be", "utf-32-le"],
    )
    def test_read_decodes_bom(self, tmp_path, bom, codec):
        # Windows PowerShell 5.1's `>` writes UTF-16 LE; Notepad writes UTF-8 with a BOM.
        f = tmp_path / "bom.txt"
        f.write_bytes(bom + "héllo\r\nwörld\r\n".encode(codec))
        assert read_file(str(f)).endswith("\nhéllo\nwörld\n")
        assert read_file(str(f), offset=2, limit=1).endswith("of 2:\nwörld\n")

    def test_read_keeps_explicit_encoding_over_bom(self, tmp_path):
        f = tmp_path / "bom.txt"
        f.write_bytes(codecs.BOM_UTF8 + b"hi")
        assert read_file(str(f), encoding="latin-1").endswith("\nï»¿hi")

    @pytest.mark.parametrize(
        "data",
        [
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x02\x80\x00\x00\x01\xe0\x08\x02",
            b"PK\x03\x04\x14\x00\x00\x00\x08\x00[Content_Types].xml",
            b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n1 0 obj\n<< /Type /Catalog >>\nendobj\n",
            b"\x00" * 32768 + b"\x01CD001\x01",
        ],
        ids=["png", "docx", "pdf-without-nul", "iso"],
    )
    @pytest.mark.parametrize("lines", [{}, {"offset": 1, "limit": 5}], ids=["whole", "range"])
    def test_read_refuses_binary_files(self, tmp_path, data, lines):
        f = tmp_path / "file.bin"
        f.write_bytes(data)
        result = read_file(str(f), **lines)
        assert result.startswith(f"Error: Not a text file: {f}")
        assert "\ufffd" not in result

    @pytest.mark.parametrize("lines", [{}, {"offset": 1, "limit": 5}], ids=["whole", "range"])
    def test_read_text_that_ends_with_a_nul(self, tmp_path, lines):
        # As the RTF licenses in C:\Windows\System32 do.
        f = tmp_path / "license.rtf"
        f.write_bytes(b"{\\rtf1\\ansi MICROSOFT SOFTWARE LICENSE TERMS\\par}\r\n\x00")
        assert "MICROSOFT SOFTWARE LICENSE TERMS" in read_file(str(f), **lines)

    @pytest.mark.parametrize("nuls", [16, 4096, 20_000])
    @pytest.mark.parametrize("lines", [{}, {"offset": 1, "limit": 5}], ids=["whole", "range"])
    def test_read_log_with_a_block_of_nuls(self, tmp_path, nuls, lines):
        # Windows can leave one when the PC loses power while the log is written.
        f = tmp_path / "app.log"
        f.write_bytes(b"10:01 saved\r\n" + b"\x00" * nuls + b"\r\n10:07 started\r\n")
        result = read_file(str(f), **lines)
        assert "10:01 saved" in result and "10:07 started" in result

    @pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16", "utf-32", "cp1252"])
    def test_read_starts_at_the_first_character(self, tmp_path, encoding):
        # Longer than the part that is checked, so the read has to rewind.
        text = "".join(f"línea {i}\n" for i in range(2000))
        f = tmp_path / "long.txt"
        f.write_bytes(text.encode(encoding))
        asked = "utf-8" if encoding in ("utf-8-sig", "utf-16") else encoding
        assert read_file(str(f), encoding=asked) == f"File: {f}\n{text}"

    @pytest.mark.parametrize("encoding", ["utf-16-le", "utf-16-be"])
    def test_read_utf16_without_bom(self, tmp_path, encoding):
        f = tmp_path / "utf16.txt"
        f.write_bytes("héllo\r\n".encode(encoding))
        error = read_file(str(f))
        assert "UTF-16 text without a byte order mark" in error and f'"{encoding}"' in error
        assert read_file(str(f), encoding=encoding).endswith("\nhéllo\n")

    def test_read_text_in_another_encoding(self, tmp_path):
        # Not UTF-8, but still text: the readable part is returned as before.
        f = tmp_path / "ansi.txt"
        f.write_bytes("café au lait\r\n".encode("cp1252"))
        assert read_file(str(f)).endswith("\ncaf\ufffd au lait\n")
        assert read_file(str(f), encoding="cp1252").endswith("\ncafé au lait\n")

    @pytest.fixture
    def large_file(self, tmp_path):
        # 110,000 numbered lines of 101 bytes: 11,110,000 bytes, just over MAX_READ_SIZE.
        f = tmp_path / "large.log"
        f.write_bytes(b"".join(b"%06d " % n + b"x" * 93 + b"\n" for n in range(1, 110_001)))
        assert f.stat().st_size > MAX_READ_SIZE
        return f

    @pytest.mark.parametrize(
        "offset, limit, first, last",
        [
            (None, 3, 1, 3),
            (100, 2, 100, 101),
            (109_999, 10, 109_999, 110_000),
            (109_999, None, 109_999, 110_000),
        ],
        ids=["first-lines", "middle", "end", "offset-only"],
    )
    def test_read_range_of_file_over_size_limit(self, large_file, offset, limit, first, last):
        result = read_file(str(large_file), offset=offset, limit=limit)
        lines = [f"{n:06d} " + "x" * 93 for n in range(first, last + 1)]
        assert result.splitlines()[1:] == [f"Lines {first}-{last} of 110000:", *lines]

    def test_read_whole_file_over_size_limit_is_capped(self, large_file):
        result = read_file(str(large_file))

        assert result.startswith(f"File: {large_file}\n")
        assert "continue with offset=" in result
        assert f"truncated at {MAX_READ_CHARS:,} characters" in result
        assert len(result) < MAX_READ_CHARS + 500

    @pytest.mark.parametrize(
        "offset, limit", [(1, 110_000), (1, None)], ids=["limit", "offset-only"]
    )
    def test_read_range_over_the_cap_is_truncated(self, large_file, offset, limit):
        result = read_file(str(large_file), offset=offset, limit=limit)

        assert f"of 110000 (truncated at {MAX_READ_CHARS:,} characters):" in result
        assert "continue with offset=" in result
        assert len(result) < MAX_READ_CHARS + 500

    def test_read_caps_output_and_the_note_resumes_it(self, tmp_path):
        f = tmp_path / "many.txt"
        f.write_text(
            "".join(f"{n:05d} " + "y" * 90 + "\n" for n in range(1, 2001)), encoding="utf-8"
        )

        first = read_file(str(f))
        assert f"[truncated at {MAX_READ_CHARS:,} characters; continue with offset=" in first
        assert "02000 " not in first
        next_offset = int(first.rsplit("offset=", 1)[1].split("]", 1)[0])

        rest = read_file(str(f), offset=next_offset)
        assert f"\n{next_offset:05d} " in rest
        assert "00001 " not in rest

    def test_read_at_the_cap_is_not_reported_as_truncated(self, tmp_path):
        f = tmp_path / "exact.txt"
        f.write_text("z" * MAX_READ_CHARS, encoding="utf-8")

        result = read_file(str(f))

        assert "truncated" not in result
        assert result.endswith("z" * MAX_READ_CHARS)

    def test_read_at_the_cap_with_a_line_break_is_not_reported_as_truncated(self, tmp_path):
        f = tmp_path / "exact-newline.txt"
        f.write_text("z" * MAX_READ_CHARS + "\n", encoding="utf-8")

        result = read_file(str(f))

        assert "truncated" not in result
        assert "longer than the cap" not in result
        assert result.endswith("z" * MAX_READ_CHARS + "\n")

    def test_read_max_output_changes_the_cap_and_names_it(self, tmp_path):
        f = tmp_path / "many.txt"
        text = "".join(f"{n:05d} " + "z" * 90 + "\n" for n in range(1, 2001))
        f.write_text(text, encoding="utf-8")

        first = read_file(str(f), max_output=500)

        assert "truncated at 500 characters" in first
        assert "max_output" in first
        assert "0 disables the cap" in first
        next_offset = int(first.rsplit("offset=", 1)[1].split("]", 1)[0])
        rest = read_file(str(f), offset=next_offset, max_output=500)
        assert f"\n{next_offset:05d} " in rest

    def test_read_long_line_note_names_max_output(self, tmp_path):
        f = tmp_path / "one-line.txt"
        f.write_text("x" * 1000 + "\n", encoding="utf-8")

        result = read_file(str(f), max_output=100)

        assert "truncated at 100 characters" in result
        assert "line 1 is longer than the cap" in result
        assert "max_output" in result

    @pytest.mark.parametrize("max_output", [0, -1], ids=["zero", "negative"])
    def test_read_max_output_zero_disables_the_cap(self, tmp_path, max_output):
        text = "".join(f"{n:05d} " + "z" * 90 + "\n" for n in range(1, 1000))
        f = tmp_path / "many.txt"
        f.write_text(text, encoding="utf-8")

        result = read_file(str(f), max_output=max_output)

        assert result == f"File: {f}\n{text}"

    @pytest.mark.parametrize("max_output", [0, 5000], ids=["zero", "above-max-read-size"])
    def test_max_output_still_stops_at_max_read_size(self, tmp_path, monkeypatch, max_output):
        from windows_mcp.filesystem import service

        monkeypatch.setattr(service, "MAX_READ_SIZE", 1000)
        text = "".join(f"{n:05d} " + "z" * 90 + "\n" for n in range(1, 30))
        f = tmp_path / "many.txt"
        f.write_text(text, encoding="utf-8")

        result = read_file(str(f), max_output=max_output)

        assert "truncated at 1,000 characters" in result
        assert "continue with offset=" in result
        assert "Raise max_output" not in result

    @pytest.mark.parametrize("newline", ["", "\n"], ids=["no-newline", "newline"])
    def test_read_a_single_long_line_does_not_point_past_the_end(self, tmp_path, newline):
        f = tmp_path / "one-long-line.json"
        f.write_text("x" * 349_000 + newline, encoding="utf-8")

        result = read_file(str(f))

        assert len(result) < MAX_READ_CHARS + 500
        assert "line 1 is longer than the cap" in result
        assert "offset=" not in result
        assert "no lines in range" in read_file(str(f), offset=2)

    def test_read_offset_past_the_end_is_reported(self, tmp_path):
        f = tmp_path / "three.txt"
        f.write_text("a\nb\nc\n", encoding="utf-8")

        assert read_file(str(f), offset=99) == (
            f"File: {f}\nLines 99-99 of 3 (no lines in range):\n"
        )

    def test_read_empty_file(self, tmp_path):
        f = tmp_path / "empty.txt"
        f.write_text("", encoding="utf-8")

        assert read_file(str(f)) == f"File: {f}\n"

    def test_read_range_after_a_line_longer_than_the_cap(self, tmp_path):
        # The first line is far longer than the cap; the second line stays reachable
        # by line offset, and the first says why it cannot be paged within.
        f = tmp_path / "long.txt"
        f.write_bytes(b"x" * (MAX_READ_SIZE + 1) + b"\nlast\n")
        assert read_file(str(f), offset=2, limit=1).endswith("\nLines 2-2 of 2:\nlast\n")
        first = read_file(str(f), limit=1)
        assert first.splitlines()[1].startswith(
            f"Lines 1-1 of 2 (truncated at {MAX_READ_CHARS:,} characters):"
        )
        assert "line 1 is longer than the cap" in first
        assert "continue with offset=2" in first

    def test_read_caps_a_long_line_and_points_to_the_next_line(self, tmp_path):
        # A 349 KB single-line JSON file: cap it without loading the line whole,
        # and say the next line is reachable with offset=2.
        f = tmp_path / "one-line.json"
        f.write_text("x" * 349_000 + "\nlast\n", encoding="utf-8")

        first = read_file(str(f))

        assert len(first) < MAX_READ_CHARS + 500
        assert "line 1 is longer than the cap" in first
        assert "continue with offset=2" in first
        assert read_file(str(f), offset=2).endswith("\nlast\n")

    def test_read_stops_before_a_long_line_in_the_middle_of_a_page(self, tmp_path):
        # With 38,999 characters already used, line 2 (41,000 characters) must not
        # start with only the 1,001 characters that fit: resume at line 2 instead.
        f = tmp_path / "mixed.txt"
        f.write_text("a" * 38_999 + "\n" + "B" * 41_000 + "\ntail\n", encoding="utf-8")

        first = read_file(str(f))

        assert first.startswith(f"File: {f}\n")
        assert "Lines " not in first
        assert "BBBB" not in first
        assert "continue with offset=2]" in first

        second = read_file(str(f), offset=2)

        assert second.startswith(
            f"File: {f}\nLines 2-2 of 3 (truncated at {MAX_READ_CHARS:,} characters):\n"
        )
        assert "B" * MAX_READ_CHARS in second
        assert "line 2 is longer than the cap" in second
        assert "continue with offset=3" in second
        assert read_file(str(f), offset=3).endswith("\ntail\n")

    def test_read_range_past_end_reports_empty_not_inverted_range(self, tmp_path):
        f = tmp_path / "lines.txt"
        f.write_text("line1\nline2\nline3\n", encoding="utf-8")

        limited = read_file(str(f), offset=5, limit=2)
        assert "Lines 5-6 of 3 (no lines in range):" in limited
        assert "Lines 5-3 of 3" not in limited

        unbounded = read_file(str(f), offset=5)
        assert "Lines 5-5 of 3 (no lines in range):" in unbounded
        assert "Lines 5-3 of 3" not in unbounded

    @pytest.mark.parametrize("limit", [0, -1], ids=["zero", "negative"])
    def test_read_rejects_limit_below_one(self, tmp_path, limit):
        f = tmp_path / "lines.txt"
        f.write_text("line1\nline2\nline3\n", encoding="utf-8")
        assert read_file(str(f), offset=2, limit=limit) == "Error: limit must be at least 1."

    @pytest.mark.parametrize("offset", [0, -1], ids=["zero", "negative"])
    def test_read_rejects_offset_below_one(self, tmp_path, offset):
        f = tmp_path / "lines.txt"
        f.write_text("line1\nline2\nline3\n", encoding="utf-8")
        assert read_file(str(f), offset=offset, limit=1) == "Error: offset must be at least 1."


class TestWriteFile:
    def test_write_new_file(self, tmp_path):
        f = tmp_path / "out.txt"
        result = write_file(str(f), "content")
        assert "Written to" in result
        assert f.read_text(encoding="utf-8") == "content"

    def test_append_to_file(self, tmp_path):
        f = tmp_path / "out.txt"
        f.write_text("first", encoding="utf-8")
        write_file(str(f), " second", append=True)
        assert f.read_text(encoding="utf-8") == "first second"

    def test_creates_parent_dirs(self, tmp_path):
        f = tmp_path / "a" / "b" / "c.txt"
        result = write_file(str(f), "deep")
        assert "Written to" in result
        assert f.read_text(encoding="utf-8") == "deep"

    @pytest.mark.parametrize("newline", ["\n", "\r\n"], ids=["lf", "crlf"])
    def test_write_uses_crlf_line_endings(self, tmp_path, newline):
        f = tmp_path / "out.txt"
        write_file(str(f), f"first{newline}second{newline}")
        assert f.read_bytes() == b"first\r\nsecond\r\n"
        assert read_file(str(f)).endswith("\nfirst\nsecond\n")

    @pytest.mark.parametrize("newline", ["\n", "\r\n"], ids=["lf", "crlf"])
    def test_append_uses_crlf_line_endings(self, tmp_path, newline):
        f = tmp_path / "out.txt"
        f.write_bytes(b"first\r\n")
        write_file(str(f), f"second{newline}", append=True)
        assert f.read_bytes() == b"first\r\nsecond\r\n"

    @pytest.mark.parametrize("newline", ["\n", "\r\n"], ids=["lf", "crlf"])
    @pytest.mark.parametrize("append", [False, True], ids=["overwrite", "append"])
    @pytest.mark.parametrize("codec", ["utf-8", "utf-16-le"])
    def test_write_keeps_lf_line_endings(self, tmp_path, codec, append, newline):
        f = tmp_path / "entrypoint.sh"
        f.write_bytes("set -e\n".encode(codec))
        write_file(str(f), f"cd /app{newline}exec node .{newline}", append=append, encoding=codec)
        written = "cd /app\nexec node .\n"
        assert f.read_bytes().decode(codec) == ("set -e\n" + written if append else written)

    @pytest.mark.parametrize(
        "name, old",
        [
            ("empty.txt", b""),
            ("no-line-ending.txt", b"one line"),
            ("mixed.txt", b"a\r\nb\n"),
            ("batch.CMD", b"@echo off\n"),
        ],
    )
    def test_write_still_uses_crlf(self, tmp_path, name, old):
        f = tmp_path / name
        f.write_bytes(old)
        write_file(str(f), "first\nsecond\n")
        assert f.read_bytes() == b"first\r\nsecond\r\n"

    @pytest.mark.parametrize(
        "bom, codec",
        [
            (codecs.BOM_UTF8, "utf-8"),
            (codecs.BOM_UTF16_LE, "utf-16-le"),
            (codecs.BOM_UTF16_BE, "utf-16-be"),
            (codecs.BOM_UTF32_LE, "utf-32-le"),
        ],
        ids=["utf-8-sig", "utf-16-le", "utf-16-be", "utf-32-le"],
    )
    def test_write_keeps_bom_encoding(self, tmp_path, bom, codec):
        # Windows PowerShell 5.1 reads a script without a BOM as ANSI, so é and – are garbled
        # and can even end a string.
        f = tmp_path / "script.ps1"
        f.write_bytes(bom + "Write-Output 'é'\r\n".encode(codec))
        text = read_file(str(f)).split("\n", 1)[1]
        result = write_file(str(f), text.replace("é", "é – 上"))
        assert f.read_bytes() == bom + "Write-Output 'é – 上'\r\n".encode(codec)
        kept = "UTF-8 with BOM" if codec == "utf-8" else codec[:6].upper()
        assert result.endswith(f"bytes, still {kept})")

    @pytest.mark.parametrize("bom", [codecs.BOM_UTF8, codecs.BOM_UTF16_LE], ids=["utf-8", "utf-16"])
    @pytest.mark.parametrize("encoding", ["utf-8", "cp1252"])
    def test_write_in_a_given_encoding_converts_the_file(self, tmp_path, bom, encoding):
        # Many programs can't read the config.json that Windows PowerShell's `>` leaves.
        f = tmp_path / "config.json"
        f.write_bytes(bom)
        result = write_file(str(f), "é", encoding=encoding)
        assert f.read_bytes() == "é".encode(encoding)
        assert "still" not in result

    @pytest.mark.parametrize("old, newline", [("上海", "\r\n"), ("不\n", "\n")])
    def test_utf16_characters_are_not_line_endings(self, tmp_path, old, newline):
        # 上 (U+4E0A) contains the byte of a line feed, and 不 (U+4E0D) that of a carriage return.
        f = tmp_path / "out.txt"
        f.write_bytes(codecs.BOM_UTF16_LE + old.encode("utf-16-le"))
        write_file(str(f), "first\nsecond\n")
        written = f"first{newline}second{newline}".encode("utf-16-le")
        assert f.read_bytes() == codecs.BOM_UTF16_LE + written

    @pytest.mark.parametrize(
        "bom, codec",
        [
            (codecs.BOM_UTF8, "utf-8"),
            (codecs.BOM_UTF16_LE, "utf-16-le"),
            (codecs.BOM_UTF16_BE, "utf-16-be"),
            (codecs.BOM_UTF32_LE, "utf-32-le"),
        ],
        ids=["utf-8-sig", "utf-16-le", "utf-16-be", "utf-32-le"],
    )
    def test_append_keeps_bom_encoding(self, tmp_path, bom, codec):
        # Windows PowerShell 5.1's `>` and Out-File write UTF-16 LE; appending
        # UTF-8 bytes to such a file turned the new text into CJK mojibake.
        f = tmp_path / "bom.txt"
        f.write_bytes(bom + "héllo\r\n".encode(codec))
        write_file(str(f), "wörld\n", append=True)
        assert f.read_bytes() == bom + "héllo\r\nwörld\r\n".encode(codec)
        assert read_file(str(f)).endswith("\nhéllo\nwörld\n")

    def test_append_keeps_explicit_encoding_over_bom(self, tmp_path):
        f = tmp_path / "bom.txt"
        f.write_bytes(codecs.BOM_UTF16_LE + "a".encode("utf-16-le"))
        write_file(str(f), "b", append=True, encoding="latin-1")
        assert f.read_bytes() == codecs.BOM_UTF16_LE + b"a\x00b"


class TestCopyPath:
    def test_copy_file(self, tmp_path):
        src = tmp_path / "src.txt"
        src.write_text("data", encoding="utf-8")
        dst = tmp_path / "dst.txt"
        result = copy_path(str(src), str(dst))
        assert "Copied file" in result
        assert dst.read_text(encoding="utf-8") == "data"

    def test_copy_directory(self, tmp_path):
        src = tmp_path / "srcdir"
        src.mkdir()
        (src / "file.txt").write_text("inside", encoding="utf-8")
        dst = tmp_path / "dstdir"
        result = copy_path(str(src), str(dst))
        assert "Copied directory" in result
        assert (dst / "file.txt").read_text(encoding="utf-8") == "inside"

    def test_copy_source_not_found(self, tmp_path):
        result = copy_path(str(tmp_path / "nope"), str(tmp_path / "dst"))
        assert "Error: Source not found" in result

    def test_copy_destination_exists_no_overwrite(self, tmp_path):
        src = tmp_path / "src.txt"
        src.write_text("data", encoding="utf-8")
        dst = tmp_path / "dst.txt"
        dst.write_text("existing", encoding="utf-8")
        result = copy_path(str(src), str(dst))
        assert "Error: Destination already exists" in result

    def test_copy_destination_exists_overwrite(self, tmp_path):
        src = tmp_path / "src.txt"
        src.write_text("new", encoding="utf-8")
        dst = tmp_path / "dst.txt"
        dst.write_text("old", encoding="utf-8")
        result = copy_path(str(src), str(dst), overwrite=True)
        assert "Copied file" in result
        assert dst.read_text(encoding="utf-8") == "new"

    def test_copy_directory_overwrites_read_only_files(self, tmp_path):
        src = tmp_path / "src"
        src.mkdir()
        (src / "new.txt").write_text("new", encoding="utf-8")
        dst = tmp_path / "dst"
        dst.mkdir()
        old = dst / "old.txt"
        old.write_text("old", encoding="utf-8")
        os.chmod(old, stat.S_IREAD)
        result = copy_path(str(src), str(dst), overwrite=True)
        assert "Copied directory" in result
        assert [p.name for p in dst.iterdir()] == ["new.txt"]


class TestMovePath:
    def test_move_file(self, tmp_path):
        src = tmp_path / "src.txt"
        src.write_text("data", encoding="utf-8")
        dst = tmp_path / "dst.txt"
        result = move_path(str(src), str(dst))
        assert "Moved" in result
        assert not src.exists()
        assert dst.read_text(encoding="utf-8") == "data"

    def test_move_source_not_found(self, tmp_path):
        result = move_path(str(tmp_path / "nope"), str(tmp_path / "dst"))
        assert "Error: Source not found" in result

    def test_move_destination_exists_no_overwrite(self, tmp_path):
        src = tmp_path / "src.txt"
        src.write_text("data", encoding="utf-8")
        dst = tmp_path / "dst.txt"
        dst.write_text("existing", encoding="utf-8")
        result = move_path(str(src), str(dst))
        assert "Error: Destination already exists" in result


class TestDeletePath:
    @pytest.mark.parametrize("recursive", [False, True])
    @pytest.mark.parametrize("kind", ["file", "directory", "dangling"])
    def test_delete_symlink_preserves_target(self, tmp_path, recursive, kind):
        target = tmp_path / "target"
        if kind == "file":
            target.write_text("keep me", encoding="utf-8")
        elif kind == "directory":
            target.mkdir()
            (target / "child.txt").write_text("keep me", encoding="utf-8")
        link = tmp_path / "link"
        try:
            link.symlink_to(target, target_is_directory=kind == "directory")
        except OSError as exc:
            if getattr(exc, "winerror", None) == 1314:
                pytest.skip("Creating symbolic links requires Windows privileges")
            raise

        result = delete_path(str(link), recursive=recursive)

        assert "Deleted file" in result
        assert not link.is_symlink()
        if kind == "file":
            assert target.read_text(encoding="utf-8") == "keep me"
        elif kind == "directory":
            assert (target / "child.txt").read_text(encoding="utf-8") == "keep me"

    @pytest.mark.skipif(os.name != "nt", reason="Windows junctions")
    @pytest.mark.parametrize("recursive", [False, True])
    @pytest.mark.parametrize("dangling", [False, True])
    def test_delete_junction_preserves_target(self, tmp_path, recursive, dangling):
        import _winapi

        target = tmp_path / "target"
        target.mkdir()
        link = tmp_path / "link"
        _winapi.CreateJunction(str(target), str(link))
        if dangling:
            target.rmdir()
        else:
            (target / "child.txt").write_text("keep me", encoding="utf-8")

        result = delete_path(str(link), recursive=recursive)

        assert "Deleted directory" in result
        assert not link.is_junction()
        if not dangling:
            assert (target / "child.txt").read_text(encoding="utf-8") == "keep me"

    def test_delete_file(self, tmp_path):
        f = tmp_path / "del.txt"
        f.write_text("bye", encoding="utf-8")
        result = delete_path(str(f))
        assert "Deleted file" in result
        assert not f.exists()

    def test_delete_empty_dir(self, tmp_path):
        d = tmp_path / "emptydir"
        d.mkdir()
        result = delete_path(str(d))
        assert "Deleted directory" in result
        assert not d.exists()

    def test_delete_nonempty_dir_without_recursive(self, tmp_path):
        d = tmp_path / "fulldir"
        d.mkdir()
        (d / "file.txt").write_text("x", encoding="utf-8")
        result = delete_path(str(d), recursive=False)
        assert "Error: Directory is not empty" in result
        assert d.exists()

    def test_delete_nonempty_dir_recursive(self, tmp_path):
        d = tmp_path / "fulldir"
        d.mkdir()
        (d / "file.txt").write_text("x", encoding="utf-8")
        result = delete_path(str(d), recursive=True)
        assert "Deleted directory" in result
        assert not d.exists()

    def test_delete_recursive_removes_read_only_files(self, tmp_path):
        # Git marks .git/objects files read-only, which blocks a plain rmtree on Windows.
        d = tmp_path / "repo"
        pack = d / ".git" / "objects" / "pack" / "pack-1.pack"
        pack.parent.mkdir(parents=True)
        pack.write_bytes(b"x")
        os.chmod(pack, stat.S_IREAD)
        result = delete_path(str(d), recursive=True)
        assert "Deleted directory" in result
        assert not d.exists()

    def test_delete_not_found(self, tmp_path):
        result = delete_path(str(tmp_path / "ghost"))
        assert "Error: Path not found" in result


def _hide(path):
    """Set the Windows hidden attribute on *path*."""
    attributes = os.stat(path).st_file_attributes | stat.FILE_ATTRIBUTE_HIDDEN
    assert ctypes.windll.kernel32.SetFileAttributesW(str(path), attributes)


class TestListDirectory:
    @pytest.mark.parametrize("pattern", [None, "*.txt"])
    @pytest.mark.parametrize("show_hidden", [False, True])
    def test_recursive_hidden_ancestors(self, tmp_path, pattern, show_hidden):
        hidden = tmp_path / ".hidden" / "nested"
        hidden.mkdir(parents=True)
        (hidden / "secret.txt").write_text("hidden", encoding="utf-8")
        visible = tmp_path / "visible"
        visible.mkdir()
        (visible / "public.txt").write_text("visible", encoding="utf-8")
        (visible / ".private.txt").write_text("hidden", encoding="utf-8")

        result = list_directory(
            str(tmp_path), pattern=pattern, recursive=True, show_hidden=show_hidden
        )

        assert "public.txt" in result
        assert ("secret.txt" in result) is show_hidden
        assert (".private.txt" in result) is show_hidden

    def test_recursive_listing_inside_explicit_hidden_root(self, tmp_path):
        root = tmp_path / ".config"
        root.mkdir()
        (root / "settings.txt").write_text("visible", encoding="utf-8")

        assert "settings.txt" in list_directory(str(root), recursive=True)

    @pytest.fixture
    def hidden_attribute_tree(self, tmp_path):
        # Windows gives desktop.ini, AppData and NTUSER.DAT the hidden attribute, not a dot name.
        (tmp_path / "report.txt").write_text("report", encoding="utf-8")
        ini = tmp_path / "desktop.ini"
        ini.write_text("[.ShellClassInfo]", encoding="utf-8")
        _hide(ini)
        folder = tmp_path / "Hidden Folder"
        (folder / "nested").mkdir(parents=True)
        (folder / "nested" / "inside.txt").write_text("inside", encoding="utf-8")
        _hide(folder)
        return tmp_path

    @pytest.mark.parametrize("pattern", [None, "*.*"])
    @pytest.mark.parametrize("recursive", [False, True])
    def test_hidden_attribute_entries_are_not_listed(
        self, hidden_attribute_tree, recursive, pattern
    ):
        result = list_directory(str(hidden_attribute_tree), pattern=pattern, recursive=recursive)

        assert "report.txt" in result
        assert "desktop.ini" not in result
        assert "Hidden Folder" not in result
        assert "inside.txt" not in result

    @pytest.mark.parametrize("recursive", [False, True])
    def test_hidden_attribute_entries_listed_with_show_hidden(
        self, hidden_attribute_tree, recursive
    ):
        result = list_directory(str(hidden_attribute_tree), recursive=recursive, show_hidden=True)

        assert "report.txt" in result
        assert "desktop.ini" in result
        assert "Hidden Folder" in result
        assert ("inside.txt" in result) is recursive

    def test_recursive_listing_inside_explicit_hidden_attribute_root(self, hidden_attribute_tree):
        result = list_directory(str(hidden_attribute_tree / "Hidden Folder"), recursive=True)

        assert "inside.txt" in result

    def test_list_basic(self, tmp_path):
        (tmp_path / "a.txt").write_text("a", encoding="utf-8")
        (tmp_path / "b.txt").write_text("b", encoding="utf-8")
        result = list_directory(str(tmp_path))
        assert "a.txt" in result
        assert "b.txt" in result

    def test_list_with_pattern(self, tmp_path):
        (tmp_path / "hello.py").write_text("x", encoding="utf-8")
        (tmp_path / "hello.txt").write_text("x", encoding="utf-8")
        result = list_directory(str(tmp_path), pattern="*.py")
        assert "hello.py" in result
        assert "hello.txt" not in result

    def test_list_hides_hidden_by_default(self, tmp_path):
        (tmp_path / ".hidden").write_text("x", encoding="utf-8")
        (tmp_path / "visible").write_text("x", encoding="utf-8")
        result = list_directory(str(tmp_path))
        assert ".hidden" not in result
        assert "visible" in result

    def test_list_shows_hidden_when_enabled(self, tmp_path):
        (tmp_path / ".hidden").write_text("x", encoding="utf-8")
        result = list_directory(str(tmp_path), show_hidden=True)
        assert ".hidden" in result

    def test_list_empty(self, tmp_path):
        result = list_directory(str(tmp_path))
        assert result == f"Directory {tmp_path} is empty."

    @pytest.mark.parametrize("recursive", [False, True])
    @pytest.mark.parametrize("pattern", [None, ".*"])
    def test_list_says_when_only_hidden_entries_match(self, tmp_path, pattern, recursive):
        (tmp_path / ".env").write_text("x", encoding="utf-8")
        result = list_directory(str(tmp_path), pattern=pattern, recursive=recursive)
        matching = f' matching "{pattern}"' if pattern else ""
        assert result == (
            f"Directory {tmp_path} has no visible entries{matching}, only hidden ones. "
            "Set show_hidden=True to list them."
        )

    def test_list_not_found(self, tmp_path):
        result = list_directory(str(tmp_path / "nope"))
        assert "Error: Directory not found" in result

    def test_dirs_listed_before_files(self, tmp_path):
        (tmp_path / "z_file.txt").write_text("x", encoding="utf-8")
        (tmp_path / "a_dir").mkdir()
        result = list_directory(str(tmp_path))
        dir_pos = result.index("a_dir")
        file_pos = result.index("z_file.txt")
        assert dir_pos < file_pos


class TestSearchFiles:
    def test_search_basic(self, tmp_path):
        (tmp_path / "a.py").write_text("x", encoding="utf-8")
        (tmp_path / "b.txt").write_text("x", encoding="utf-8")
        result = search_files(str(tmp_path), "*.py")
        assert "a.py" in result
        assert "b.txt" not in result

    def test_search_recursive(self, tmp_path):
        sub = tmp_path / "sub"
        sub.mkdir()
        (sub / "deep.py").write_text("x", encoding="utf-8")
        result = search_files(str(tmp_path), "*.py", recursive=True)
        assert "deep.py" in result

    def test_search_no_matches(self, tmp_path):
        result = search_files(str(tmp_path), "*.xyz")
        assert result == f'No matches found for "*.xyz" in {tmp_path}'

    @pytest.mark.parametrize("pattern", ["*.py", "**.py"])
    def test_search_says_when_subfolders_were_not_searched(self, tmp_path, pattern):
        (tmp_path / "sub.py").mkdir()
        (tmp_path / "sub.py" / "deep.py").write_text("x", encoding="utf-8")
        assert search_files(str(tmp_path), "deep.py", recursive=False) == (
            f'No matches found for "deep.py" in {tmp_path}. Subfolders were not searched. '
            "Set recursive=True to include them."
        )
        result = search_files(str(tmp_path), pattern, recursive=False)
        header = f'Search: "{pattern}" in {tmp_path} (1 matches, subfolders not searched)'
        assert result.splitlines()[0] == header

    @pytest.mark.parametrize("pattern", ["sub/*.py", "sub\\*.py", "**/*.py"])
    def test_search_pattern_that_names_subfolders(self, tmp_path, pattern):
        (tmp_path / "sub").mkdir()
        result = search_files(str(tmp_path), pattern, recursive=False)
        assert result == f'No matches found for "{pattern}" in {tmp_path}'
        (tmp_path / "sub" / "deep.py").write_text("x", encoding="utf-8")
        result = search_files(str(tmp_path), pattern, recursive=False)
        assert result.startswith(f'Search: "{pattern}" in {tmp_path} (1 matches)\n')

    def test_search_path_not_found(self, tmp_path):
        result = search_files(str(tmp_path / "nope"), "*.py")
        assert "Error: Search path not found" in result


class TestGetFileInfo:
    def test_file_info(self, tmp_path):
        f = tmp_path / "info.txt"
        f.write_text("hello", encoding="utf-8")
        result = get_file_info(str(f))
        assert "Type: File" in result
        assert "Extension: .txt" in result
        assert "5" in result  # 5 bytes

    def test_dir_info(self, tmp_path):
        d = tmp_path / "mydir"
        d.mkdir()
        (d / "child.txt").write_text("x", encoding="utf-8")
        result = get_file_info(str(d))
        assert "Type: Directory" in result
        assert "1 files" in result

    def test_dir_info_gives_no_size(self, tmp_path):
        """The size Windows gives a folder isn't that of the files in it."""
        (tmp_path / "big.bin").write_bytes(b"x" * 100_000)
        result = get_file_info(str(tmp_path))
        assert "Size: not calculated for a folder" in result
        assert "bytes" not in result

    def test_date_before_1970(self, tmp_path):
        """Windows cannot convert these, and the whole answer was an error."""
        f = tmp_path / "old.txt"
        f.write_text("old", encoding="utf-8")
        os.utime(f, (-86400 * 365, -86400 * 365))
        result = get_file_info(str(f))
        assert "Type: File" in result
        # The first of January, or the day before it west of Greenwich.
        assert re.search(r"Modified: (1969-01-01|1968-12-31) ", result), result

    def test_not_found(self, tmp_path):
        result = get_file_info(str(tmp_path / "nope"))
        assert "Error: Path not found" in result

    @pytest.mark.parametrize("dangling", [False, True])
    def test_symlink_info_reports_link(self, tmp_path, dangling):
        target = tmp_path / "target.txt"
        target.write_text("hello", encoding="utf-8")
        link = tmp_path / "link.txt"
        try:
            link.symlink_to(target)
        except OSError as exc:
            if getattr(exc, "winerror", None) == 1314:
                pytest.skip("Creating symbolic links requires Windows privileges")
            raise
        if dangling:
            target.unlink()

        result = get_file_info(str(link))

        assert f"Path: {link}" in result
        assert "Type: Symlink" in result
        assert f"Link target: {target}" in result

    @pytest.mark.skipif(os.name != "nt", reason="Windows junctions")
    @pytest.mark.parametrize("dangling", [False, True])
    def test_junction_info_reports_link(self, tmp_path, dangling):
        import _winapi

        target = tmp_path / "target"
        target.mkdir()
        link = tmp_path / "link"
        _winapi.CreateJunction(str(target), str(link))
        if dangling:
            target.rmdir()

        result = get_file_info(str(link))

        assert f"Path: {link}" in result
        assert "Type: Junction" in result
        assert f"Link target: {target}" in result
