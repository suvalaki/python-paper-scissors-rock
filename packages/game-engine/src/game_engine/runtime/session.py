"""An immutable assembly can be reused or decorated before execution."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import override

from game_engine.contracts.environments.base import Environment
from game_engine.contracts.feedback.base import FeedbackReceiver
from game_engine.contracts.history.base import HistoryStore
from game_engine.contracts.lifecycle.base import SessionResource
from game_engine.contracts.participants.base import Participant
from game_engine.contracts.rendering.base import Renderer
from game_engine.contracts.sessions.base import RunnableSession
from game_engine.domain.feedback import PolicyFeedback
from game_engine.domain.identities import SessionContext
from game_engine.domain.players import PlayerPair
from game_engine.domain.transitions import Transition
from game_engine.runtime.results import RunReport, RuntimeEvent
from game_engine.runtime.runner import MatchRuntime


@dataclass(frozen=True, slots=True)
class SessionPlan[StateT, ObservationT, ActionT](
    RunnableSession[Transition[ObservationT, ActionT]]
):
    context: SessionContext
    rounds: int
    environment: Environment[StateT, ObservationT, ActionT]
    participants: PlayerPair[Participant[ObservationT, ActionT]]
    history_factory: Callable[[], HistoryStore[Transition[ObservationT, ActionT]]]
    renderer: Renderer[RuntimeEvent[ObservationT, ActionT]]
    feedback: PlayerPair[
        tuple[FeedbackReceiver[PolicyFeedback[ObservationT, ActionT]], ...]
    ]
    resources: tuple[SessionResource, ...] = ()

    @override
    def run(self) -> RunReport[Transition[ObservationT, ActionT]]:
        return MatchRuntime(
            self.environment,
            self.participants,
            self.history_factory,
            self.renderer,
            self.feedback,
            self.resources,
        ).run(self.context, self.rounds)
