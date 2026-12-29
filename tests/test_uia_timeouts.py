"""Bounded UI Automation timeouts: a provider that stops answering must fail fast, not stall the UIA lane.

Covers the pieces of the change:
  * the shared client is created from CUIAutomation8 with the configured timeouts, and falls back
    to the v1 CUIAutomation client when that fails;
  * ERROR_TIMEOUT (0x800705B4) is a typed UIATimeoutError, and is_timeout_exception() recognises
    both typed and raw COMError timeouts;
  * WINDOWS_MCP_UIA_*_TIMEOUT_MS parsing;
  * Tree.get_window_wise_nodes() reports a timed-out window as failed after ONE attempt, without
    the backoff retries and without the extra ControlFromHandle(...).Name lookup;
  * CachedControlHelper.get_cached_children() does not pay a timeout twice via its uncached fallback;
  * Desktop.get_active_window() stops retrying on a timeout.
"""

import os
from types import SimpleNamespace
from unittest import mock

from _ctypes import COMError

from windows_mcp.uia import (
    UIAError,
    UIADeadElementError,
    UIATimeoutError,
    from_com_error,
    is_dead_element_error,
    is_timeout_error,
    is_timeout_exception,
)
from windows_mcp.uia import core as uia_core
from windows_mcp.uia.core import (
    DEFAULT_UIA_CONNECTION_TIMEOUT_MS,
    DEFAULT_UIA_TRANSACTION_TIMEOUT_MS,
    _uia_timeout_ms,
)
from windows_mcp.tree import service as tree_service
from windows_mcp.tree.budget import TreeElementBudget
from windows_mcp.tree.cache_utils import CachedControlHelper
from windows_mcp.desktop.service import Desktop

ERROR_TIMEOUT = -2147023436  # 0x800705B4


def _com_error(code: int) -> COMError:
    return COMError(code, "test", (None, None, None, 0, None))


# --- error mapping ---------------------------------------------------------------------------

def test_error_timeout_is_a_typed_timeout():
    assert UIAError.ERROR_TIMEOUT == ERROR_TIMEOUT
    assert isinstance(from_com_error(_com_error(ERROR_TIMEOUT)), UIATimeoutError)


def test_all_timeout_codes_are_recognised():
    for code in (UIAError.UIA_E_TIMEOUT, UIAError.RPC_E_TIMEOUT, UIAError.ERROR_TIMEOUT):
        assert is_timeout_error(code)
    assert not is_timeout_error(UIAError.UIA_E_ELEMENTNOTAVAILABLE)


def test_is_timeout_exception_accepts_raw_and_typed_errors():
    assert is_timeout_exception(_com_error(ERROR_TIMEOUT))
    assert is_timeout_exception(UIATimeoutError(ERROR_TIMEOUT))
    assert not is_timeout_exception(_com_error(UIAError.UIA_E_ELEMENTNOTAVAILABLE))
    assert not is_timeout_exception(UIADeadElementError(UIAError.UIA_E_ELEMENTNOTAVAILABLE))
    assert not is_timeout_exception(ValueError("not a COM error"))


def test_com_hresult_codes_match_win32_definitions():
    # Signed 32-bit values must match their documented WinError.h HRESULT hex codes.
    assert UIAError.RPC_E_SYS_CALL_FAILED == -2147417856  # 0x80010100
    assert UIAError.RPC_E_SYS_CALL_FAILED & 0xFFFFFFFF == 0x80010100
    assert UIAError.RPC_E_ATTEMPTED_MULTITHREAD == -2147417854  # 0x80010102
    assert UIAError.RPC_E_ATTEMPTED_MULTITHREAD.name == "RPC_E_ATTEMPTED_MULTITHREAD"
    assert UIAError.RPC_E_DISCONNECTED == -2147417848  # 0x80010108
    assert UIAError.RPC_E_DISCONNECTED & 0xFFFFFFFF == 0x80010108
    assert UIAError.CO_E_NOTINITIALIZED == -2147221008  # 0x800401F0
    assert UIAError.CO_E_NOTINITIALIZED & 0xFFFFFFFF == 0x800401F0


