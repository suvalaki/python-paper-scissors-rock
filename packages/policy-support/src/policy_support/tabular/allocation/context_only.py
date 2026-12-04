"""A layout containing only encoded history contexts."""

from dataclasses import dataclass
from typing import override

from policy_support.tabular.allocation.base import TerminalAllocation


@dataclass(frozen=True, slots=True)
class NoTerminalRow(TerminalAllocation):
    @property
    @override
    def rows(self) -> int:
        return 0

    @override
    def state(self, context_states: int, /) -> None:
        return None
