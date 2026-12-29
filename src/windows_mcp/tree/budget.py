"""Bounds how many UI elements a single tree capture may collect.

Some applications expose enormous flat lists/grids through UI Automation
(e.g. an unfiltered inventory grid with thousands of rows). Walking and
serializing every row can stall the target application for minutes and can
produce a response too large for the calling client to handle. TreeElementBudget
gives Tree.get_state a cheap, dependency-free way to stop early once a
configurable element count is reached, while still returning a partial —
clearly marked as truncated — result instead of hanging or failing outright.
WaitFor and Snapshot also give it a deadline, because a capture can take longer than the
timeout of WaitFor, or than the MCP client waits for the answer.
"""

from __future__ import annotations

import logging
import math
import os
from time import monotonic

logger = logging.getLogger(__name__)

DEFAULT_MAX_TREE_ELEMENTS = 500
# A single Snapshot may ask for more than the configured limit, but not without
# bound: about 2,000 elements is already near Snapshot's 100,000-character inline
# limit. A configured environment value higher than this becomes the ceiling,
# and a lowered environment value is never raised by a per-call request.
MAX_TREE_ELEMENTS_CEILING = 2000
# An MCP client can give up after 60 seconds, which is the default of the TypeScript SDK. The
# answer is lost then, and the server is still busy with it when the next tool is called. The
# other 20 seconds are for the screenshot, and for a program that hangs when the time is up:
# up to three more calls can run into their timeout of 5 seconds then.
DEFAULT_MAX_TREE_SECONDS = 40.0


def resolve_max_tree_elements(
    env: "os._Environ[str] | dict[str, str] | None" = None,
    *,
    requested: int | None = None,
) -> int:
    """Return the tree-capture element limit for one capture.

    Args:
        env: Mapping to read from. Defaults to ``os.environ``.
        requested: A per-call limit (Snapshot's ``max_tree_elements``). A positive
            integer raises or lowers this capture's limit up to the ceiling;
            ``None`` falls back to the configured one. The ceiling is
            ``MAX_TREE_ELEMENTS_CEILING``, or the configured limit when that is
            higher; a configured limit below the default is itself the ceiling.

    Returns:
        The effective limit: *requested* clamped to the ceiling, else the
        configured one, else ``DEFAULT_MAX_TREE_ELEMENTS`` when the variable is
        unset, blank, non-numeric, or not a positive integer.

    Raises:
        ValueError: If *requested* is supplied but is not a positive integer. A
            bad per-call value is a caller mistake, not a reason to capture with
            a limit the caller did not ask for.
    """
    source = os.environ if env is None else env
    raw = source.get("WINDOWS_MCP_MAX_TREE_ELEMENTS", "")
    configured = DEFAULT_MAX_TREE_ELEMENTS
    if raw.strip():
        try:
            parsed = int(raw.strip())
        except ValueError:
            logger.warning(
                "Invalid WINDOWS_MCP_MAX_TREE_ELEMENTS value %r, using default %d",
                raw,
                DEFAULT_MAX_TREE_ELEMENTS,
            )
        else:
            if parsed < 1:
                logger.warning(
                    "WINDOWS_MCP_MAX_TREE_ELEMENTS %r must be >= 1, using default %d",
                    parsed,
                    DEFAULT_MAX_TREE_ELEMENTS,
                )
            else:
                configured = parsed
    if requested is None:
        return configured
    if isinstance(requested, bool) or not isinstance(requested, int):
        raise ValueError("max_tree_elements must be an integer")
    if requested < 1:
        raise ValueError("max_tree_elements must be at least 1")
    if configured < DEFAULT_MAX_TREE_ELEMENTS:
        ceiling = configured
    else:
        ceiling = max(MAX_TREE_ELEMENTS_CEILING, configured)
    return min(requested, ceiling)


def resolve_max_tree_seconds(
    env: "os._Environ[str] | dict[str, str] | None" = None,
) -> float | None:
    """Return how many seconds after its start a Snapshot stops reading the UI tree.

    Args:
        env: Mapping to read from. Defaults to ``os.environ``.

    Returns:
        ``WINDOWS_MCP_MAX_TREE_SECONDS``, or None when it is ``0``, which means no limit.
        ``DEFAULT_MAX_TREE_SECONDS`` when the variable is unset, blank, negative, or not a
        finite number.
    """
    source = os.environ if env is None else env
    raw = source.get("WINDOWS_MCP_MAX_TREE_SECONDS", "")
    if not raw.strip():
        return DEFAULT_MAX_TREE_SECONDS
    try:
        seconds = float(raw)
    except ValueError:
        seconds = math.nan
    if not 0 <= seconds < math.inf:
        logger.warning(
            "Invalid WINDOWS_MCP_MAX_TREE_SECONDS value %r, using default %g",
            raw,
            DEFAULT_MAX_TREE_SECONDS,
        )
        return DEFAULT_MAX_TREE_SECONDS
    return seconds or None


# A capture may read the tree for this long, however close its deadline is. The timeout of WaitFor
# can be shorter than one capture takes, and WaitFor looks once more when its time is up.
MIN_TREE_SECONDS = 2.0


class TreeElementBudget:
    """Tracks how many output-affecting elements a tree traversal has captured.

    Args:
        limit: The number of elements after which the traversal stops.
        deadline: The ``time.monotonic()`` value at which it stops, but not before
            ``MIN_TREE_SECONDS`` from now. None means no time limit.
    """

    def __init__(
        self, limit: int = DEFAULT_MAX_TREE_ELEMENTS, deadline: float | None = None
    ) -> None:
        self.limit = max(1, limit)
        self.count = 0
        self.truncated = False
        if deadline is not None:
            deadline = max(deadline, monotonic() + MIN_TREE_SECONDS)
        self.deadline = deadline
        self.timed_out = False
        self.timed_out_window = ""
        self.unread_handles: list[int] = []

    @property
    def exhausted(self) -> bool:
        return self.count >= self.limit

    @property
    def remaining(self) -> int:
        return max(0, self.limit - self.count)

    @property
    def seconds_left(self) -> float:
        return math.inf if self.deadline is None else self.deadline - monotonic()

    def out_of_time(self) -> bool:
        """Return whether the traversal has to stop because its deadline has passed.

        Ask only when there is more to read: if the time is up, this also sets
        ``timed_out``, which marks the capture as incomplete.
        """
        if self.seconds_left <= 0:
            self.timed_out = True
        return self.timed_out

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
