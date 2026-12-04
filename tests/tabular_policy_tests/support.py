"""Real matrix sessions with explicit decision/feedback registration."""

from typing import override
from uuid import uuid4

from fixed_policy.policy import FixedPolicy
from game_engine.contracts.feedback.base import FeedbackReceiver
from game_engine.contracts.participants.base import Participant
from game_engine.contracts.policies.base import FeedbackPolicy
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.decisions import CancellationReason, CancelledDecision
from game_engine.domain.feedback import PolicyFeedback
from game_engine.domain.identities import PlayerId, SessionContext, SessionId
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation, MatrixState
from game_engine.domain.transitions import Transition
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.history.memory import InMemoryHistory
from game_engine.participants.ai import AiParticipant
from game_engine.rendering.null import NullRenderer
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_engine.runtime.results import RunReport, RuntimeEvent
from game_engine.runtime.runner import MatchRuntime

type View = MatrixObservation[str]
type Record = Transition[View, str]
SPEC = MatrixSpecification(
    ChoiceCatalogue(("left", "right")), ((0.0, 2.0), (-2.0, 0.0))
)


class Events(FeedbackReceiver[PolicyFeedback[View, str]]):
    def __init__(self) -> None:
        self.events: list[PolicyFeedback[View, str]] = []

    @override
    def receive(self, event: PolicyFeedback[View, str], /) -> None:
        self.events.append(event)


class BrokenHistory(InMemoryHistory[Record]):
    @override
    def append(self, record: Record, /) -> None:
        raise OSError("history failed after core commitment")


class CancelParticipant(Participant[View, str]):
    @override
    def choose(self, observation: View, /) -> CancelledDecision:
        return CancelledDecision(CancellationReason.REQUESTED)


def play(
    policy: FeedbackPolicy[View, str],
    player: PlayerId = PlayerId.SECOND,
    rounds: int = 4,
    history_type: type[InMemoryHistory[Record]] = InMemoryHistory[Record],
    opponent: Participant[View, str] | None = None,
) -> tuple[RunReport[Record], Events]:
    env = MatrixEnvironment(ZeroSumMatrixRules(SPEC))
    peer = (
        opponent
        if opponent is not None
        else AiParticipant[View, str](FixedPolicy("right", SPEC.catalogue))
    )
    ai = AiParticipant[View, str](policy)
    events = Events()
    participants = (
        PlayerPair(ai, peer) if player is PlayerId.FIRST else PlayerPair(peer, ai)
    )
    receivers: PlayerPair[tuple[FeedbackReceiver[PolicyFeedback[View, str]], ...]] = (
        PlayerPair((policy, events), ())
        if player is PlayerId.FIRST
        else PlayerPair((), (policy, events))
    )
    report = MatchRuntime[MatrixState[str], View, str](
        env,
        participants,
        history_type,
        NullRenderer[RuntimeEvent[View, str]](),
        receivers,
    ).run(SessionContext(SessionId(uuid4())), rounds)
    return report, events
