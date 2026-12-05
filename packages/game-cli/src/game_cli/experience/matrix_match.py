"""Assemble two typed seats into the engine's single matrix-match runtime."""

from collections.abc import Hashable
from dataclasses import dataclass, field
from typing import override
from uuid import uuid4

from game_cli.contracts.base import PresentationFactory, TextInput, TextOutput
from game_cli.experience.match_base import ParticipantPlan, PreparedMatch
from game_cli.experience.models import MatchInformation
from game_cli.game import Observation, Record
from game_cli.labels.base import ActionLabels
from game_cli.sessions.control import PlaybackControl
from game_cli.sessions.participant import ControlledParticipant
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.identities import SessionContext, SessionId
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixState
from game_engine.domain.validation import require_count
from game_engine.duration.base import SessionDuration
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.history.retained import RetainedHistory
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_engine.runtime.session import SessionPlan


@dataclass(frozen=True, slots=True)
class MatrixMatch[ActionT: Hashable](PreparedMatch[ActionT]):
    specification: MatrixSpecification[ActionT]
    labels: ActionLabels[ActionT] = field()
    participants: PlayerPair[ParticipantPlan[ActionT]]
    information: MatchInformation = field()
    duration: SessionDuration
    seed: int | None = None
    history_limit: int = 200

    def __post_init__(self) -> None:
        require_count(self.history_limit, minimum=1, name="retained history capacity")

    @property
    @override
    def catalogue(self) -> ChoiceCatalogue[ActionT]:
        return self.specification.catalogue

    @override
    def build(
        self,
        source: TextInput,
        output: TextOutput,
        presentation: PresentationFactory[ActionT],
        control: PlaybackControl,
    ) -> SessionPlan[MatrixState[ActionT], Observation[ActionT], ActionT]:
        renderer = presentation.build(output)
        first = self.participants.first.build(source, renderer)
        second = self.participants.second.build(source, renderer)
        return SessionPlan(
            SessionContext(SessionId(uuid4()), self.seed),
            self.duration,
            MatrixEnvironment(ZeroSumMatrixRules(self.specification)),
            PlayerPair(
                ControlledParticipant(first.participant, control), second.participant
            ),
            lambda: RetainedHistory[Record[ActionT]](self.history_limit),
            renderer,
            PlayerPair(first.feedback, second.feedback),
        )
