from _ctypes import COMError
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from windows_mcp.desktop.views import Size
from windows_mcp.tree.budget import TreeElementBudget
from windows_mcp.tree.config import THREAD_MAX_RETRIES
from windows_mcp.tree.service import (
    Tree,
    _excluded_process_names,
    _is_comtypes_variant_ord_typeerror,
    _window_process_name,
)
from windows_mcp.tree.views import BoundingBox, SemanticNode, TreeState
from windows_mcp.uia import ButtonControl, ComboBoxControl, EditControl, PropertyId, Rect


@pytest.fixture
def tree_instance():
    mock_desktop = MagicMock()
    mock_desktop.get_screen_size.return_value = Size(width=1920, height=1080)
    mock_desktop.get_screen_box.return_value = make_box(0, 0, 1920, 1080)
    return Tree(mock_desktop)


def make_box(left: int, top: int, right: int, bottom: int):
    return BoundingBox(
        left=left,
        top=top,
        right=right,
        bottom=bottom,
        width=right - left,
        height=bottom - top,
    )


class TestAppNameCorrection:
    def test_progman(self, tree_instance):
        assert tree_instance.app_name_correction("Progman") == "Desktop"

    def test_shell_traywnd(self, tree_instance):
        assert tree_instance.app_name_correction("Shell_TrayWnd") == "Taskbar"

    def test_shell_secondary_traywnd(self, tree_instance):
        assert tree_instance.app_name_correction("Shell_SecondaryTrayWnd") == "Taskbar"

    def test_popup_window_site_bridge(self, tree_instance):
        assert (
            tree_instance.app_name_correction("Microsoft.UI.Content.PopupWindowSiteBridge")
            == "Context Menu"
        )

    def test_passthrough(self, tree_instance):
        assert tree_instance.app_name_correction("Notepad") == "Notepad"
        assert tree_instance.app_name_correction("Calculator") == "Calculator"


class TestIouBoundingBox:
    def test_full_overlap(self, tree_instance):
        window = Rect(0, 0, 500, 500)
        element = Rect(100, 100, 200, 200)
        result = tree_instance.iou_bounding_box(window, element)
        assert result.left == 100
        assert result.top == 100
        assert result.right == 200
        assert result.bottom == 200
        assert result.width == 100
        assert result.height == 100

    def test_partial_overlap(self, tree_instance):
        window = Rect(0, 0, 150, 150)
        element = Rect(100, 100, 200, 200)
        result = tree_instance.iou_bounding_box(window, element)
        assert result.left == 100
        assert result.top == 100
        assert result.right == 150
        assert result.bottom == 150
        assert result.width == 50
        assert result.height == 50

    def test_no_overlap(self, tree_instance):
        window = Rect(0, 0, 50, 50)
        element = Rect(100, 100, 200, 200)
        result = tree_instance.iou_bounding_box(window, element)
        assert result.width == 0
        assert result.height == 0

    def test_screen_clamping(self, tree_instance):
        # Element extends beyond screen (1920x1080)
        window = Rect(0, 0, 2000, 2000)
        element = Rect(1900, 1060, 2000, 1200)
        result = tree_instance.iou_bounding_box(window, element)
        assert result.left == 1900
        assert result.top == 1060
        assert result.right == 1920
        assert result.bottom == 1080
        assert result.width == 20
        assert result.height == 20

    def test_screen_box_keeps_virtual_screen_origin(self):
        mock_desktop = MagicMock()
        mock_desktop.get_screen_size.return_value = Size(width=3840, height=1080)
        mock_desktop.get_screen_box.return_value = make_box(-1920, 0, 1920, 1080)

        tree = Tree(mock_desktop)
        result = tree.iou_bounding_box(
            Rect(-1920, 0, 0, 1080),
            Rect(-100, 100, 100, 200),
        )

        assert result.left == -100
        assert result.top == 100
        assert result.right == 0
        assert result.bottom == 200


class TestScreenChangeAfterStart:
    """The tree is built once, when the server starts, but the virtual screen can change while
    the server runs: a monitor plugged in or rearranged, an RDP reconnect at another size. A
    capture must clip elements to the screen as it is then, not as it was at startup.
    """

    @pytest.mark.parametrize(
        ("screen", "window", "button", "center"),
        [
            # A second monitor attached to the right of the first one.
            (
                make_box(0, 0, 3840, 1080),
                Rect(1920, 0, 3840, 1080),
                Rect(2400, 100, 2500, 150),
                (2450, 125),
            ),
            # One attached to the left: the virtual screen now starts at a negative x.
            (
                make_box(-1920, 0, 1920, 1080),
                Rect(-1920, 0, 0, 1080),
                Rect(-1000, 100, -900, 150),
                (-950, 125),
            ),
            # A button across the old right edge keeps the part past it.
            (
                make_box(0, 0, 3840, 1080),
                Rect(1880, 0, 3840, 1080),
                Rect(1900, 200, 1960, 250),
                (1930, 225),
            ),
        ],
    )
    def test_capture_clips_to_the_current_screen(self, monkeypatch, screen, window, button, center):
        desktop = MagicMock()
        desktop.get_screen_box.return_value = make_box(0, 0, 1920, 1080)
        tree = Tree(desktop)  # at server start, with one 1920x1080 monitor
        desktop.get_screen_box.return_value = screen  # then the display layout changes

        control = _make_button_child("OK", 0)
        control.CachedBoundingRectangle = button
        monkeypatch.setattr(
            "windows_mcp.tree.service.CachedControlHelper.get_cached_children",
            lambda node, cache_request: [],
        )
        monkeypatch.setattr("windows_mcp.tree.service.AccessibleRoleNames", {43: "PushButton"})

        def walk(self, windows_handles, active_window_flag, use_dom=False):
            nodes = []
            self.tree_traversal(control, window, "Settings", False, nodes, [], [], [])
            return nodes, [], [], [], []

        monkeypatch.setattr(Tree, "get_window_wise_nodes", walk)

        state = tree.get_state(None, [0x1234])

        [node] = state.interactive_nodes
        assert (node.center.x, node.center.y) == center
        assert state.root_node.bounding_box == screen


