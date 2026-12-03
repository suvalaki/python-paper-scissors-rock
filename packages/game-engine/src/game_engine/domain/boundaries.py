"""Factual driver boundaries, separate from environment transition endings."""

from dataclasses import dataclass

from game_engine.domain.transitions import Continuing, EnvironmentEnding, Terminated
from game_engine.domain.validation import require_count


@dataclass(frozen=True, slots=True)
class RoundLimitReached:
    """A continuing environment reached its driver's round budget."""


type RoundBoundary = Continuing | Terminated | RoundLimitReached


def classify_round_boundary(
    ending: EnvironmentEnding, *, round_number: int, round_limit: int
) -> RoundBoundary:
    """True environment termination takes precedence over a coincident limit."""
    require_count(round_number, minimum=1, name="round number")
    require_count(round_limit, minimum=1, name="round limit")
    if round_number > round_limit:
        raise ValueError("round number must not exceed the round limit")
    if isinstance(ending, Terminated):
        return ending
    return RoundLimitReached() if round_number == round_limit else ending