def test_rpc_e_disconnected_maps_to_dead_element_error():
    rpc_e_disconnected = -2147417848  # 0x80010108
    assert is_dead_element_error(rpc_e_disconnected)
    err = from_com_error(_com_error(rpc_e_disconnected))
    assert isinstance(err, UIADeadElementError)
    assert err.uia_error is UIAError.RPC_E_DISCONNECTED


# --- timeout configuration -------------------------------------------------------------------

def test_uia_timeout_ms_reads_positive_integers():
    assert _uia_timeout_ms("X", 2000, {"X": "750"}) == 750
    assert _uia_timeout_ms("X", 2000, {"X": " 1200 "}) == 1200


def test_uia_timeout_ms_falls_back_on_unset_or_invalid_values():
    for env in ({}, {"X": ""}, {"X": "abc"}, {"X": "0"}, {"X": "-5"}, {"X": "1.5"}):
        assert _uia_timeout_ms("X", 2000, env) == 2000


def test_defaults_are_bounded():
    assert 0 < DEFAULT_UIA_CONNECTION_TIMEOUT_MS <= DEFAULT_UIA_TRANSACTION_TIMEOUT_MS <= 10_000


# --- shared client creation ------------------------------------------------------------------

V1_CLSID = "{ff48dba4-60ef-4201-aa87-54103eef594e}"


def _bare_client():
    client = object.__new__(uia_core._AutomationClient)
    client.UIAutomationCore = SimpleNamespace(
        CUIAutomation8="CUIAutomation8", IUIAutomation2="IUIAutomation2", IUIAutomation="IUIAutomation"
    )
    return client


def test_client_uses_cuiautomation8_with_configured_timeouts():
    created = []

    def create_object(progid, interface):
        created.append((progid, interface))
        return SimpleNamespace(ConnectionTimeout=None, TransactionTimeout=None)

    env = {"WINDOWS_MCP_UIA_CONNECTION_TIMEOUT_MS": "1500", "WINDOWS_MCP_UIA_TRANSACTION_TIMEOUT_MS": "7000"}
    with mock.patch.object(uia_core.comtypes.client, "CreateObject", create_object), \
            mock.patch.dict(os.environ, env):
        client = _bare_client()._create_client()

    assert created == [("CUIAutomation8", "IUIAutomation2")]
    assert (client.ConnectionTimeout, client.TransactionTimeout) == (1500, 7000)


def test_client_defaults_apply_when_env_is_unset():
    with mock.patch.object(uia_core.comtypes.client, "CreateObject",
                           lambda progid, interface: SimpleNamespace()), \
            mock.patch.dict(os.environ, {}, clear=True):
        client = _bare_client()._create_client()

    assert client.ConnectionTimeout == DEFAULT_UIA_CONNECTION_TIMEOUT_MS
    assert client.TransactionTimeout == DEFAULT_UIA_TRANSACTION_TIMEOUT_MS


def test_client_falls_back_to_v1_when_cuiautomation8_fails():
    for failure in (_com_error(-2147221164), OSError("class not registered"), AttributeError("CUIAutomation8")):
        created = []

        def create_object(progid, interface):
            created.append((progid, interface))
            if progid == "CUIAutomation8":
                raise failure
            return "v1-client"

        with mock.patch.object(uia_core.comtypes.client, "CreateObject", create_object):
            assert _bare_client()._create_client() == "v1-client"
        assert created == [("CUIAutomation8", "IUIAutomation2"), (V1_CLSID, "IUIAutomation")]


def test_shared_client_is_built_through_create_client():
    core_module = SimpleNamespace(
        CUIAutomation8="CUIAutomation8", IUIAutomation2="IUIAutomation2", IUIAutomation="IUIAutomation"
    )
    created = []

    def create_object(progid, interface):
        created.append(progid)
        return SimpleNamespace(RawViewWalker="walker")

    with mock.patch.object(uia_core, "safe_get_module", lambda *a, **k: core_module), \
            mock.patch.object(uia_core.comtypes.client, "CreateObject", create_object):
        client = uia_core._AutomationClient()

    assert created == ["CUIAutomation8"]
    assert client.IUIAutomation.TransactionTimeout >= 1
    assert client.ViewWalker == "walker"