def _type_error_from(filename: str) -> TypeError:
    namespace = {}
    code = compile("def trigger():\n    ord('hello')\n", filename, "exec")
    exec(code, namespace)

    with pytest.raises(TypeError) as exc_info:
        namespace["trigger"]()

    return exc_info.value


class TestComtypesVariantOrdTypeError:
    def test_matches_comtypes_automation_traceback(self):
        error = _type_error_from(
            "C:/Python313/Lib/site-packages/comtypes/automation.py",
        )

        assert _is_comtypes_variant_ord_typeerror(error) is True

    def test_rejects_same_message_from_non_comtypes_traceback(self):
        error = _type_error_from(
            "C:/QA_Automation/Windows-MCP-PR/tests/helpers/fake_source.py",
        )

        assert _is_comtypes_variant_ord_typeerror(error) is False


class TestTreeTraversal:
    def test_unnamed_interactive_control_does_not_add_semantic_child(
        self, tree_instance, monkeypatch
    ):
        child = MagicMock()
        child.CachedIsOffscreen = False
        child.CachedControlTypeName = "ButtonControl"
        child.CachedIsControlElement = True
        child.CachedBoundingRectangle = Rect(10, 10, 110, 60)
        child.CachedIsEnabled = True
        child.CachedHasKeyboardFocus = False
        child.CachedName = "   "
        child.CachedLocalizedControlType = "button"
        child.CachedAcceleratorKey = ""
        child.GetCachedPropertyValue.return_value = 43

        semantic_root = SemanticNode(
            control_type="Window",
            element_type="window",
            name="Window",
            window_name="Window",
        )

        monkeypatch.setattr(
            "windows_mcp.tree.service.CachedControlHelper.get_cached_children",
            lambda node, cache_request: [],
        )
        monkeypatch.setattr(
            "windows_mcp.tree.service.random_point_within_bounding_box",
            lambda box, scale_factor: (60, 35),
        )
        monkeypatch.setattr("windows_mcp.tree.service.AccessibleRoleNames", {43: "PushButton"})

        interactive_nodes = []
        tree_instance.tree_traversal(
            child,
            Rect(0, 0, 200, 200),
            "Window",
            False,
            interactive_nodes,
            [],
            [],
            [],
            current_semantic_node=semantic_root,
        )

        assert interactive_nodes == []
        assert semantic_root.children == []

    @staticmethod
    def _scroll_points(tree_instance, monkeypatch, box):
        """Return the points of 50 captures of a scroll area in a window that is as large."""
        area = MagicMock()
        area.CachedIsOffscreen = False
        area.CachedControlTypeName = "PaneControl"
        area.CachedIsControlElement = True
        area.CachedBoundingRectangle = area.BoundingRectangle = box
        area.CachedIsEnabled = True
        area.CachedIsKeyboardFocusable = False
        area.CachedName = "Messages"
        area.CachedLocalizedControlType = "pane"
        area.GetCachedPattern.return_value = MagicMock(
            VerticallyScrollable=True,
            VerticalScrollPercent=0.0,
            HorizontallyScrollable=False,
        )
        monkeypatch.setattr(
            "windows_mcp.tree.service.CachedControlHelper.get_cached_children",
            lambda node, cache_request: [],
        )
        scrollable_nodes = []
        for _ in range(50):
            tree_instance.tree_traversal(area, box, "Chat", False, [], scrollable_nodes, [], [])
        return [(node.center.x, node.center.y) for node in scrollable_nodes]

    def test_scroll_area_past_the_edge_of_the_screen_gets_a_point_on_it(
        self, tree_instance, monkeypatch
    ):
        points = self._scroll_points(tree_instance, monkeypatch, Rect(1670, 900, 2420, 1500))

        assert len(points) == 50
        assert all(1670 <= x < 1920 and 900 <= y < 1080 for x, y in points)

    def test_scroll_area_off_the_screen_is_left_out(self, tree_instance, monkeypatch):
        assert self._scroll_points(tree_instance, monkeypatch, Rect(2000, 100, 2600, 600)) == []

    def test_stale_uia_subtree_is_pruned(self, tree_instance):
        class StaleNode:
            @property
            def CachedIsOffscreen(self):
                raise COMError(
                    -2147220991,
                    "An event was unable to invoke any of the subscribers",
                    (None, None, None, 0, None),
                )

        tree_instance.tree_traversal(
            StaleNode(),
            Rect(0, 0, 200, 200),
            "Window",
            False,
            [],
            [],
            [],
            [],
        )

    @pytest.mark.parametrize(
        ("selected_text", "endpoint_comparison", "expected_token"),
        [("wor", 1, '[selected:"wor"]'), ("hello world", 0, "[selected:all]")],
    )
    def test_text_selection_reaches_the_semantic_tree(
        self, tree_instance, monkeypatch, selected_text, endpoint_comparison, expected_token
    ):
        """The walk records an edit's text selection; the rendered UI tree must show it."""
        selected_range = MagicMock()
        selected_range.GetText.return_value = selected_text
        # Compared with DocumentRange, 0 means the selection reaches that end of the document.
        selected_range.CompareEndpoints.return_value = endpoint_comparison
        text_pattern = MagicMock()
        text_pattern.GetSelection.return_value = [selected_range]

        edit = MagicMock(spec=EditControl)
        edit.CachedIsOffscreen = False
        edit.CachedControlTypeName = "EditControl"
        edit.CachedIsControlElement = True
        edit.CachedBoundingRectangle = Rect(10, 10, 410, 50)
        edit.CachedIsEnabled = True
        edit.CachedHasKeyboardFocus = True
        edit.CachedName = "Search"
        edit.CachedLocalizedControlType = "edit"
        edit.CachedAcceleratorKey = ""
        edit.CachedHelpText = ""
        edit.CachedIsPassword = False
        edit.GetAllWordBoundingBoxes.return_value = []
        edit.GetPattern.return_value = text_pattern
        cached_values = {
            PropertyId.LegacyIAccessibleRoleProperty: 42,
            PropertyId.LegacyIAccessibleValueProperty: "hello world",
        }
        edit.GetCachedPropertyValue.side_effect = cached_values.get

        root = SemanticNode(control_type="Desktop", element_type="desktop", name="Desktop")
        window = SemanticNode(
            control_type="Window", element_type="window", name="Notepad", window_name="Notepad"
        )
        root.add_child(window)

        monkeypatch.setattr(
            "windows_mcp.tree.service.CachedControlHelper.get_cached_children",
            lambda node, cache_request: [],
        )
        monkeypatch.setattr("windows_mcp.tree.service.AccessibleRoleNames", {42: "Text"})

        tree_instance.tree_traversal(
            edit,
            Rect(0, 0, 500, 100),
            "Notepad",
            False,
            [],
            [],
            [],
            [],
            current_semantic_node=window,
        )

        line = TreeState(semantic_tree_root=root).semantic_tree_to_string().splitlines()[-1]
        assert line.endswith(
            '(210,30) edit "Search"  [action: fill]  [focused]  [value:"hello world"]  '
            + expected_token
        )

    @pytest.mark.parametrize("is_selected", [True, False])
    @pytest.mark.parametrize(
        ("control_type_name", "localized_control_type", "role", "role_name", "action"),
        [
            ("RadioButtonControl", "radio button", 45, "RadioButton", "select"),
            ("TabItemControl", "tab item", 37, "PageTab", "click"),
            ("ListItemControl", "list item", 34, "ListItem", "click"),
            ("TreeItemControl", "tree item", 36, "OutlineItem", "click"),
        ],
    )
    def test_selected_item_is_marked_in_the_semantic_tree(
        self,
        tree_instance,
        monkeypatch,
        control_type_name,
        localized_control_type,
        role,
        role_name,
        action,
        is_selected,
    ):
        """Only the chosen radio button, tab or list/tree item is marked [selected]."""
        item = MagicMock()
        item.CachedIsOffscreen = False
        item.CachedControlTypeName = control_type_name
        item.CachedIsControlElement = True
        item.CachedBoundingRectangle = Rect(10, 10, 110, 40)
        item.CachedIsEnabled = True
        item.CachedIsKeyboardFocusable = True
        item.CachedHasKeyboardFocus = False
        item.CachedName = "Dark"
        item.CachedLocalizedControlType = localized_control_type
        item.CachedAcceleratorKey = ""
        item.CachedHelpText = ""
        # The walk reads the role and IsSelected from its cache.
        cached_values = {
            PropertyId.LegacyIAccessibleRoleProperty: role,
            PropertyId.SelectionItemIsSelectedProperty: is_selected,
        }
        item.GetCachedPropertyValue.side_effect = cached_values.get

        root = SemanticNode(control_type="Desktop", element_type="desktop", name="Desktop")
        window = SemanticNode(
            control_type="Window", element_type="window", name="Settings", window_name="Settings"
        )
        root.add_child(window)

        monkeypatch.setattr(
            "windows_mcp.tree.service.CachedControlHelper.get_cached_children",
            lambda node, cache_request: [],
        )
        monkeypatch.setattr("windows_mcp.tree.service.AccessibleRoleNames", {role: role_name})

        tree_instance.tree_traversal(
            item,
            Rect(0, 0, 500, 100),
            "Settings",
            False,
            [],
            [],
            [],
            [],
            current_semantic_node=window,
        )

        line = TreeState(semantic_tree_root=root).semantic_tree_to_string().splitlines()[-1]
        expected = f'(60,25) {localized_control_type} "Dark"  [action: {action}]'
        assert line.endswith(expected + ("  [selected]" if is_selected else ""))

    @pytest.mark.parametrize(
        "help_text", ["Save the file", "Сохранить файл", "Öffnet die Übersicht"]
    )
    def test_help_text_keeps_letters_outside_english(self, tree_instance, monkeypatch, help_text):
        button = MagicMock(spec=ButtonControl)
        button.CachedIsOffscreen = False
        button.CachedControlTypeName = "ButtonControl"
        button.CachedIsControlElement = True
        button.CachedBoundingRectangle = Rect(10, 10, 110, 40)
        button.CachedIsEnabled = True
        button.CachedIsKeyboardFocusable = True
        button.CachedHasKeyboardFocus = False
        button.CachedName = "Toolbar button"
        button.CachedLocalizedControlType = "button"
        button.CachedAcceleratorKey = ""
        button.CachedHelpText = help_text
        button.GetCachedPropertyValue.side_effect = {
            PropertyId.LegacyIAccessibleRoleProperty: 43
        }.get
        monkeypatch.setattr(
            "windows_mcp.tree.service.CachedControlHelper.get_cached_children",
            lambda node, cache_request: [],
        )
        monkeypatch.setattr("windows_mcp.tree.service.AccessibleRoleNames", {43: "PushButton"})

        interactive_nodes = []
        tree_instance.tree_traversal(
            button, Rect(0, 0, 500, 100), "Editor", False, interactive_nodes, [], [], []
        )

        assert interactive_nodes[0].metadata["help_text"] == help_text

    def test_combobox_records_can_select_multiple_and_is_selection_required_separately(
        self, tree_instance, monkeypatch
    ):
        combo = MagicMock(spec=ComboBoxControl)
        combo.CachedIsOffscreen = False
        combo.CachedControlTypeName = "ComboBoxControl"
        combo.CachedIsControlElement = True
        combo.CachedBoundingRectangle = Rect(10, 10, 210, 50)
        combo.CachedIsEnabled = True
        combo.CachedIsKeyboardFocusable = True
        combo.CachedHasKeyboardFocus = False
        combo.CachedName = "Theme"
        combo.CachedLocalizedControlType = "combo box"
        combo.CachedAcceleratorKey = ""
        combo.CachedHelpText = ""
        cached_values = {
            PropertyId.LegacyIAccessibleRoleProperty: 46,
            PropertyId.LegacyIAccessibleValueProperty: "Dark",
            PropertyId.SelectionCanSelectMultipleProperty: True,
            PropertyId.SelectionIsSelectionRequiredProperty: False,
        }
        combo.GetCachedPropertyValue.side_effect = cached_values.get

        monkeypatch.setattr(
            "windows_mcp.tree.service.CachedControlHelper.get_cached_children",
            lambda node, cache_request: [],
        )
        monkeypatch.setattr("windows_mcp.tree.service.AccessibleRoleNames", {46: "ComboBox"})

        interactive_nodes = []
        tree_instance.tree_traversal(
            combo,
            Rect(0, 0, 500, 100),
            "Settings",
            False,
            interactive_nodes,
            [],
            [],
            [],
        )

        assert len(interactive_nodes) == 1
        assert interactive_nodes[0].metadata["can_select_multiple"] is True
        assert interactive_nodes[0].metadata["is_selection_required"] is False

        # If SelectionIsSelectionRequiredProperty raises, can_select_multiple must not leak into it.
        def _raise_on_required(prop_id):
            if prop_id == PropertyId.SelectionIsSelectionRequiredProperty:
                raise COMError(-2147467259, "E_FAIL", (None, None, None, 0, None))
            return cached_values.get(prop_id)

        combo.GetCachedPropertyValue.side_effect = _raise_on_required
        interactive_nodes_err = []
        tree_instance.tree_traversal(
            combo,
            Rect(0, 0, 500, 100),
            "Settings",
            False,
            interactive_nodes_err,
            [],
            [],
            [],
        )

        assert len(interactive_nodes_err) == 1
        assert interactive_nodes_err[0].metadata["can_select_multiple"] is True
        assert "is_selection_required" not in interactive_nodes_err[0].metadata

    @pytest.mark.parametrize("is_dom", [False, True], ids=["window", "web page"])
    def test_field_scrolled_out_of_view_is_not_listed_at_the_origin(
        self, tree_instance, monkeypatch, is_dom
    ):
        """The walk keeps edit fields that UIA reports off-screen. One scrolled below its window,
        or below the visible part of its page, has nothing on screen: clipped, its box is empty
        and its center (0,0), where Click and Type with its label would go. One on screen stays.
        """
        name_field = _make_edit_child("Name", Rect(10, 10, 410, 50))
        comment_field = _make_edit_child("Comment", Rect(10, 900, 410, 940))
        form = _make_pane_parent()
        children = {id(form): [name_field, comment_field]}
        monkeypatch.setattr(
            "windows_mcp.tree.service.CachedControlHelper.get_cached_children",
            lambda node, cache_request: children.get(id(node), []),
        )
        monkeypatch.setattr("windows_mcp.tree.service.AccessibleRoleNames", {42: "Text"})

        root = SemanticNode(control_type="Desktop", element_type="desktop", name="Desktop")
        window = SemanticNode(
            control_type="Window", element_type="window", name="Feedback", window_name="Feedback"
        )
        root.add_child(window)
        if is_dom:
            tree_instance.dom_bounding_box = make_box(0, 0, 800, 600)  # the visible page
        interactive_nodes, dom_interactive_nodes = [], []

        tree_instance.tree_traversal(
            form,
            Rect(0, 0, 800, 600),
            "Feedback",
            is_dom,  # is_browser: a page is walked in a browser window
            interactive_nodes,
            [],
            dom_interactive_nodes,
            [],
            is_dom=is_dom,
            current_semantic_node=None if is_dom else window,
        )

        listed = dom_interactive_nodes if is_dom else interactive_nodes
        assert [(node.name, node.center.to_string()) for node in listed] == [("Name", "(210,30)")]
        if not is_dom:
            assert TreeState(semantic_tree_root=root).semantic_tree_to_string().splitlines() == [
                "desktop",
                '    └── window "Feedback"',
                '        └── (210,30) edit "Name"  [action: fill]',
            ]

    def test_tree_lines_show_the_labels_of_the_listed_elements(self, tree_instance, monkeypatch):
        """Each element the walk lists shows its label in the tree: its place in
        interactive_nodes, which holds an edit's word nodes too, or for a scrollable pane its
        place after them. Click(label=N) and the annotated screenshot use the same numbers."""
        edit = MagicMock(spec=EditControl)
        edit.CachedIsOffscreen = False
        edit.CachedControlTypeName = "EditControl"
        edit.CachedIsControlElement = True
        edit.CachedBoundingRectangle = Rect(10, 70, 410, 110)
        edit.CachedIsEnabled = True
        edit.CachedHasKeyboardFocus = False
        edit.CachedName = "Notes"
        edit.CachedLocalizedControlType = "edit"
        edit.CachedAcceleratorKey = ""
        edit.CachedHelpText = ""
        edit.CachedIsPassword = False
        edit.GetAllWordBoundingBoxes.return_value = [
            ("hello", [Rect(20, 80, 60, 100)]),
            ("world", [Rect(70, 80, 110, 100)]),
        ]
        edit.GetPattern.return_value = None
        cached_values = {
            PropertyId.LegacyIAccessibleRoleProperty: 42,
            PropertyId.LegacyIAccessibleValueProperty: "hello world",
        }
        edit.GetCachedPropertyValue.side_effect = cached_values.get
        save = _make_button_child("Save", 10)
        pane = _make_pane_parent()
        pane.CachedName = "Editor"
        pane.CachedAutomationId = ""
        pane.CachedLocalizedControlType = "pane"
        pane.CachedHasKeyboardFocus = False
        pane.GetCachedPattern.return_value = SimpleNamespace(
            VerticallyScrollable=True,
            HorizontallyScrollable=False,
            VerticalScrollPercent=0.0,
            HorizontalScrollPercent=0,
        )
        children = {id(pane): [save, edit]}
        monkeypatch.setattr(
            "windows_mcp.tree.service.CachedControlHelper.get_cached_children",
            lambda node, cache_request: children.get(id(node), []),
        )
        monkeypatch.setattr(
            "windows_mcp.tree.service.random_point_within_bounding_box",
            lambda box, scale_factor: (250, 250),
        )
        monkeypatch.setattr(
            "windows_mcp.tree.service.AccessibleRoleNames", {42: "Text", 43: "PushButton"}
        )
        monkeypatch.delenv("WINDOWS_MCP_MERGE_WORD_NODES", raising=False)

        root = SemanticNode(control_type="Desktop", element_type="desktop", name="Desktop")
        window = SemanticNode(
            control_type="Window", element_type="window", name="Notepad", window_name="Notepad"
        )
        root.add_child(window)
        interactive_nodes, scrollable_nodes = [], []

        tree_instance.tree_traversal(
            pane,
            Rect(0, 0, 500, 500),
            "Notepad",
            False,
            interactive_nodes,
            scrollable_nodes,
            [],
            [],
            current_semantic_node=window,
        )

        listed = [node.name for node in interactive_nodes + scrollable_nodes]
        assert listed == ["Notes", "hello", "world", "Save", "Editor"]
        tree_state = TreeState(
            interactive_nodes=interactive_nodes,
            scrollable_nodes=scrollable_nodes,
            semantic_tree_root=root,
        )
        assert tree_state.semantic_tree_to_string().splitlines() == [
            "desktop",
            '    └── window "Notepad"',
            '        ├── [#4] (250,250) pane "Editor"  [action: click]  [v:0.0%]',
            '        ├── [#0] (210,90) edit "Notes"  [action: fill]  [value:"hello world"]',
            '        ├── [#1] (40,90) word "hello"  [action: click]',
            '        ├── [#2] (90,90) word "world"  [action: click]',
            '        └── [#3] (30,35) button "Save"  [action: click]',
        ]


