"""Forget opponent moves that leave the declared history window."""

from collections import deque
from collections.abc import Hashable
from typing import override

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.validation import require_count
from policy_support.base import HistoryPolicy
from policy_support.sample import RoundSample


class WindowedHistoryPolicy[ActionT: Hashable](HistoryPolicy[ActionT]):
    def __init__(self, catalogue: ChoiceCatalogue[ActionT], window: int = 20) -> None:
        require_count(window, minimum=1, name="window")
        self._window = window
        super().__init__(catalogue)

    @override
    def _reset(self) -> None:
        self._moves: deque[int] = deque(maxlen=self._window)
        self._counts = [0] * len(self._catalogue.actions)

    @override
    def _record(self, sample: RoundSample[ActionT]) -> None:
        if len(self._moves) == self._window:
            self._counts[self._moves.popleft()] -= 1
        move = self._catalogue.actions.index(sample.opponent)
        self._moves.append(move)
        self._counts[move] += 1
