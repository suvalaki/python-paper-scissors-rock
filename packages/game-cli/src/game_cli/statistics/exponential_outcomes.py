"""A constant-space exponential average over completed outcome indicators."""

from collections.abc import Hashable
from typing import override

from game_cli.game import Record
from game_cli.statistics.base import OutcomeClassifier
from game_cli.statistics.models import RoundOutcome
from game_cli.statistics.reward_sign import RewardSignClassifier
from game_cli.statistics.trend_base import OutcomeTrendProjector
from game_cli.statistics.trends import (
    EmptyOutcomeTrend,
    ObservedOutcomeTrend,
    OutcomeShares,
    OutcomeTrend,
)
from game_engine.domain.identities import DecisionId, PlayerId
from game_engine.domain.validation import require_count


class ExponentialOutcomeProjection[ActionT: Hashable](OutcomeTrendProjector[ActionT]):
    __slots__ = ("_alpha", "_classifier", "_last", "_samples", "_shares", "_span")

    def __init__(
        self, span: int = 20, *, classifier: OutcomeClassifier[ActionT] | None = None
    ) -> None:
        require_count(span, minimum=1, name="outcome trend span")
        alpha = 2 / (span + 1)
        if alpha == 0:
            raise ValueError("outcome trend span exceeds numeric precision")
        self._span, self._alpha = span, alpha
        self._classifier = (
            RewardSignClassifier[ActionT]() if classifier is None else classifier
        )
        self._last: DecisionId | None = None
        self._shares: OutcomeShares | None = None
        self._samples = 0

    @property
    def alpha(self) -> float:
        return self._alpha

    @override
    def accept(self, record: Record[ActionT], /) -> None:
        decision = record.decision
        previous = self._last
        if previous is not None:
            if decision.session != previous.session:
                raise ValueError("outcome trends require one session")
            if decision == previous:
                return
        expected = 1 if previous is None else previous.round_number + 1
        if decision.round_number != expected:
            raise ValueError("outcome trends require committed rounds in order")
        self._validate(record)
        first = self._classifier.classify(record, PlayerId.FIRST)
        second = self._classifier.classify(record, PlayerId.SECOND)
        complements = {
            RoundOutcome.WIN: RoundOutcome.LOSS,
            RoundOutcome.DRAW: RoundOutcome.DRAW,
            RoundOutcome.LOSS: RoundOutcome.WIN,
        }
        if second is not complements[first]:
            raise ValueError("outcome trends require complementary player outcomes")
        sample = OutcomeShares(
            float(first is RoundOutcome.WIN),
            float(first is RoundOutcome.DRAW),
            float(first is RoundOutcome.LOSS),
        )
        prior = self._shares
        self._shares = sample if prior is None else self._advance(prior, sample)
        self._last = decision
        self._samples += 1

    def _validate(self, record: Record[ActionT]) -> None:
        for player in PlayerId:
            transition = record.players.for_player(player)
            before, after = transition.before.state, transition.after.state
            if (
                before.context.session != record.decision.session
                or after.context.session != record.decision.session
                or before.completed_rounds + 1 != record.decision.round_number
                or after.completed_rounds != record.decision.round_number
            ):
                raise ValueError("outcome trend record differs from its decision")

    def _advance(self, prior: OutcomeShares, sample: OutcomeShares) -> OutcomeShares:
        retain, alpha = 1 - self._alpha, self._alpha
        return OutcomeShares(
            retain * prior.first_win + alpha * sample.first_win,
            retain * prior.draw + alpha * sample.draw,
            retain * prior.second_win + alpha * sample.second_win,
        )

    @override
    def snapshot(self) -> OutcomeTrend:
        shares = self._shares
        if shares is None:
            return EmptyOutcomeTrend(self._span)
        return ObservedOutcomeTrend(self._span, self._samples, shares)