def _make_edit_child(name: str, rect: Rect) -> MagicMock:
    child = MagicMock()
    child.CachedIsOffscreen = True  # as UIA reports a field scrolled out of view
    child.CachedControlTypeName = "EditControl"
    child.CachedIsControlElement = True
    child.CachedBoundingRectangle = rect
    child.CachedIsEnabled = True
    child.CachedHasKeyboardFocus = False
    child.CachedName = child.Name = name
    child.CachedLocalizedControlType = "edit"
    child.CachedAcceleratorKey = ""
    child.CachedHelpText = ""
    child.GetCachedPropertyValue.return_value = 42
    return child


def _make_button_child(name: str, left: int) -> MagicMock:
    child = MagicMock()
    child.CachedIsOffscreen = False
    child.CachedControlTypeName = "ButtonControl"
    child.CachedIsControlElement = True
    child.CachedBoundingRectangle = Rect(left, 10, left + 40, 60)
    child.CachedIsEnabled = True
    child.CachedHasKeyboardFocus = False
    child.CachedName = name
    child.CachedLocalizedControlType = "button"
    child.CachedAcceleratorKey = ""
    child.CachedHelpText = ""
    child.GetCachedPropertyValue.return_value = 43
    return child


def _make_text_child(text: str, left: int) -> MagicMock:
    child = MagicMock()
    child.CachedIsOffscreen = False
    child.CachedControlTypeName = "TextControl"
    child.CachedIsControlElement = True
    child.CachedBoundingRectangle = Rect(left, 10, left + 40, 60)
    child.CachedIsEnabled = True
    child.CachedIsKeyboardFocusable = False
    child.CachedName = text
    return child


