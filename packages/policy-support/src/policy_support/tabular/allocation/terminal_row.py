"""Reserve one additional zero-valued row for a numeric backend's terminal input."""

from dataclasses import dataclass
from typing import override

from policy_support.tabular.allocation.base import TerminalAllocation
from policy_support.tabular.identities import StateId


@dataclass(frozen=True, slots=True)
class ReservedTerminalRow(TerminalAllocation):
    @property
    @override
    def rows(self) -> int:
        return 1

    @override
    def state(self, context_states: int, /) -> StateId:
        return StateId(context_states)