# --- cached children -------------------------------------------------------------------------

def _node_whose_cache_build_fails(error):
    fallback_calls = []

    def build_updated_cache(_request):
        raise error

    def get_children():
        fallback_calls.append(1)
        return ["uncached-child"]

    node = SimpleNamespace(Element=SimpleNamespace(BuildUpdatedCache=build_updated_cache), GetChildren=get_children)
    return node, fallback_calls


def test_cached_children_timeout_is_not_paid_again_by_the_fallback():
    node, fallback_calls = _node_whose_cache_build_fails(_com_error(ERROR_TIMEOUT))
    try:
        CachedControlHelper.get_cached_children(node, mock.MagicMock())
    except COMError as e:
        assert is_timeout_exception(e)
    else:
        raise AssertionError("timeout was swallowed")
    assert fallback_calls == []


def test_cached_children_other_errors_still_fall_back():
    node, fallback_calls = _node_whose_cache_build_fails(_com_error(-2147467259))  # E_FAIL
    assert CachedControlHelper.get_cached_children(node, mock.MagicMock()) == ["uncached-child"]
    assert fallback_calls == [1]


# --- tree capture ----------------------------------------------------------------------------

def _bare_tree():
    tree = object.__new__(tree_service.Tree)
    tree.desktop = SimpleNamespace(is_window_browser=lambda node: False)
    tree.element_budget = TreeElementBudget(500)
    return tree


def test_timed_out_window_is_not_retried():
    tree = _bare_tree()
    lookups = []

    def control_from_handle(handle):
        lookups.append(handle)
        return SimpleNamespace(ClassName="Chrome_WidgetWin_1", Name="hung")

    attempts = []

    def get_nodes(handle, is_browser, wait_time=0, use_dom=False):
        attempts.append(handle)
        if handle == 1:
            raise UIATimeoutError(ERROR_TIMEOUT)
        return [], [], [], None

    with mock.patch.object(tree_service, "ControlFromHandle", control_from_handle), \
            mock.patch.object(tree, "get_nodes", get_nodes, create=True), \
            mock.patch.object(tree_service, "sleep") as sleep:
        result = tree.get_window_wise_nodes(windows_handles=[1, 2], active_window_flag=False)

    failed_handles = result[3]
    assert failed_handles == [1]
    assert attempts == [1, 2]          # one attempt for the hung window, the next window still captured
    assert lookups == [1, 2]           # no extra Name lookup into the hung window
    sleep.assert_not_called()          # no backoff


def test_window_that_times_out_before_traversal_is_skipped():
    tree = _bare_tree()

    def control_from_handle(handle):
        if handle == 1:
            raise _com_error(ERROR_TIMEOUT)
        return SimpleNamespace(ClassName="Notepad", Name="ok")

    attempts = []

    def get_nodes(handle, is_browser, wait_time=0, use_dom=False):
        attempts.append(handle)
        return [], [], [], None

    with mock.patch.object(tree_service, "ControlFromHandle", control_from_handle), \
            mock.patch.object(tree, "get_nodes", get_nodes, create=True):
        result = tree.get_window_wise_nodes(windows_handles=[1, 2], active_window_flag=False)

    assert result[3] == [1]
    assert attempts == [2]


def test_other_errors_keep_the_existing_retry_policy():
    tree = _bare_tree()
    attempts = []

    def get_nodes(handle, is_browser, wait_time=0, use_dom=False):
        attempts.append(handle)
        raise RuntimeError("transient")

    # Handle 7 stands for a window that still exists, so its failures are retried.
    with mock.patch.object(tree_service, "ControlFromHandle", lambda h: SimpleNamespace(ClassName="X", Name="x")), \
            mock.patch.object(tree_service.win32gui, "IsWindow", return_value=True), \
            mock.patch.object(tree, "get_nodes", get_nodes, create=True), \
            mock.patch.object(tree_service, "sleep"):
        result = tree.get_window_wise_nodes(windows_handles=[7], active_window_flag=False)

    assert result[3] == [7]
    assert len(attempts) == tree_service.THREAD_MAX_RETRIES + 1