def _make_pane_parent() -> MagicMock:
    parent = MagicMock()
    parent.CachedIsOffscreen = False
    parent.CachedControlTypeName = "PaneControl"
    parent.CachedIsControlElement = True
    parent.CachedBoundingRectangle = Rect(0, 0, 500, 500)
    parent.CachedIsEnabled = True
    parent.CachedIsKeyboardFocusable = False
    parent.CachedName = ""
    # Disable the scrollable-container branch — irrelevant to this test and
    # would otherwise call random_point_within_bounding_box on an unconfigured mock.
    parent.GetCachedPattern.return_value = None
    return parent


class TestPerCallElementBudget:
    """Snapshot passes a budget for one capture; the environment stays the fallback."""

    def test_get_state_uses_the_requested_limit(self, tree_instance):
        state = tree_instance.get_state(None, [], max_tree_elements=3)

        assert tree_instance.element_budget.limit == 3
        assert state.element_limit == 3

    def test_get_state_uses_the_environment_without_a_request(self, tree_instance, monkeypatch):
        monkeypatch.setenv("WINDOWS_MCP_MAX_TREE_ELEMENTS", "7")

        assert tree_instance.get_state(None, []).element_limit == 7

    def test_get_state_rejects_a_zero_limit(self, tree_instance):
        with pytest.raises(ValueError):
            tree_instance.get_state(None, [], max_tree_elements=0)


