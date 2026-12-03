"""Build genuine completed observations instead of fabricating private history."""

from collections.abc import Hashable
from uuid import UUID

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.decisions import JointAction
from game_engine.domain.feedback import (
    RoundCompleted,
    SessionEndReason,
    SessionFinished,
    SessionStarted,
)
from game_engine.domain.identities import (
    DecisionId,
    PlayerId,
    SessionContext,
    SessionId,
)
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import Transition
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from policy_support.base import HistoryPolicy
from policy_support.builders.base import HistoryPolicyBuilder

CATALOGUE = ChoiceCatalogue((0, 1, 2))
SPECIFICATION = MatrixSpecification(
    CATALOGUE, ((0.0, -1.0, 1.0), (1.0, 0.0, -1.0), (-1.0, 1.0, 0.0))
)
SESSION = SessionId(UUID(int=1))


class Harness[ActionT: Hashable]:
    def __init__(
        self,
        policy: HistoryPolicy[ActionT],
        specification: MatrixSpecification[ActionT],
        player: PlayerId = PlayerId.FIRST,
        session: SessionId = SESSION,
    ) -> None:
        self.policy = policy
        self.environment = MatrixEnvironment(ZeroSumMatrixRules(specification))
        self.player = player
        self.session = session
        observation = self.environment.reset(SessionContext(session)).for_player(player)
        policy.receive(SessionStarted(session, player, observation))

    @property
    def observation(self) -> MatrixObservation[ActionT]:
        return self.environment.observe(self.player)

    def choose(self) -> ActionT:
        return self.policy.choose(self.observation)

    def advance(
        self, own: ActionT, opponent: ActionT
    ) -> Transition[MatrixObservation[ActionT], ActionT]:
        choices = (
            PlayerPair(own, opponent)
            if self.player is PlayerId.FIRST
            else PlayerPair(opponent, own)
        )
        decision = DecisionId(self.session, self.observation.state.completed_rounds + 1)
        record = self.environment.step(JointAction(decision, choices))
        self.policy.receive(
            RoundCompleted(
                decision, self.player, record.players.for_player(self.player)
            )
        )
        return record

    def finish(
        self, reason: SessionEndReason = SessionEndReason.ROUND_BUDGET_REACHED
    ) -> None:
        self.policy.receive(
            SessionFinished(
                self.session,
                self.player,
                self.observation.state.completed_rounds,
                reason,
            )
        )


def harness(
    builder: HistoryPolicyBuilder[int], player: PlayerId = PlayerId.FIRST
) -> Harness[int]:
    return Harness(builder.build(CATALOGUE), SPECIFICATION, player)
