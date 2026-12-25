import pytest

from windows_mcp.tree.budget import (
    DEFAULT_MAX_TREE_ELEMENTS,
    DEFAULT_MAX_TREE_SECONDS,
    MAX_TREE_ELEMENTS_CEILING,
    TreeElementBudget,
    resolve_max_tree_elements,
    resolve_max_tree_seconds,
)


class TestTreeElementBudget:
    def test_starts_unexhausted(self):
        budget = TreeElementBudget(limit=3)
        assert budget.exhausted is False
        assert budget.truncated is False
        assert budget.remaining == 3

    def test_try_consume_under_limit(self):
        budget = TreeElementBudget(limit=3)
        assert budget.try_consume() is True
        assert budget.count == 1
        assert budget.truncated is False

    def test_try_consume_reaching_limit_marks_truncated(self):
        budget = TreeElementBudget(limit=2)
        assert budget.try_consume() is True
        assert budget.try_consume() is True
        assert budget.exhausted is True
        assert budget.truncated is True

    def test_try_consume_beyond_limit_returns_false(self):
        budget = TreeElementBudget(limit=1)
        assert budget.try_consume() is True
        assert budget.try_consume() is False
        assert budget.count == 1
        assert budget.truncated is True

    def test_try_consume_batch_exceeding_remaining(self):
        budget = TreeElementBudget(limit=5)
        assert budget.try_consume(3) is True
        assert budget.try_consume(10) is False
        assert budget.count == 5
        assert budget.truncated is True

    def test_try_consume_zero_amount_does_not_change_count(self):
        budget = TreeElementBudget(limit=5)
        assert budget.try_consume(0) is True
        assert budget.count == 0

    def test_limit_is_clamped_to_at_least_one(self):
        budget = TreeElementBudget(limit=0)
        assert budget.limit == 1

    def test_remaining_never_negative(self):
        budget = TreeElementBudget(limit=2)
        budget.try_consume(10)
        assert budget.remaining == 0
        assert budget.count == 2


class TestResolveMaxTreeElements:
    def test_default_when_unset(self):
        assert resolve_max_tree_elements({}) == DEFAULT_MAX_TREE_ELEMENTS

    def test_default_when_blank(self):
        assert (
            resolve_max_tree_elements({"WINDOWS_MCP_MAX_TREE_ELEMENTS": "  "})
            == DEFAULT_MAX_TREE_ELEMENTS
        )

    def test_valid_override(self):
        assert resolve_max_tree_elements({"WINDOWS_MCP_MAX_TREE_ELEMENTS": "150"}) == 150

    def test_invalid_value_falls_back_to_default(self):
        assert (
            resolve_max_tree_elements({"WINDOWS_MCP_MAX_TREE_ELEMENTS": "not-a-number"})
            == DEFAULT_MAX_TREE_ELEMENTS
        )

    def test_zero_falls_back_to_default(self):
        assert resolve_max_tree_elements({"WINDOWS_MCP_MAX_TREE_ELEMENTS": "0"}) == DEFAULT_MAX_TREE_ELEMENTS

    def test_negative_falls_back_to_default(self):
        assert resolve_max_tree_elements({"WINDOWS_MCP_MAX_TREE_ELEMENTS": "-5"}) == DEFAULT_MAX_TREE_ELEMENTS


class TestResolveMaxTreeSeconds:
    @pytest.mark.parametrize("env", [{}, {"WINDOWS_MCP_MAX_TREE_SECONDS": "  "}])
    def test_default_when_unset_or_blank(self, env, caplog):
        assert resolve_max_tree_seconds(env) == DEFAULT_MAX_TREE_SECONDS
        assert not caplog.records

    @pytest.mark.parametrize(("value", "seconds"), [("90", 90), (" 2.5 ", 2.5), ("0", None)])
    def test_valid_override(self, value, seconds):
        assert resolve_max_tree_seconds({"WINDOWS_MCP_MAX_TREE_SECONDS": value}) == seconds

    @pytest.mark.parametrize("value", ["soon", "-5", "nan", "inf"])
    def test_invalid_value_is_logged_and_falls_back_to_default(self, value, caplog):
        assert (
            resolve_max_tree_seconds({"WINDOWS_MCP_MAX_TREE_SECONDS": value})
            == DEFAULT_MAX_TREE_SECONDS
        )
        assert "WINDOWS_MCP_MAX_TREE_SECONDS" in caplog.text


class TestPerCallOverride:
    """Snapshot's max_tree_elements overrides one capture, within a ceiling."""

    def test_requested_limit_wins_over_the_environment(self):
        assert (
            resolve_max_tree_elements({"WINDOWS_MCP_MAX_TREE_ELEMENTS": "150"}, requested=42) == 42
        )

    def test_requested_limit_wins_over_the_default(self):
        assert resolve_max_tree_elements({}, requested=7) == 7

    def test_requested_limit_is_capped_at_the_ceiling(self):
        assert (
            resolve_max_tree_elements({}, requested=1_000_000_000)
            == MAX_TREE_ELEMENTS_CEILING
        )

    def test_higher_environment_value_is_the_ceiling(self):
        assert (
            resolve_max_tree_elements({"WINDOWS_MCP_MAX_TREE_ELEMENTS": "5000"}, requested=9000)
            == 5000
        )

    def test_a_lowered_environment_value_is_not_raised_by_a_request(self):
        assert (
            resolve_max_tree_elements({"WINDOWS_MCP_MAX_TREE_ELEMENTS": "100"}, requested=500)
            == 100
        )

    def test_none_keeps_the_environment(self, monkeypatch):
        monkeypatch.setenv("WINDOWS_MCP_MAX_TREE_ELEMENTS", "12")
        assert resolve_max_tree_elements(requested=None) == 12

    @pytest.mark.parametrize("requested", [0, -1, True, "50", 2.5])
    def test_a_bad_requested_limit_is_rejected(self, requested):
        with pytest.raises(ValueError):
            resolve_max_tree_elements({}, requested=requested)