class TestElementBudgetStopsTraversal:
    """A huge flat list/grid (e.g. thousands of UIA rows) must not be walked in full —
    see budget.py. These tests exercise the wiring in tree_traversal / get_window_wise_nodes.
    """

    def test_stops_appending_and_recursing_once_budget_exhausted(
        self, tree_instance, monkeypatch
    ):
        parent = _make_pane_parent()
        children = [_make_button_child(f"btn{i}", 10 * i) for i in range(5)]

        def fake_get_children(node, cache_request):
            return children if node is parent else []

        monkeypatch.setattr(
            "windows_mcp.tree.service.CachedControlHelper.get_cached_children",
            fake_get_children,
        )
        monkeypatch.setattr("windows_mcp.tree.service.AccessibleRoleNames", {43: "PushButton"})

        tree_instance.element_budget = TreeElementBudget(limit=3)

        interactive_nodes = []
        tree_instance.tree_traversal(
            parent,
            Rect(0, 0, 500, 500),
            "Window",
            False,
            interactive_nodes,
            [],
            [],
            [],
        )

        assert len(interactive_nodes) == 3
        assert tree_instance.element_budget.truncated is True
        assert tree_instance.element_budget.count == 3

    def test_all_elements_captured_when_under_budget(self, tree_instance, monkeypatch):
        parent = _make_pane_parent()
        children = [_make_button_child(f"btn{i}", 10 * i) for i in range(5)]

        def fake_get_children(node, cache_request):
            return children if node is parent else []

        monkeypatch.setattr(
            "windows_mcp.tree.service.CachedControlHelper.get_cached_children",
            fake_get_children,
        )
        monkeypatch.setattr("windows_mcp.tree.service.AccessibleRoleNames", {43: "PushButton"})

        tree_instance.element_budget = TreeElementBudget(limit=10)

        interactive_nodes = []
        tree_instance.tree_traversal(
            parent,
            Rect(0, 0, 500, 500),
            "Window",
            False,
            interactive_nodes,
            [],
            [],
            [],
        )

        assert len(interactive_nodes) == 5
        assert tree_instance.element_budget.truncated is False

    def test_dom_informative_text_nodes_consume_budget(self, tree_instance, monkeypatch):
        # Text-heavy DOM pages must not bypass the budget just because the nodes
        # are informative rather than interactive — see PR review finding on
        # unbudgeted `dom_informative_nodes.append(TextElementNode(...))`.
        parent = _make_pane_parent()
        children = [_make_text_child(f"paragraph {i}", 10 * i) for i in range(5)]

        def fake_get_children(node, cache_request):
            return children if node is parent else []

        monkeypatch.setattr(
            "windows_mcp.tree.service.CachedControlHelper.get_cached_children",
            fake_get_children,
        )

        tree_instance.element_budget = TreeElementBudget(limit=3)

        dom_informative_nodes = []
        tree_instance.tree_traversal(
            parent,
            Rect(0, 0, 500, 500),
            "Window",
            True,
            [],
            [],
            [],
            dom_informative_nodes,
            is_dom=True,
        )

        assert len(dom_informative_nodes) == 3
        assert tree_instance.element_budget.truncated is True
        assert tree_instance.element_budget.count == 3

    def test_get_window_wise_nodes_skips_remaining_windows_once_exhausted(
        self, tree_instance, monkeypatch
    ):
        tree_instance.element_budget = TreeElementBudget(limit=1)
        tree_instance.element_budget.try_consume(1)
        assert tree_instance.element_budget.exhausted is True

        # `tree_instance.desktop` is a weakref.proxy to a mock that only lives for the
        # duration of the fixture — swap in a plain, still-alive mock before touching it.
        live_desktop = MagicMock()
        live_desktop.is_window_browser.return_value = False
        tree_instance.desktop = live_desktop

        calls = []
        monkeypatch.setattr(
            "windows_mcp.tree.service.ControlFromHandle",
            lambda handle: MagicMock(ClassName="SomeWindow", Name="Some Window"),
        )

        def fake_get_nodes(self, handle, is_browser=False, wait_time=0, use_dom=False):
            calls.append(handle)
            return ([], [], [], None)

        monkeypatch.setattr(Tree, "get_nodes", fake_get_nodes)

        tree_instance.get_window_wise_nodes(
            windows_handles=[111, 222, 333], active_window_flag=False
        )

        assert calls == []


