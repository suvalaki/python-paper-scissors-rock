"""A validated numeric table shape, independent of any allocation budget."""

from dataclasses import dataclass

from game_engine.domain.validation import require_count
from policy_support.tabular.cardinality import context_count
from policy_support.tabular.precision import ValuePrecision


@dataclass(frozen=True, slots=True)
class TableShape:
    choice_count: int
    history_length: int
    context_states: int
    terminal_rows: int
    precision: ValuePrecision

    def __post_init__(self) -> None:
        require_count(self.choice_count, minimum=1, name="choice count")
        require_count(self.history_length, minimum=0, name="history length")
        require_count(self.context_states, minimum=1, name="context states")
        require_count(self.terminal_rows, minimum=0, name="terminal rows")
        if self.terminal_rows > 1:
            raise ValueError("a table supports at most one reserved terminal row")
        if not isinstance(self.precision, ValuePrecision):
            raise TypeError("precision must be a declared ValuePrecision")
        if (
            context_count(self.choice_count, self.history_length, self.context_states)
            != self.context_states
        ):
            raise ValueError("context states must match the declared history domain")

    @property
    def state_count(self) -> int:
        return self.context_states + self.terminal_rows

    @property
    def entries(self) -> int:
        return self.state_count * self.choice_count

    @property
    def payload_bytes(self) -> int:
        return self.entries * self.precision.bytes_per_value
