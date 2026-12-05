"""Framework-free declared bounds and observation definition for table policies."""

from collections.abc import Hashable
from dataclasses import dataclass

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.validation import require_count
from policy_support.tabular.allocation.terminal_row import ReservedTerminalRow
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.objective import ContinuingDiscountedReward
from policy_support.tabular.precision import ValuePrecision
from policy_support.tabular.space import HistorySpace

DEFAULT_LIMITS = TableLimits(100_000, 1_000_000, 64 * 1024 * 1024)
DEFAULT_OBJECTIVE = ContinuingDiscountedReward(0.9)


@dataclass(frozen=True, slots=True)
class TablePolicyOptions:
    history: int = 1
    objective: ContinuingDiscountedReward = DEFAULT_OBJECTIVE
    limits: TableLimits = DEFAULT_LIMITS
    precision: ValuePrecision = ValuePrecision.FLOAT32

    def __post_init__(self) -> None:
        require_count(self.history, minimum=0, name="history length")

    def space[ActionT: Hashable](
        self, catalogue: ChoiceCatalogue[ActionT]
    ) -> HistorySpace:
        space = HistorySpace(
            len(catalogue.actions),
            self.history,
            self.limits,
            self.precision,
            ReservedTerminalRow(),
        )
        if (
            space.shape.state_count > 2**31
            or space.shape.payload_bytes + space.shape.entries * 8
            > self.limits.max_bytes
        ):
            raise ValueError("table and visits exceed numeric/allocation limits")
        return space


DEFAULT_OPTIONS = TablePolicyOptions()
