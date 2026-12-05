"""A typed assembly shares one execution lease across callback views."""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import override

from game_engine.callbacks.events import RuntimeCallbackEvent
from game_engine.contracts.callbacks.base import Callbacks
from game_engine.contracts.environments.base import Environment
from game_engine.contracts.feedback.base import FeedbackReceiver
from game_engine.contracts.history.base import SessionHistory
from game_engine.contracts.lifecycle.base import SessionResource
from game_engine.contracts.participants.base import Participant
from game_engine.contracts.rendering.base import Renderer
from game_engine.contracts.sessions.base import RunnableSession
from game_engine.domain.feedback import PolicyFeedback
from game_engine.domain.identities import SessionContext
from game_engine.domain.players import PlayerPair
from game_engine.domain.transitions import Transition
from game_engine.duration.base import SessionDuration
from game_engine.runtime.ownership import ResourceOwnership
from game_engine.runtime.results import RunReport, RuntimeEvent
from game_engine.runtime.runner import MatchRuntime


@dataclass(frozen=True, slots=True)
class SessionPlan[StateT, ObservationT, ActionT](
    RunnableSession[Transition[ObservationT, ActionT]]
):
    context: SessionContext
    rounds: int | SessionDuration
    environment: Environment[StateT, ObservationT, ActionT]
    participants: PlayerPair[Participant[ObservationT, ActionT]]
    history_factory: Callable[[], SessionHistory[Transition[ObservationT, ActionT]]]
    renderer: Renderer[RuntimeEvent[ObservationT, ActionT]]
    feedback: PlayerPair[
        tuple[FeedbackReceiver[PolicyFeedback[ObservationT, ActionT]], ...]
    ]
    resources: tuple[SessionResource, ...] = ()
    callbacks: Callbacks[RuntimeCallbackEvent[ObservationT, ActionT]] | None = None
    _ownership: ResourceOwnership = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_ownership", ResourceOwnership(self.resources))

    @override
    def run(self) -> RunReport[Transition[ObservationT, ActionT]]:
        return self.run_with_callbacks(self.callbacks)

    def run_with_callbacks(
        self, callbacks: Callbacks[RuntimeCallbackEvent[ObservationT, ActionT]] | None
    ) -> RunReport[Transition[ObservationT, ActionT]]:
        return MatchRuntime(
            self.environment,
            self.participants,
            self.history_factory,
            self.renderer,
            self.feedback,
            self.resources,
            callbacks,
            self._ownership,
        ).run(self.context, self.rounds)
