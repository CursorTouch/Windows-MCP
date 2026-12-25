"""Errors from Windows PowerShell 5.1 reach the caller as text, not CLIXML.

Started with -EncodedCommand, powershell.exe serializes its error, warning,
verbose and debug streams to stderr as CLIXML whatever -OutputFormat says, so a
failing command used to return a "#< CLIXML <Objs ...>" document (often led by a
"Preparing modules for first use." progress record) in place of its message.
"""

import sys

import pytest

from windows_mcp.powershell.service import PowerShellExecutor
from windows_mcp.powershell.utils import decode_clixml

# Captured from powershell.exe 5.1 running Write-Warning, Write-Error and a
# native command that writes to stderr (its text precedes the document).
CAPTURED = (
    "#< CLIXML\r\n"
    "nat \r\n"
    '<Objs Version="1.1.0.1" xmlns="http://schemas.microsoft.com/powershell/2004/04">'
    '<Obj S="progress" RefId="0"><TN RefId="0">'
    "<T>System.Management.Automation.PSCustomObject</T><T>System.Object</T></TN><MS>"
    '<I64 N="SourceId">1</I64><PR N="Record"><AV>Preparing modules for first use.</AV>'
    "<AI>0</AI><Nil /><PI>-1</PI><PC>-1</PC><T>Completed</T><SR>-1</SR><SD> </SD></PR>"
    "</MS></Obj>"
    '<S S="warning">w1</S>'
    '<S S="Error">Write-Error : caf\u00e9 &lt;x&gt; &amp; "q" _x005F_x_x000D__x000A_</S>'
    '<S S="Error">    + FullyQualifiedErrorId : WriteErrorException_x000D__x000A_</S>'
    "</Objs>"
)


def test_decode_clixml_keeps_stream_text_and_drops_progress():
    assert decode_clixml(CAPTURED) == (
        "nat \r\n"
        "WARNING: w1\r\n"
        'Write-Error : caf\u00e9 <x> & "q" _x\r\n'
        "    + FullyQualifiedErrorId : WriteErrorException\r\n"
    )


@pytest.mark.parametrize(
    "text",
    [
        "",
        "plain error text\r\n",
        "<Objs>not preceded by the marker</Objs>",
    ],
)
def test_decode_clixml_leaves_plain_text_alone(text):
    assert decode_clixml(text) == text


def test_decode_clixml_keeps_unparseable_document():
    text = '#< CLIXML\r\n<Objs Version="1.1.0.1"><S S="Error">a</Objs>'
    assert decode_clixml(text) == '<Objs Version="1.1.0.1"><S S="Error">a</Objs>'


@pytest.mark.parametrize("message", ["Cannot find path", "找不到路径"])
def test_decode_clixml_preserves_localized_error_text(message):
    text = f'#< CLIXML\r\n<Objs><S S="Error">{message}</S></Objs>'
    assert decode_clixml(text) == message


@pytest.mark.parametrize(
    ("escaped", "expected"),
    [
        ("  before _xD83D__xDC37_ after_x000D__x000A_", "  before \U0001f437 after\r\n"),
        ("_xD83D__xDC37__xD83D__xDE80_", "\U0001f437\U0001f680"),
        ("_xD83D_", "\ufffd"),
        ("_xDC37_", "\ufffd"),
        ("_x005F_xD83D__x005F_xDC37_", "_xD83D__xDC37_"),
    ],
    ids=["pair", "adjacent-pairs", "lone-high", "lone-low", "literal-escapes"],
)
def test_decode_clixml_surrogate_escapes(escaped, expected):
    output = decode_clixml(f'#< CLIXML\r\n<Objs><S S="Error">{escaped}</S></Objs>')
    assert output == expected
    output.encode("utf-8")


def test_decode_clixml_labels_each_message_on_its_own_line():
    text = (
        "#< CLIXML\r\n<Objs>"
        '<S S="verbose">connecting</S><S S="warning">slow link</S><S S="debug">raw=1</S></Objs>'
    )
    assert decode_clixml(text) == "VERBOSE: connecting\r\nWARNING: slow link\r\nDEBUG: raw=1\r\n"


