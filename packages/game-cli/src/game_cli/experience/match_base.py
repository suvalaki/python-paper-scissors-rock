"""Declare participant construction and the combined prepared-match capability."""

from abc import abstractmethod
from collections.abc import Hashable
from typing import Protocol

from game_cli.contracts.base import (
    ConsolePresentation,
    PresentationFactory,
    TextInput,
    TextOutput,
)
from game_cli.experience.models import MatchInformation
from game_cli.experience.participant_model import ConfiguredParticipant
from game_cli.game import Observation
from game_cli.labels.base import ActionLabels
from game_cli.sessions.control import PlaybackControl
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.state import MatrixState
from game_engine.runtime.session import SessionPlan


class ParticipantPlan[ActionT: Hashable](Protocol):
    @abstractmethod
    def build(
        self,
        source: TextInput,
        presentation: ConsolePresentation[Observation[ActionT], ActionT],
    ) -> ConfiguredParticipant[ActionT]: ...


class PreparedMatch[ActionT: Hashable](Protocol):
    @property
    @abstractmethod
    def information(self) -> MatchInformation: ...

    @property
    @abstractmethod
    def catalogue(self) -> ChoiceCatalogue[ActionT]: ...

    @property
    @abstractmethod
    def labels(self) -> ActionLabels[ActionT]: ...

    @property
    @abstractmethod
    def history_limit(self) -> int: ...

    @abstractmethod
    def build(
        self,
        source: TextInput,
        output: TextOutput,
        presentation: PresentationFactory[ActionT],
        control: PlaybackControl,
    ) -> SessionPlan[MatrixState[ActionT], Observation[ActionT], ActionT]: ...
