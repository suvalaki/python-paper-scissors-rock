"""Bind learned inference to completed, seat-relative RPS feature histories."""

from typing import override

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.specification import MatrixSpecification
from neural_policy_support.base import Inference
from neural_policy_support.observations import FeatureWindow
from policy_support.base import HistoryPolicy
from policy_support.sample import RoundSample
from rps_game_definition.game import STANDARD_GAME, Gesture


class RpsNetworkPolicy(HistoryPolicy[Gesture]):
    """Keep domain features independent of the selected numerical backend."""

    window = 8

    def __init__(
        self,
        catalogue: ChoiceCatalogue[Gesture],
        network: Inference[FeatureWindow, int],
    ) -> None:
        if catalogue != STANDARD_GAME.catalogue:
            raise ValueError(
                "RPS network requires rock, paper, scissors in training order"
            )
        self.network = network
        self._indices = {action: i for i, action in enumerate(catalogue.actions)}
        self._news = ((0,) * 24,) * self.window
        super().__init__(catalogue)

    @override
    def _reset(self) -> None:
        self._history = [(0.0,) * 6] * self.window
        self._mask = [False] * self.window

    @override
    def _record(self, sample: RoundSample[Gesture]) -> None:
        row = [0.0] * 6
        row[self._indices[sample.own]] = 1.0
        row[3 + self._indices[sample.opponent]] = 1.0
        self._history = [*self._history[1:], tuple(row)]
        self._mask = [*self._mask[1:], True]

    @override
    def _opening(self, specification: MatrixSpecification[Gesture]) -> Gesture:
        return self._select(specification)

    @override
    def _select(self, specification: MatrixSpecification[Gesture]) -> Gesture:
        action = self.network.infer(
            FeatureWindow(tuple(self._history), self._news, tuple(self._mask))
        )
        if isinstance(action, bool) or action not in range(
            len(specification.catalogue.actions)
        ):
            raise ValueError("neural inference returned an invalid catalogue index")
        return specification.catalogue.actions[action]
