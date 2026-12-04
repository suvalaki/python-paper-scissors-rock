"""Explicit construction budgets are checked before any table allocation."""

from dataclasses import dataclass

from game_engine.domain.validation import require_count


@dataclass(frozen=True, slots=True)
class TableLimits:
    """Caps include all numeric Q-table rows, not Python/allocator overhead."""

    max_states: int
    max_entries: int
    max_bytes: int

    def __post_init__(self) -> None:
        require_count(self.max_states, minimum=1, name="maximum states")
        require_count(self.max_entries, minimum=1, name="maximum entries")
        require_count(self.max_bytes, minimum=1, name="maximum table bytes")
