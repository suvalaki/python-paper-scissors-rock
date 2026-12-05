"""History capacities must fit the deque representation on this interpreter."""

from sys import maxsize

from game_engine.domain.validation import require_count

MAX_WINDOW = maxsize


def require_window(window: int, *, minimum: int = 1) -> None:
    require_count(window, minimum=minimum, name="window")
    if window > MAX_WINDOW:
        raise ValueError(
            f"window exceeds the supported history capacity ({MAX_WINDOW})"
        )
