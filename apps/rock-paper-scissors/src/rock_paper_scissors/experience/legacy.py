"""Preserve direct-command configuration/assembly instrumentation in richer views."""

from dataclasses import dataclass, field, replace
from typing import override

from game_cli.contracts.base import PresentationFactory, TextInput, TextOutput
from game_cli.experience.match import PreparedMatch
from game_cli.experience.models import MatchInformation
from game_cli.game import Observation, Record
from game_cli.labels.base import ActionLabels
from game_cli.sessions.control import PlaybackControl
from game_cli.sessions.participant import ControlledParticipant
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.players import PlayerPair
from game_engine.domain.state import MatrixState
from game_engine.duration.base import SessionDuration
from game_engine.history.retained import RetainedHistory
from game_engine.runtime.session import SessionPlan
from rock_paper_scissors.application import GameApplication
from rock_paper_scissors.commands import PlayCommand
from rock_paper_scissors.definition import LABELS
from rps_game_definition.game import Gesture


@dataclass(frozen=True, slots=True)
class LegacyPreparedMatch(PreparedMatch[Gesture]):
    application: GameApplication
    command: PlayCommand
    information: MatchInformation = field()
    duration: SessionDuration
    history_limit: int = 200

    @property
    @override
    def catalogue(self) -> ChoiceCatalogue[Gesture]:
        return self.application.definition.specification.catalogue

    @property
    @override
    def labels(self) -> ActionLabels[Gesture]:
        return LABELS

    @override
    def build(
        self,
        source: TextInput,
        output: TextOutput,
        presentation: PresentationFactory[Gesture],
        control: PlaybackControl,
    ) -> SessionPlan[MatrixState[Gesture], Observation[Gesture], Gesture]:
        definition = self.application.definition
        self.application.definition = replace(definition, presentation=presentation)
        try:
            plan = self.application.build(self.command, source, output)
        finally:
            self.application.definition = definition
        return replace(
            plan,
            rounds=self.duration,
            participants=PlayerPair(
                ControlledParticipant(plan.participants.first, control),
                plan.participants.second,
            ),
            history_factory=lambda: RetainedHistory[Record[Gesture]](
                self.history_limit
            ),
        )
