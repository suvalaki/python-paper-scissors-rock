"""Zero-sum matrix rewards classify each seat using the declared tolerance."""

from collections.abc import Hashable
from typing import override

from game_cli.statistics.base import OutcomeClassifier
from game_cli.statistics.models import RoundOutcome
from game_engine.domain.identities import PlayerId
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import Transition


class RewardSignClassifier[ActionT: Hashable](OutcomeClassifier[ActionT]):
    @override
    def classify(
        self,
        record: Transition[MatrixObservation[ActionT], ActionT],
        player: PlayerId,
    ) -> RoundOutcome:
        transition = record.players.for_player(player)
        reward = transition.reward.value
        tolerance = transition.before.specification.tolerance
        if reward > tolerance:
            return RoundOutcome.WIN
        return RoundOutcome.LOSS if reward < -tolerance else RoundOutcome.DRAW
