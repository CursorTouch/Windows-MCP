"""Bounds how many UI elements a single tree capture may collect.

Some applications expose enormous flat lists/grids through UI Automation
(e.g. an unfiltered inventory grid with thousands of rows). Walking and
serializing every row can stall the target application for minutes and can
produce a response too large for the calling client to handle. TreeElementBudget
gives Tree.get_state a cheap, dependency-free way to stop early once a
configurable element count is reached, while still returning a partial —
clearly marked as truncated — result instead of hanging or failing outright.
"""

from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)

DEFAULT_MAX_TREE_ELEMENTS = 500


def resolve_max_tree_elements(
    env: "os._Environ[str] | dict[str, str] | None" = None,
    *,
    requested: int | None = None,
) -> int:
    """Return the tree-capture element limit for one capture.

    Args:
        env: Mapping to read from. Defaults to ``os.environ``.
        requested: A per-call limit (Snapshot's ``max_tree_elements``). A positive
            integer wins over the environment; ``None`` falls back to it.

    Returns:
        The requested limit, else the configured one, else
        ``DEFAULT_MAX_TREE_ELEMENTS`` when the variable is unset, blank,
        non-numeric, or not a positive integer.

    Raises:
        ValueError: If *requested* is supplied but is not a positive integer. A
            bad per-call value is a caller mistake, not a reason to capture with
            a limit the caller did not ask for.
    """
    if requested is not None:
        if isinstance(requested, bool) or not isinstance(requested, int):
            raise ValueError("max_tree_elements must be an integer")
        if requested < 1:
            raise ValueError("max_tree_elements must be at least 1")
        return requested
    source = os.environ if env is None else env
    raw = source.get("WINDOWS_MCP_MAX_TREE_ELEMENTS", "")
    if not raw.strip():
        return DEFAULT_MAX_TREE_ELEMENTS
    try:
        parsed = int(raw.strip())
    except ValueError:
        logger.warning(
            "Invalid WINDOWS_MCP_MAX_TREE_ELEMENTS value %r, using default %d",
            raw,
            DEFAULT_MAX_TREE_ELEMENTS,
        )
        return DEFAULT_MAX_TREE_ELEMENTS
    if parsed < 1:
        logger.warning(
            "WINDOWS_MCP_MAX_TREE_ELEMENTS %r must be >= 1, using default %d",
            parsed,
            DEFAULT_MAX_TREE_ELEMENTS,
        )
        return DEFAULT_MAX_TREE_ELEMENTS
    return parsed


class TreeElementBudget:
    """Tracks how many output-affecting elements a tree traversal has captured."""

    def __init__(self, limit: int = DEFAULT_MAX_TREE_ELEMENTS) -> None:
        self.limit = max(1, limit)
        self.count = 0
        self.truncated = False

    @property
    def exhausted(self) -> bool:
        return self.count >= self.limit

    @property
    def remaining(self) -> int:
        return max(0, self.limit - self.count)

    def try_consume(self, amount: int = 1) -> bool:
        """Register `amount` newly captured elements.

        Returns False (and marks the budget truncated) once the limit is
        reached; the caller should then stop appending/recursing further.
        `count` is hard-capped at `limit` — a single over-large `amount`
        cannot push it past the configured budget.
        """
        if amount <= 0:
            return not self.exhausted
        if self.exhausted:
            self.truncated = True
            return False
        if amount > self.remaining:
            self.count = self.limit
            self.truncated = True
            return False
        self.count += amount
        if self.exhausted:
            self.truncated = True
        return True
