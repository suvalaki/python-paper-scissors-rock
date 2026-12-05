"""Read the next recorded action only after the preceding round was committed."""

from collections.abc import Hashable
from typing import TYPE_CHECKING, override

from game_engine.domain.specification import MatrixSpecification
from policy_support.base import HistoryPolicy
from policy_support.sample import RoundSample

if TYPE_CHECKING:
    from game_cli.playback.opponent import PlaybackOpponent


class PlaybackPolicy[ActionT: Hashable](HistoryPolicy[ActionT]):
    def __init__(self, source: "PlaybackOpponent[ActionT]") -> None:
        self._actions = source.actions
        super().__init__(source.catalogue)

    @override
    def _reset(self) -> None:
        self._index = 0

    @override
    def _opening(self, specification: MatrixSpecification[ActionT]) -> ActionT:
        return self._actions[0]

    @override
    def _select(self, specification: MatrixSpecification[ActionT]) -> ActionT:
        if self._index >= len(self._actions):
            raise ValueError("dataset playback is exhausted")
        return self._actions[self._index]

    @override
    def _record(self, sample: RoundSample[ActionT]) -> None:
        if (
            self._index >= len(self._actions)
            or sample.own != self._actions[self._index]
        ):
            raise ValueError(
                "completed action does not match the current playback record"
            )
        self._index += 1
