"""Aggregate committed records once without retaining the complete trajectory."""

from collections.abc import Hashable
from typing import override

from game_cli.statistics.accumulator import PlayerAccumulator
from game_cli.statistics.base import OutcomeClassifier, StatisticsProjector
from game_cli.statistics.models import SessionStatistics
from game_cli.statistics.reward_sign import RewardSignClassifier
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.identities import DecisionId, PlayerId
from game_engine.domain.outcomes import RecordedProgress, SessionOutcome
from game_engine.domain.players import PlayerPair
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import Transition


class StatisticsProjection[ActionT: Hashable](StatisticsProjector[ActionT]):
    def __init__(
        self,
        catalogue: ChoiceCatalogue[ActionT],
        classifier: OutcomeClassifier[ActionT] | None = None,
    ) -> None:
        self._catalogue = catalogue
        self._classifier = (
            RewardSignClassifier[ActionT]() if classifier is None else classifier
        )
        self._players = PlayerPair(
            PlayerAccumulator(catalogue), PlayerAccumulator(catalogue)
        )
        self._last: DecisionId | None = None
        self._scores = PlayerPair(0.0, 0.0)

    @override
    def accept(self, record: Transition[MatrixObservation[ActionT], ActionT]) -> None:
        decision = record.decision
        if self._last is not None:
            if decision.session != self._last.session:
                raise ValueError("statistics require one session")
            if decision.round_number <= self._last.round_number:
                return
        expected = 1 if self._last is None else self._last.round_number + 1
        if decision.round_number != expected:
            raise ValueError("statistics require every committed round in order")
        self._validate(record)
        outcomes = PlayerPair(
            self._classifier.classify(record, PlayerId.FIRST),
            self._classifier.classify(record, PlayerId.SECOND),
        )
        for player in PlayerId:
            self._players.for_player(player).accept(
                record.players.for_player(player).action, outcomes.for_player(player)
            )
        scores = record.players.first.after.state.scores
        self._scores = PlayerPair(scores.first.value, scores.second.value)
        self._last = decision

    def _validate(
        self, record: Transition[MatrixObservation[ActionT], ActionT]
    ) -> None:
        for player in PlayerId:
            transition = record.players.for_player(player)
            observation = transition.after
            if (
                transition.action not in self._catalogue.actions
                or observation.specification.catalogue != self._catalogue
                or observation.state.context.session != record.decision.session
                or observation.state.completed_rounds != record.decision.round_number
            ):
                raise ValueError("statistics record differs from the declared game")

    @override
    def reconcile(
        self, outcome: SessionOutcome[Transition[MatrixObservation[ActionT], ActionT]]
    ) -> None:
        if isinstance(outcome.progress, RecordedProgress):
            if (
                outcome.progress.last_record.decision.session != outcome.session
                or outcome.progress.last_record.decision.round_number
                != outcome.progress.completed_rounds
            ):
                raise ValueError(
                    "canonical progress does not identify its final record"
                )
            self.accept(outcome.progress.last_record)
        count = 0 if self._last is None else self._last.round_number
        if count != outcome.progress.completed_rounds:
            raise ValueError("statistics differ from canonical completed progress")

    @override
    def snapshot(self) -> SessionStatistics[ActionT]:
        return SessionStatistics(
            0 if self._last is None else self._last.round_number,
            PlayerPair(
                self._players.first.snapshot(self._scores.first),
                self._players.second.snapshot(self._scores.second),
            ),
            self._last,
        )
