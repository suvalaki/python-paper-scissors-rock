"""Generic real-game fixture for catalogue/position differential checks."""

from collections.abc import Hashable
from typing import TYPE_CHECKING
from uuid import uuid4

from fixed_policy.policy import FixedPolicy
from game_engine.contracts.policies.base import FeedbackPolicy
from game_engine.domain.identities import PlayerId, SessionContext, SessionId
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import Transition
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.history.memory import InMemoryHistory
from game_engine.participants.ai import AiParticipant
from game_engine.rendering.null import NullRenderer
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_engine.runtime.results import RunReport, RuntimeEvent
from game_engine.runtime.runner import MatchRuntime

if TYPE_CHECKING:
    from game_engine.contracts.feedback.base import FeedbackReceiver
    from game_engine.contracts.participants.base import Participant
    from game_engine.domain.feedback import PolicyFeedback


def play_spec[ActionT: Hashable](
    policy: FeedbackPolicy[MatrixObservation[ActionT], ActionT],
    specification: MatrixSpecification[ActionT],
    player: PlayerId,
    rounds: int = 3,
) -> RunReport[Transition[MatrixObservation[ActionT], ActionT]]:
    env = MatrixEnvironment(ZeroSumMatrixRules(specification))
    ai = AiParticipant[MatrixObservation[ActionT], ActionT](policy)
    peer = AiParticipant[MatrixObservation[ActionT], ActionT](
        FixedPolicy(specification.catalogue.actions[-1], specification.catalogue)
    )
    participants: PlayerPair[Participant[MatrixObservation[ActionT], ActionT]] = (
        PlayerPair(ai, peer) if player is PlayerId.FIRST else PlayerPair(peer, ai)
    )
    receivers: PlayerPair[
        tuple[
            FeedbackReceiver[PolicyFeedback[MatrixObservation[ActionT], ActionT]], ...
        ]
    ] = (
        PlayerPair((policy,), ())
        if player is PlayerId.FIRST
        else PlayerPair((), (policy,))
    )
    return MatchRuntime(
        env,
        participants,
        InMemoryHistory[Transition[MatrixObservation[ActionT], ActionT]],
        NullRenderer[RuntimeEvent[MatrixObservation[ActionT], ActionT]](),
        receivers,
    ).run(SessionContext(SessionId(uuid4())), rounds)