def _with_runtime_id(control: MagicMock, runtime_id: tuple[int, ...]) -> MagicMock:
    """Report `runtime_id` from the cached RuntimeId property, keeping the role default."""

    def get_cached_property(property_id):
        if property_id == PropertyId.RuntimeIdProperty:
            return list(runtime_id)
        return 43

    control.GetCachedPropertyValue.side_effect = get_cached_property
    return control


class TestCyclicRuntimeIdGuard:
    """A provider can hand back a child whose RuntimeId equals one of its own ancestors.

    The element budget cannot bound that walk, because a cyclic pane appends no output
    nodes and so never trips the limit — see budget.py.
    """

    def test_unbounded_cycle_terminates_without_losing_its_siblings(
        self, tree_instance, monkeypatch
    ):
        """The reported shape: a pane keeps handing back a child carrying its own id.

        Unguarded this recurses until RecursionError and Snapshot never returns.
        """
        select = _with_runtime_id(_make_pane_parent(), (1, 100))
        echo = _with_runtime_id(_make_pane_parent(), (1, 100))
        option = _with_runtime_id(_make_button_child("option", 60), (1, 200))

        def fake_get_children(node, cache_request):
            if node is select:
                return [echo, option]
            if node is echo:
                return [echo]
            return []

        monkeypatch.setattr(
            "windows_mcp.tree.service.CachedControlHelper.get_cached_children",
            fake_get_children,
        )
        monkeypatch.setattr("windows_mcp.tree.service.AccessibleRoleNames", {43: "PushButton"})

        interactive_nodes = []
        tree_instance.tree_traversal(
            select,
            Rect(0, 0, 500, 500),
            "Window",
            False,
            interactive_nodes,
            [],
            [],
            [],
        )

        assert {node.name for node in interactive_nodes} == {"option"}

    def test_repeated_id_in_separate_branches_is_not_cut(self, tree_instance, monkeypatch):
        """Siblings may legitimately share an id; only an ancestor repeat is a cycle."""
        parent = _with_runtime_id(_make_pane_parent(), (1, 100))
        first = _with_runtime_id(_make_pane_parent(), (1, 200))
        second = _with_runtime_id(_make_pane_parent(), (1, 200))
        first_child = _with_runtime_id(_make_button_child("first", 10), (1, 300))
        second_child = _with_runtime_id(_make_button_child("second", 60), (1, 301))

        def fake_get_children(node, cache_request):
            if node is parent:
                return [first, second]
            if node is first:
                return [first_child]
            if node is second:
                return [second_child]
            return []

        monkeypatch.setattr(
            "windows_mcp.tree.service.CachedControlHelper.get_cached_children",
            fake_get_children,
        )
        monkeypatch.setattr("windows_mcp.tree.service.AccessibleRoleNames", {43: "PushButton"})

        interactive_nodes = []
        tree_instance.tree_traversal(
            parent,
            Rect(0, 0, 500, 500),
            "Window",
            False,
            interactive_nodes,
            [],
            [],
            [],
        )

        assert {node.name for node in interactive_nodes} == {"first", "second"}

    def test_unreadable_runtime_id_leaves_traversal_unchanged(self, tree_instance, monkeypatch):
        """Providers that expose no usable RuntimeId keep walking exactly as before."""
        parent = _make_pane_parent()
        children = [_make_button_child(f"btn{i}", 10 * i) for i in range(5)]

        def fake_get_children(node, cache_request):
            return children if node is parent else []

        monkeypatch.setattr(
            "windows_mcp.tree.service.CachedControlHelper.get_cached_children",
            fake_get_children,
        )
        monkeypatch.setattr("windows_mcp.tree.service.AccessibleRoleNames", {43: "PushButton"})

        interactive_nodes = []
        tree_instance.tree_traversal(
            parent,
            Rect(0, 0, 500, 500),
            "Window",
            False,
            interactive_nodes,
            [],
            [],
            [],
        )

        assert len(interactive_nodes) == 5


