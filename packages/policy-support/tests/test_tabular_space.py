"""Table preflight includes every row and rejects oversized domains cheaply."""

from dataclasses import dataclass, replace
from typing import override

import pytest

from policy_support.tabular.allocation.context_only import NoTerminalRow
from policy_support.tabular.allocation.terminal_row import ReservedTerminalRow
from policy_support.tabular.identities import StateId
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.precision import ValuePrecision
from policy_support.tabular.shape import TableShape
from policy_support.tabular.space import HistorySpace


@dataclass
class MutableAllocation:
    count: int
    reads: int = 0

    @property
    def rows(self) -> int:
        self.reads += 1
        return self.count

    def state(self, context_states: int, /) -> StateId | None:
        return None if self.count == 0 else StateId(context_states)


class MisplacedTerminal(MutableAllocation):
    @override
    def state(self, context_states: int, /) -> StateId:
        return StateId(context_states + 1)


def test_exact_numeric_payload_budget_and_optional_terminal_row() -> None:
    limits = TableLimits(91, 273, 1092)
    plain = HistorySpace(3, 2, limits)
    assert plain.shape == TableShape(3, 2, 91, 0, ValuePrecision.FLOAT32)
    assert plain.shape.entries == 273
    assert plain.shape.payload_bytes == 1092
    assert plain.terminal_state is None
    reserved = HistorySpace(
        3, 2, TableLimits(92, 276, 1104), terminal=ReservedTerminalRow()
    )
    assert reserved.shape.context_states == 91
    assert reserved.shape.state_count == 92
    assert reserved.shape.entries == 276
    assert reserved.shape.payload_bytes == 1104
    assert reserved.terminal_state == StateId(91)
    double = HistorySpace(
        3, 2, TableLimits(91, 273, 2184), precision=ValuePrecision.FLOAT64
    )
    assert double.shape.payload_bytes == 2184
    for too_small in (
        replace(limits, max_states=90),
        replace(limits, max_entries=272),
        replace(limits, max_bytes=1091),
    ):
        with pytest.raises(ValueError, match="limits"):
            HistorySpace(3, 2, too_small)
    with pytest.raises(ValueError, match="limits"):
        HistorySpace(3, 2, limits, terminal=ReservedTerminalRow())
    with pytest.raises(ValueError, match="limits"):
        HistorySpace(3, 2, limits, precision=ValuePrecision.FLOAT64)


@pytest.mark.parametrize("choices", [1, 2, 3, 4])
def test_enormous_history_fails_before_exponentiation_or_history_allocation(
    choices: int,
) -> None:
    with pytest.raises(ValueError, match="limits"):
        HistorySpace(choices, 10**100, TableLimits(100, 1000, 8000))


def test_cardinality_growth_and_single_choice_huge_valid_domain_need_no_table() -> None:
    with pytest.raises(ValueError, match="limits"):
        HistorySpace(3, 10, TableLimits(100, 1000, 8000))
    space = HistorySpace(
        1, 10**20, TableLimits(10**20 + 1, 10**20 + 1, 4 * (10**20 + 1))
    )
    assert space.shape.context_states == 10**20 + 1
    assert space.length(StateId(10**20)) == 10**20
    assert space.offset(10**20) == 10**20
    assert space.width(10**20) == 1
    with pytest.raises(ValueError, match="limits"):
        HistorySpace(4, 0, TableLimits(10, 3, 100))


@pytest.mark.parametrize("invalid", [-1, True])
def test_invalid_domain_identities_and_counters(invalid: int) -> None:
    limits = TableLimits(100, 300, 1200)
    with pytest.raises(ValueError):
        StateId(invalid)
    with pytest.raises(ValueError):
        HistorySpace(invalid, 0, limits)
    with pytest.raises(ValueError):
        HistorySpace(2, invalid, limits)
    for field in ("max_states", "max_entries", "max_bytes"):
        with pytest.raises(ValueError):
            replace(limits, **{field: invalid})
    space = HistorySpace(2, 1, limits)
    with pytest.raises(ValueError):
        space.offset(invalid)
    with pytest.raises(ValueError):
        space.offset(2)


def test_shape_rejects_a_false_context_count_or_extra_terminal_rows() -> None:
    shape = TableShape(2, 1, 5, 0, ValuePrecision.FLOAT32)
    for values in (
        {"context_states": 4},
        {"context_states": 6},
        {"terminal_rows": 2},
        {"choice_count": 0},
    ):
        with pytest.raises(ValueError):
            replace(shape, **values)
    assert NoTerminalRow().rows == 0
    assert ReservedTerminalRow().rows == 1


def test_layout_snapshots_a_strategy_once_and_does_not_reconsult_mutable_state() -> (
    None
):
    allocation = MutableAllocation(1)
    space = HistorySpace(2, 1, TableLimits(6, 12, 48), terminal=allocation)
    assert allocation.reads == 1
    allocation.count = 0
    assert space.terminal_state == StateId(5)
    assert space.shape.state_count == 6
    assert space.shape.terminal_rows == 1
    for count in (-1, True, 2):
        with pytest.raises(ValueError):
            HistorySpace(
                2, 1, TableLimits(100, 200, 800), terminal=MutableAllocation(count)
            )
    with pytest.raises(ValueError, match="declared row"):
        HistorySpace(2, 1, TableLimits(100, 200, 800), terminal=MisplacedTerminal(1))


def test_untyped_boundary_data_cannot_replace_declared_numeric_precision() -> None:
    shape = TableShape(2, 1, 5, 0, ValuePrecision.FLOAT32)
    space = HistorySpace(2, 1, TableLimits(5, 10, 40))
    with pytest.raises(TypeError, match="precision"):
        replace(shape, precision="float32")
    with pytest.raises(TypeError, match="precision"):
        replace(space, precision="float32")