def test_decode_clixml_drops_the_colors_of_powershell_7_errors():
    # Captured from pwsh 7.7.1 with NO_COLOR=1.
    text = (
        '#< CLIXML\r\n<Objs><S S="Error">_x001B_[31;1mGet-Item: _x001B_[31;1mCannot find path '
        "'C:\\x' because it does not exist._x001B_[0m_x000D__x000A_</S></Objs>"
    )
    assert decode_clixml(text) == (
        "Get-Item: Cannot find path 'C:\\x' because it does not exist.\r\n"
    )


def test_decode_clixml_preserves_literal_marker_in_plain_stderr_and_leading_whitespace():
    text = '#< CLIXML\r\n  native saw #< CLIXML\r\n<Objs><S S="Error">  boom</S></Objs>'
    assert decode_clixml(text) == "  native saw #< CLIXML\r\n  boom"

    preceded = '  before\r\n#< CLIXML\r\n<Objs><S S="Error">boom</S></Objs>after #< CLIXML\r\n'
    assert decode_clixml(preceded) == "  before\r\nboomafter #< CLIXML\r\n"

    native_before = 'see #< CLIXML here\r\n#< CLIXML\r\n<Objs><S S="Error">boom</S></Objs>'
    assert decode_clixml(native_before) == "see #< CLIXML here\r\nboom"


def test_decode_clixml_strips_markers_across_consecutive_documents():
    adjacent = (
        '#< CLIXML\r\n<Objs><S S="Error">outer_x000D__x000A_</S></Objs>'
        '#< CLIXML\r\n<Objs><S S="Error">inner_x000D__x000A_</S></Objs>'
    )
    assert decode_clixml(adjacent) == "outer\r\ninner\r\n"

    separated = (
        '#< CLIXML\r\n<Objs><S S="Error">outer_x000D__x000A_</S></Objs>\r\n'
        '#< CLIXML\r\n<Objs><S S="Error">inner_x000D__x000A_</S></Objs>'
    )
    assert decode_clixml(separated) == "outer\r\n\r\ninner\r\n"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ('#< CLIXML\n<Objs><S S="Error">boom</S></Objs>', "boom"),
        ('#< CLIXML\n<Objs><S S="Error">literal #&lt; CLIXML</S></Objs>', "literal #< CLIXML"),
        ('#< CLIXML<Objs><S S="Error">compact</S></Objs>', "compact"),
        ('#< CLIXML\r\n\r\n<Objs><S S="Error">after blank</S></Objs>', "\r\nafter blank"),
    ],
    ids=["lf-marker", "lf-marker-with-escaped-literal", "compact-marker", "blank-line-preserved"],
)
def test_decode_clixml_strips_single_marker_line(raw, expected):
    assert decode_clixml(raw) == expected


@pytest.mark.skipif(sys.platform != "win32", reason="runs PowerShell")
@pytest.mark.parametrize("shell", [None, "powershell"], ids=["default-shell", "windows-powershell"])
def test_warnings_and_an_error_are_returned_as_separate_lines(shell):
    output, status = PowerShellExecutor.execute_command(
        "Write-Warning 'disk is almost full'; Write-Warning 'backup skipped'; "
        "Get-Item -LiteralPath 'C:\\windows-mcp-no-such-item'",
        timeout=60,
        shell=shell,
    )
    assert status != 0
    assert output.splitlines()[:2] == ["WARNING: disk is almost full", "WARNING: backup skipped"]
    assert output.splitlines()[2].startswith("Get-Item")
    assert "\x1b" not in output


@pytest.mark.skipif(sys.platform != "win32", reason="runs Windows PowerShell")
def test_failing_command_returns_text_with_error_id():
    output, status = PowerShellExecutor.execute_command(
        "Get-Item -LiteralPath 'C:\\windows-mcp-no-such-item'", timeout=60, shell="powershell"
    )
    assert status != 0
    assert "CLIXML" not in output
    assert "<Objs" not in output
    assert "C:\\windows-mcp-no-such-item" in output
    assert "PathNotFound" in output


@pytest.mark.skipif(sys.platform != "win32", reason="runs Windows PowerShell")
def test_write_error_preserves_emoji():
    output, status = PowerShellExecutor.execute_command(
        "Write-Error ([char]::ConvertFromUtf32(0x1F437))", timeout=60, shell="powershell"
    )
    assert status != 0
    assert "\U0001f437" in output
    assert "CLIXML" not in output
    output.encode("utf-8")