# --- active window ---------------------------------------------------------------------------

def test_active_window_stops_retrying_on_timeout():
    calls = []

    def foreground():
        calls.append(1)
        raise _com_error(ERROR_TIMEOUT)

    fake = SimpleNamespace(
        _UIA_RETRIES=3,
        _UIA_RETRY_SLEEP_MS=0,
        get_windows=lambda: ([], set()),
        get_foreground_window=foreground,
    )
    assert Desktop.get_active_window(fake, windows=[]) is None
    assert len(calls) == 1


def test_active_window_still_retries_transient_errors():
    calls = []

    def foreground():
        calls.append(1)
        raise _com_error(UIAError.RPC_E_CALL_REJECTED)

    fake = SimpleNamespace(
        _UIA_RETRIES=3,
        _UIA_RETRY_SLEEP_MS=0,
        get_windows=lambda: ([], set()),
        get_foreground_window=foreground,
    )
    assert Desktop.get_active_window(fake, windows=[]) is None
    assert len(calls) == 3


# --- window pattern WaitForInputIdle ---------------------------------------------------------


def test_window_pattern_wait_for_input_idle_returns_com_bool():
    from windows_mcp.uia.patterns import WindowPattern

    # comtypes unwraps IUIAutomationWindowPattern::WaitForInputIdle's [out, retval] BOOL
    # (1 = idle reached, 0 = timed out) rather than returning the HRESULT S_OK (0).
    idle = WindowPattern(pattern=SimpleNamespace(WaitForInputIdle=lambda ms: 1))
    timed_out = WindowPattern(pattern=SimpleNamespace(WaitForInputIdle=lambda ms: 0))

    assert idle.WaitForInputIdle(100) is True
    assert timed_out.WaitForInputIdle(100) is False


# --- pattern constructor registration --------------------------------------------------------


def test_create_pattern_supports_selection_pattern2():
    from windows_mcp.uia import controls as uia_controls
    from windows_mcp.uia import patterns as uia_patterns
    from windows_mcp.uia.enums import PatternId
    from windows_mcp.uia.patterns import CreatePattern, PatternConstructors, SelectionPattern2

    sentinel_iface = object()
    queried_com_pattern = SimpleNamespace(CurrentItemCount=7)
    queried_ifaces = []

    def query_interface(iface):
        queried_ifaces.append(iface)
        return queried_com_pattern

    raw_pattern = SimpleNamespace(QueryInterface=query_interface)

    with mock.patch.object(
        uia_patterns,
        "_PatternIdInterfaces",
        {PatternId.SelectionPattern2: sentinel_iface},
    ):
        created = CreatePattern(PatternId.SelectionPattern2, raw_pattern)
        assert isinstance(created, SelectionPattern2)
        assert created.pattern is queried_com_pattern
        assert created.ItemCount == 7
        assert queried_ifaces == [sentinel_iface]

        ctrl = uia_controls.Control.__new__(uia_controls.Control)
        ctrl._element = SimpleNamespace(GetCurrentPattern=lambda pid: raw_pattern)
        ctrl._supportedPatterns = {}
        from_control = ctrl.GetPattern(PatternId.SelectionPattern2)
        assert isinstance(from_control, SelectionPattern2)
        assert ctrl._supportedPatterns[PatternId.SelectionPattern2] is from_control

    assert PatternConstructors[PatternId.SelectionPattern2] is SelectionPattern2


# --- Control.DoubleClick zero-dimension guard ------------------------------------------------


