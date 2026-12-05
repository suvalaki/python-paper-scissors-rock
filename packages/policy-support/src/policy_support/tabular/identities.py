"""Nominal encoded states distinguish history IDs from actions and counters."""

from dataclasses import dataclass

from game_engine.domain.validation import require_count


@dataclass(frozen=True, slots=True)
class StateId:
    index: int

    def __post_init__(self) -> None:
        require_count(self.index, minimum=0, name="state index")
