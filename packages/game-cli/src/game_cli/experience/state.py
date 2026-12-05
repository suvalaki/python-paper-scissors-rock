"""A presentation projection deduplicates and reconciles committed progress."""

from collections import deque
from collections.abc import Hashable

from game_cli.experience.models import MatchInformation, SessionSummary
from game_cli.game import Outcome, Record
from game_cli.statistics.base import OutcomeClassifier
from game_cli.statistics.exponential_outcomes import ExponentialOutcomeProjection
from game_cli.statistics.models import SessionStatistics, StatisticsUnavailable
from game_cli.statistics.projection import StatisticsProjection
from game_cli.statistics.trends import OutcomeTrend, UnavailableOutcomeTrend
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.identities import SessionId
from game_engine.domain.outcomes import RecordedProgress
from game_engine.domain.validation import require_count


class MatchState[ActionT: Hashable]:
    def __init__(
        self,
        information: MatchInformation,
        catalogue: ChoiceCatalogue[ActionT],
        capacity: int = 200,
        classifier: OutcomeClassifier[ActionT] | None = None,
    ) -> None:
        require_count(capacity, minimum=1, name="retained history capacity")
        self.information = information
        self.statistics = StatisticsProjection(catalogue, classifier)
        self.trends = ExponentialOutcomeProjection[ActionT](classifier=classifier)
        self._trend_failure: UnavailableOutcomeTrend | None = None
        self.recent: deque[Record[ActionT]] = deque(maxlen=capacity)
        self.failure: StatisticsUnavailable | None = None
        self.session: SessionId | None = None

    def bind(self, session: SessionId) -> None:
        if self.session is not None and self.session != session:
            raise ValueError("a match projection cannot be rebound to another session")
        self.session = session

    def belongs_to(self, session: SessionId) -> bool:
        return self.session is not None and session == self.session

    def accept(self, record: Record[ActionT]) -> bool:
        if not self.belongs_to(record.decision.session):
            return False
        if (
            self.recent
            and record.decision.round_number <= self.recent[-1].decision.round_number
        ):
            return False
        if self.failure is None:
            try:
                self.statistics.accept(record)
            except Exception as error:
                self.failure = _unavailable(error)
        if self._trend_failure is None:
            try:
                self.trends.accept(record)
            except Exception as error:
                self._trend_failure = UnavailableOutcomeTrend(
                    self.trends.snapshot().span, str(error) or type(error).__name__
                )
        self.recent.append(record)
        return True

    def trend_snapshot(self) -> OutcomeTrend:
        return self._trend_failure or self.trends.snapshot()

    def snapshot(self) -> SessionStatistics[ActionT] | StatisticsUnavailable:
        if self.failure is not None:
            return self.failure
        try:
            return self.statistics.snapshot()
        except Exception as error:
            self.failure = _unavailable(error)
            return self.failure

    def finish(self, outcome: Outcome[ActionT]) -> SessionSummary[ActionT]:
        if not self.belongs_to(outcome.session):
            raise ValueError("outcome does not identify this match")
        if isinstance(outcome.progress, RecordedProgress):
            record = outcome.progress.last_record
            if (
                not self.belongs_to(record.decision.session)
                or record.decision.round_number != outcome.progress.completed_rounds
            ):
                raise ValueError(
                    "canonical progress does not identify this match's final record"
                )
            self.accept(outcome.progress.last_record)
        if self.failure is None:
            try:
                self.statistics.reconcile(outcome)
            except Exception as error:
                self.failure = _unavailable(error)
        return SessionSummary(
            self.information, outcome, self.snapshot(), tuple(self.recent)
        )


def _unavailable(error: Exception) -> StatisticsUnavailable:
    return StatisticsUnavailable(str(error) or type(error).__name__)