def test_control_double_click_skips_when_bounding_rect_is_empty():
    from windows_mcp.uia import controls as uia_controls
    from windows_mcp.uia.core import Rect

    for empty_rect in (Rect(10, 20, 10, 50), Rect(10, 20, 50, 20), Rect(0, 0, 0, 0)):
        ctrl = uia_controls.Control.__new__(uia_controls.Control)
        with (
            mock.patch.object(
                uia_controls.Control,
                "BoundingRectangle",
                new_callable=mock.PropertyMock,
                return_value=empty_rect,
            ),
            mock.patch.object(uia_controls, "Click") as click_mock,
            mock.patch.object(uia_controls, "MoveTo") as move_mock,
            mock.patch.object(uia_controls, "SetCursorPos") as set_pos_mock,
            mock.patch.object(uia_controls, "GetDoubleClickTime") as dbl_time_mock,
        ):
            assert ctrl.DoubleClick(simulateMove=False) is None

        click_mock.assert_not_called()
        move_mock.assert_not_called()
        set_pos_mock.assert_not_called()
        dbl_time_mock.assert_not_called()


def test_control_double_click_clicks_resolved_inner_position():
    from windows_mcp.uia import controls as uia_controls
    from windows_mcp.uia.core import Rect

    ctrl = uia_controls.Control.__new__(uia_controls.Control)
    with (
        mock.patch.object(
            uia_controls.Control,
            "BoundingRectangle",
            new_callable=mock.PropertyMock,
            return_value=Rect(10, 20, 110, 70),
        ),
        mock.patch.object(uia_controls, "SetCursorPos") as set_pos_mock,
        mock.patch.object(uia_controls, "Click") as click_mock,
        mock.patch.object(uia_controls, "GetDoubleClickTime", return_value=500),
    ):
        ctrl.DoubleClick(simulateMove=False, waitTime=0.1)

    set_pos_mock.assert_called_once_with(60, 45)
    assert click_mock.call_args_list == [
        mock.call(60, 45, 0.25),
        mock.call(60, 45, 0.1),
    ]


# --- GetPixelColor HDC guard & cleanup -------------------------------------------------------


def test_get_pixel_color_returns_clr_invalid_when_get_window_dc_fails():
    import ctypes

    with (
        mock.patch.object(ctypes.windll.user32, "GetWindowDC", return_value=None),
        mock.patch.object(ctypes.windll.gdi32, "GetPixel") as get_pixel_mock,
        mock.patch.object(ctypes.windll.user32, "ReleaseDC") as release_dc_mock,
    ):
        assert uia_core.GetPixelColor(10, 20, 42) == -1

    get_pixel_mock.assert_not_called()
    release_dc_mock.assert_not_called()


def test_get_pixel_color_wraps_64bit_hdc_and_releases_dc_on_error():
    import ctypes
    import pytest

    wide_hdc = 0x100000001
    seen_hdc_args = []

    def fake_get_pixel(hdc_arg, x, y):
        seen_hdc_args.append((hdc_arg, x, y))
        return 0x00332211

    with (
        mock.patch.object(ctypes.windll.user32, "GetWindowDC", return_value=wide_hdc),
        mock.patch.object(ctypes.windll.gdi32, "GetPixel", side_effect=fake_get_pixel),
        mock.patch.object(ctypes.windll.user32, "ReleaseDC", return_value=1) as release_dc_mock,
    ):
        assert uia_core.GetPixelColor(10, 20, 0) == 0x00332211

    assert len(seen_hdc_args) == 1
    assert isinstance(seen_hdc_args[0][0], ctypes.c_void_p)
    assert seen_hdc_args[0][0].value == wide_hdc
    release_dc_mock.assert_called_once()

    with (
        mock.patch.object(ctypes.windll.user32, "GetWindowDC", return_value=wide_hdc),
        mock.patch.object(ctypes.windll.gdi32, "GetPixel", side_effect=OSError("gdi failed")),
        mock.patch.object(ctypes.windll.user32, "ReleaseDC", return_value=1) as release_dc_err_mock,
        pytest.raises(OSError, match="gdi failed"),
    ):
        uia_core.GetPixelColor(10, 20, 0)

    release_dc_err_mock.assert_called_once()
