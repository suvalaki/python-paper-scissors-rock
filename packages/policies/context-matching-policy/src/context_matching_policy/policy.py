"""Match completed joint-action suffixes with observed successors in a window."""

from collections import deque
from collections.abc import Hashable
from typing import override

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.validation import require_count
from policy_support.base import HistoryPolicy
from policy_support.memory.limits import require_window
from policy_support.sample import RoundSample


class ContextMatchingPolicy[ActionT: Hashable](HistoryPolicy[ActionT]):
    def __init__(
        self,
        catalogue: ChoiceCatalogue[ActionT],
        window: int = 100,
        depth: int = 3,
        minimum_support: int = 2,
    ) -> None:
        require_window(window, minimum=2)
        require_count(depth, minimum=1, name="depth")
        require_count(minimum_support, minimum=1, name="minimum_support")
        if depth >= window:
            raise ValueError("depth must be smaller than window to retain a successor")
        self._window, self._depth, self._minimum_support = (
            window,
            depth,
            minimum_support,
        )
        super().__init__(catalogue)

    @override
    def _reset(self) -> None:
        self._history: deque[RoundSample[ActionT]] = deque(maxlen=self._window)

    @override
    def _record(self, sample: RoundSample[ActionT]) -> None:
        self._history.append(sample)

    @override
    def _select(self, specification: MatrixSpecification[ActionT]) -> ActionT:
        history = tuple(self._history)
        joints = tuple(sample.joint for sample in history)
        for length in range(min(self._depth, len(history) - 1), 0, -1):
            counts = self._matches(history, joints, length)
            if sum(counts) >= self._minimum_support:
                return self._respond(specification, counts)
        counts = [0] * len(self._catalogue.actions)
        for sample in history:
            counts[self._catalogue.actions.index(sample.opponent)] += 1
        return self._respond(specification, counts)

    def _matches(
        self,
        history: tuple[RoundSample[ActionT], ...],
        joints: tuple[tuple[ActionT, ActionT], ...],
        length: int,
    ) -> list[int]:
        counts = [0] * len(self._catalogue.actions)
        context = joints[-length:]
        for successor in range(length, len(history)):
            if joints[successor - length : successor] == context:
                counts[self._catalogue.actions.index(history[successor].opponent)] += 1
        return counts
