"""Immutable table data shared by optional learners and lightweight evaluators."""

from collections.abc import Hashable
from dataclasses import dataclass
from struct import pack, unpack

from game_engine.domain.validation import require_count, require_finite
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.precision import ValuePrecision


def _row_matches(row: object, width: int) -> bool:
    return isinstance(row, tuple) and len(row) == width


def numeric_value(value: float, precision: ValuePrecision) -> float:
    require_finite(value, name="table value")
    if precision is ValuePrecision.FLOAT64:
        return float(value)
    try:
        converted: object = unpack("f", pack("f", value))[0]
    except OverflowError as error:
        raise ValueError("value exceeds float32") from error
    if not isinstance(converted, float) or (value != 0 and converted == 0):
        raise ValueError("value underflows float32")
    require_finite(converted, name="converted table value")
    return converted


@dataclass(frozen=True, slots=True)
class TableData[ActionT: Hashable]:
    metadata: TableMetadata[ActionT]
    values: tuple[tuple[float, ...], ...]
    visits: tuple[tuple[int, ...], ...]

    def __post_init__(self) -> None:
        shape = self.metadata.shape
        for rows in (self.values, self.visits):
            if not isinstance(rows, tuple) or len(rows) != shape.state_count:
                raise ValueError("table row count must match metadata")
            if any(not _row_matches(row, shape.choice_count) for row in rows):
                raise ValueError("table columns must match metadata")
        self._validate_values()

    def _validate_values(self) -> None:
        canonical = tuple(
            tuple(numeric_value(value, self.metadata.shape.precision) for value in row)
            for row in self.values
        )
        object.__setattr__(self, "values", canonical)
        for row in self.visits:
            for count in row:
                require_count(count, minimum=0, name="visit count")
                if count > 2**63 - 1:
                    raise ValueError("visit count exceeds int64")
        if self.metadata.shape.terminal_rows and (
            any(self.values[-1]) or any(self.visits[-1])
        ):
            raise ValueError("reserved terminal row must stay zero")