def _traversal_recorder(
    tree_instance, monkeypatch, process_names, excluded, forbidden_uia=frozenset()
):
    """Wire the stubs shared by the `WINDOWS_MCP_EXCLUDE_PROCESSES` tests.

    Args:
        tree_instance: The `Tree` fixture under test.
        monkeypatch: The pytest `monkeypatch` fixture.
        process_names: Mapping of HWND to the process name a lookup should report;
            a missing key resolves to None, mirroring an unresolvable owner.
        excluded: Value for `WINDOWS_MCP_EXCLUDE_PROCESSES`, or None to leave it unset.
        forbidden_uia: Handles whose accessibility provider must never be entered.
            Any invocation of `ControlFromHandle` for them is recorded and then
            raises.

    Returns:
        A namespace with the handles passed to `get_nodes` (`traversed`), every
        handle `ControlFromHandle` was invoked for (`uia_attempts` — the entry
        point into a window's accessibility provider), and the handles whose
        process name was resolved (`lookups`).
    """
    live_desktop = MagicMock()
    live_desktop.is_window_browser.return_value = False
    # `tree_instance.desktop` is a weakref.proxy to a mock that only lives for the
    # duration of the fixture — swap in a plain, still-alive mock before touching it.
    tree_instance.desktop = live_desktop

    if excluded is None:
        monkeypatch.delenv("WINDOWS_MCP_EXCLUDE_PROCESSES", raising=False)
    else:
        monkeypatch.setenv("WINDOWS_MCP_EXCLUDE_PROCESSES", excluded)

    lookups = []

    def fake_window_process_name(handle):
        lookups.append(handle)
        return process_names.get(handle)

    monkeypatch.setattr("windows_mcp.tree.service._window_process_name", fake_window_process_name)

    uia_attempts = []

    def fake_control_from_handle(handle):
        # Recorded *before* the forbidden check: get_window_wise_nodes wraps this
        # call in a broad `except Exception`, so a raise on its own would be
        # swallowed and a forbidden handle would leave no trace in the test.
        uia_attempts.append(handle)
        if handle in forbidden_uia:
            raise AssertionError(f"UIA touched excluded process (handle {handle})")
        return MagicMock(ClassName="SomeWindow", Name="Some Window")

    monkeypatch.setattr("windows_mcp.tree.service.ControlFromHandle", fake_control_from_handle)

    traversed = []

    def fake_get_nodes(self, handle, is_browser=False, wait_time=0, use_dom=False):
        traversed.append(handle)
        return ([], [], [], None)

    monkeypatch.setattr(Tree, "get_nodes", fake_get_nodes)

    return SimpleNamespace(traversed=traversed, uia_attempts=uia_attempts, lookups=lookups)


class TestExcludedProcessNames:
    """Parsing and normalization of `WINDOWS_MCP_EXCLUDE_PROCESSES`."""

    def test_unset_yields_no_exclusions(self):
        assert _excluded_process_names({}) == set()

    def test_blank_entries_are_ignored(self):
        assert _excluded_process_names({"WINDOWS_MCP_EXCLUDE_PROCESSES": "  ,  ,"}) == set()

    def test_strips_whitespace_and_casefolds(self):
        parsed = _excluded_process_names(
            {"WINDOWS_MCP_EXCLUDE_PROCESSES": " Code.exe , CURSOR.EXE ,, "}
        )

        assert parsed == {"code.exe", "cursor.exe"}

    def test_duplicate_names_are_harmless(self):
        parsed = _excluded_process_names(
            {"WINDOWS_MCP_EXCLUDE_PROCESSES": "Code.exe,code.exe,CODE.EXE"}
        )

        assert parsed == {"code.exe"}


class TestWindowProcessName:
    """HWND -> process name is resolved without going through UI Automation."""

    def test_returns_the_owning_process_name(self, monkeypatch):
        monkeypatch.setattr(
            "windows_mcp.tree.service.win32process.GetWindowThreadProcessId",
            lambda handle: (1234, 4242),
        )
        process = MagicMock()
        process.name.return_value = "Code.exe"
        monkeypatch.setattr("windows_mcp.tree.service.Process", lambda pid: process)

        assert _window_process_name(100) == "Code.exe"

    def test_returns_none_without_a_pid(self, monkeypatch):
        monkeypatch.setattr(
            "windows_mcp.tree.service.win32process.GetWindowThreadProcessId",
            lambda handle: (1234, 0),
        )

        assert _window_process_name(100) is None

    def test_returns_none_when_the_lookup_raises(self, monkeypatch):
        def explode(handle):
            raise OSError("process is gone")

        monkeypatch.setattr(
            "windows_mcp.tree.service.win32process.GetWindowThreadProcessId", explode
        )

        assert _window_process_name(100) is None


