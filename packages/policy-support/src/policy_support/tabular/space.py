"""Bounded finite-history cardinality without allocating histories or Q-values."""

from dataclasses import dataclass, field

from game_engine.domain.validation import require_count
from policy_support.tabular.allocation.base import TerminalAllocation
from policy_support.tabular.allocation.context_only import NoTerminalRow
from policy_support.tabular.cardinality import context_count
from policy_support.tabular.identities import StateId
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.precision import ValuePrecision
from policy_support.tabular.shape import TableShape


@dataclass(frozen=True, slots=True)
class HistorySpace:
    choice_count: int
    history_length: int
    limits: TableLimits = field(compare=False)
    precision: ValuePrecision = ValuePrecision.FLOAT32
    terminal: TerminalAllocation = field(default_factory=NoTerminalRow, compare=False)
    shape: TableShape = field(init=False)
    _terminal_state: StateId | None = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        require_count(self.choice_count, minimum=1, name="choice count")
        require_count(self.history_length, minimum=0, name="history length")
        terminal_rows = self.terminal.rows
        require_count(terminal_rows, minimum=0, name="terminal rows")
        if terminal_rows > 1:
            raise ValueError("at most one additional terminal row is supported")
        if not isinstance(self.precision, ValuePrecision):
            raise TypeError("precision must be a declared ValuePrecision")
        capacity = (
            min(
                self.limits.max_states,
                self.limits.max_entries // self.choice_count,
                self.limits.max_bytes
                // (self.choice_count * self.precision.bytes_per_value),
            )
            - terminal_rows
        )
        count = context_count(self.choice_count, self.history_length, capacity)
        expected = None if terminal_rows == 0 else StateId(count)
        terminal_state = self.terminal.state(count)
        if terminal_state != expected:
            raise ValueError("terminal strategy must identify its declared row")
        object.__setattr__(
            self,
            "shape",
            TableShape(
                self.choice_count,
                self.history_length,
                count,
                terminal_rows,
                self.precision,
            ),
        )
        object.__setattr__(self, "_terminal_state", terminal_state)

    @property
    def base(self) -> int:
        return self.choice_count * self.choice_count

    @property
    def terminal_state(self) -> StateId | None:
        return self._terminal_state

    def offset(self, length: int, /) -> int:
        width = self.width(length)
        return length if self.base == 1 else (width - 1) // (self.base - 1)

    def width(self, length: int, /) -> int:
        """Count fixed-length histories only within the preflighted domain."""
        require_count(length, minimum=0, name="history length")
        if length > self.history_length:
            raise ValueError("history is longer than the declared window")
        if self.base == 1:
            return 1
        width = 1
        for _ in range(length):
            width *= self.base
        return width

    def length(self, state: StateId, /) -> int:
        if state.index >= self.shape.context_states:
            raise ValueError("state must identify a nonterminal history context")
        if self.base == 1:
            return state.index
        length = offset = 0
        width = 1
        while state.index >= offset + width:
            offset += width
            width *= self.base
            length += 1
        return length
