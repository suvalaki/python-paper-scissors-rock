"""Applications may specialize how completed matrix rewards become outcomes."""

from abc import abstractmethod
from collections.abc import Hashable
from typing import Protocol

from game_cli.statistics.models import RoundOutcome, SessionStatistics
from game_engine.domain.identities import PlayerId
from game_engine.domain.outcomes import SessionOutcome
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import Transition


class OutcomeClassifier[ActionT: Hashable](Protocol):
    @abstractmethod
    def classify(
        self,
        record: Transition[MatrixObservation[ActionT], ActionT],
        player: PlayerId,
    ) -> RoundOutcome: ...


class StatisticsProjector[ActionT: Hashable](Protocol):
    @abstractmethod
    def accept(
        self, record: Transition[MatrixObservation[ActionT], ActionT]
    ) -> None: ...

    @abstractmethod
    def reconcile(
        self, outcome: SessionOutcome[Transition[MatrixObservation[ActionT], ActionT]]
    ) -> None: ...

    @abstractmethod
    def snapshot(self) -> SessionStatistics[ActionT]: ...