class TestProcessExclusion:
    """`WINDOWS_MCP_EXCLUDE_PROCESSES` keeps UIA out of the listed processes (#383)."""

    def test_unset_env_traverses_every_window_unchanged(self, tree_instance, monkeypatch):
        recorded = _traversal_recorder(
            tree_instance,
            monkeypatch,
            process_names={100: "Code.exe", 200: "notepad.exe"},
            excluded=None,
        )

        tree_instance.get_window_wise_nodes(windows_handles=[100, 200], active_window_flag=False)

        assert recorded.traversed == [100, 200]
        assert recorded.uia_attempts == [100, 200]
        # Unset means no process lookup is attempted at all — no added per-window cost.
        assert recorded.lookups == []

    def test_excluded_process_is_skipped(self, tree_instance, monkeypatch):
        recorded = _traversal_recorder(
            tree_instance,
            monkeypatch,
            process_names={100: "Code.exe"},
            excluded="Code.exe",
            forbidden_uia={100},
        )

        tree_instance.get_window_wise_nodes(windows_handles=[100], active_window_flag=False)

        assert recorded.traversed == []
        assert recorded.uia_attempts == []

    def test_exclusion_happens_before_uia_is_touched(self, tree_instance, monkeypatch):
        """The key regression test for the safety requirement.

        `ControlFromHandle` is the entry point into a window's accessibility
        provider, so it raises for the excluded HWND. Passing this test proves that
        provider was never entered; a guard placed after the call would fail here.
        """
        recorded = _traversal_recorder(
            tree_instance,
            monkeypatch,
            process_names={100: "Code.exe", 200: "notepad.exe"},
            excluded="Code.exe",
            forbidden_uia={100},
        )

        tree_instance.get_window_wise_nodes(windows_handles=[100, 200], active_window_flag=False)

        assert recorded.uia_attempts == [200]

    def test_mixed_windows_traverse_only_the_allowed_one(self, tree_instance, monkeypatch):
        recorded = _traversal_recorder(
            tree_instance,
            monkeypatch,
            process_names={100: "Code.exe", 200: "notepad.exe"},
            excluded="Code.exe",
            forbidden_uia={100},
        )

        tree_instance.get_window_wise_nodes(windows_handles=[100, 200], active_window_flag=False)

        assert recorded.traversed == [200]

    def test_matching_is_case_insensitive_and_whitespace_tolerant(self, tree_instance, monkeypatch):
        recorded = _traversal_recorder(
            tree_instance,
            monkeypatch,
            process_names={100: "Code.exe", 200: "Cursor.exe", 300: "notepad.exe"},
            excluded=" Code.exe , CURSOR.EXE ,, ",
            forbidden_uia={100, 200},
        )

        tree_instance.get_window_wise_nodes(
            windows_handles=[100, 200, 300], active_window_flag=False
        )

        assert recorded.traversed == [300]

    def test_matching_is_exact_basename_only(self, tree_instance, monkeypatch):
        """No wildcards and no substring matching."""
        recorded = _traversal_recorder(
            tree_instance,
            monkeypatch,
            process_names={100: "Code.exe.bak", 200: "NotCode.exe"},
            excluded="Code.exe",
        )

        tree_instance.get_window_wise_nodes(windows_handles=[100, 200], active_window_flag=False)

        assert recorded.traversed == [100, 200]

    def test_lookup_failure_fails_open(self, tree_instance, monkeypatch):
        """An unresolvable owner must not silently drop the window."""
        recorded = _traversal_recorder(
            tree_instance,
            monkeypatch,
            process_names={100: None, 200: "notepad.exe"},
            excluded="Code.exe",
        )

        tree_instance.get_window_wise_nodes(windows_handles=[100, 200], active_window_flag=False)

        assert recorded.traversed == [100, 200]
        assert recorded.uia_attempts == [100, 200]

    def test_skipped_window_is_not_reported_as_failed(self, tree_instance, monkeypatch):
        """A skip is not a failure, and it spends none of the retry attempts."""
        attempts = []
        _traversal_recorder(
            tree_instance,
            monkeypatch,
            process_names={100: "Code.exe", 200: "notepad.exe"},
            excluded="Code.exe",
        )
        # Retries sleep between attempts; irrelevant here and slow in a test.
        monkeypatch.setattr("windows_mcp.tree.service.sleep", lambda seconds: None)
        # 200 stands for a window that still exists, so its failures are retried.
        monkeypatch.setattr("windows_mcp.tree.service.win32gui.IsWindow", lambda handle: True)

        def failing_get_nodes(self, handle, is_browser=False, wait_time=0, use_dom=False):
            attempts.append(handle)
            raise RuntimeError("provider unavailable")

        monkeypatch.setattr(Tree, "get_nodes", failing_get_nodes)

        _, _, _, failed_handles, _ = tree_instance.get_window_wise_nodes(
            windows_handles=[100, 200], active_window_flag=False
        )

        assert failed_handles == [200]
        # Every attempt belongs to the traversed window; the skipped one took none.
        assert attempts == [200] * (THREAD_MAX_RETRIES + 1)

    def test_skipped_window_consumes_no_element_budget(self, tree_instance, monkeypatch):
        traversed = []
        tree_instance.element_budget = TreeElementBudget(limit=10)
        _traversal_recorder(
            tree_instance,
            monkeypatch,
            process_names={100: "Code.exe", 200: "notepad.exe"},
            excluded="Code.exe",
        )

        def budgeting_get_nodes(self, handle, is_browser=False, wait_time=0, use_dom=False):
            traversed.append(handle)
            self.element_budget.try_consume(1)
            return ([], [], [], None)

        monkeypatch.setattr(Tree, "get_nodes", budgeting_get_nodes)

        tree_instance.get_window_wise_nodes(windows_handles=[100, 200], active_window_flag=False)

        assert traversed == [200]
        assert tree_instance.element_budget.count == 1
