"""Shared typed lifecycle; concrete strategies own their memory and decisions."""

from abc import ABC, abstractmethod
from collections.abc import Hashable, Sequence
from typing import override

from game_engine.contracts.policies.base import FeedbackPolicy
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.feedback import (
    PolicyFeedback,
    RoundCompleted,
    SessionFinished,
    SessionStarted,
)
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation
from policy_support.response import best_response
from policy_support.sample import RoundSample
from policy_support.validation import completed_sample, validate_start


class HistoryPolicy[ActionT: Hashable](
    FeedbackPolicy[MatrixObservation[ActionT], ActionT], ABC
):
    """One active session per instance, with read-only, repeatable decisions."""

    def __init__(self, catalogue: ChoiceCatalogue[ActionT]) -> None:
        self._catalogue = catalogue
        self._current: MatrixObservation[ActionT] | None = None
        self._latest: RoundSample[ActionT] | None = None
        self._reset()

    @override
    def choose(self, observation: MatrixObservation[ActionT], /) -> ActionT:
        if self._current is None or observation != self._current:
            raise ValueError("choose requires the current active session observation")
        if self._latest is None:
            return self._opening(observation.specification)
        return self._select(observation.specification)

    @override
    def receive(
        self, event: PolicyFeedback[MatrixObservation[ActionT], ActionT], /
    ) -> None:
        if isinstance(event, SessionStarted):
            self._start(event)
        elif isinstance(event, RoundCompleted):
            self._complete(event)
        else:
            self._finish(event)

    def _start(self, event: SessionStarted[MatrixObservation[ActionT]]) -> None:
        if self._current is not None:
            raise ValueError("finish the active session before starting another")
        validate_start(event, self._catalogue.actions)
        self._reset()
        self._latest = None
        self._current = event.observation

    def _complete(
        self, event: RoundCompleted[MatrixObservation[ActionT], ActionT]
    ) -> None:
        if self._current is None:
            raise ValueError("start the policy before delivering completed rounds")
        sample = completed_sample(self._current, event)
        self._record(sample)
        self._latest = sample
        self._current = event.transition.after

    def _finish(self, event: SessionFinished) -> None:
        current = self._current
        if current is None:
            return
        if (
            event.session != current.state.context.session
            or event.player != current.player
            or event.completed_rounds < current.state.completed_rounds
        ):
            raise ValueError("session finish must match the current policy progress")
        self._current = None

    def _opening(self, specification: MatrixSpecification[ActionT]) -> ActionT:
        """Choose from the empty history at the start of a session."""
        return self._catalogue.actions[0]

    def _reset(self) -> None:
        """Reset concrete memory at session start."""

    def _record(self, sample: RoundSample[ActionT]) -> None:
        """Accept one newly completed round, never a pending decision."""

    @property
    def _last(self) -> RoundSample[ActionT]:
        if self._latest is None:
            raise RuntimeError("a reactive decision requires a completed round")
        return self._latest

    def _respond(
        self, specification: MatrixSpecification[ActionT], weights: Sequence[int]
    ) -> ActionT:
        if self._current is None:
            raise RuntimeError("a matrix response requires an active session")
        return best_response(specification, weights, self._current.player)

    def _counter(
        self, specification: MatrixSpecification[ActionT], action: ActionT
    ) -> ActionT:
        return self._respond(
            specification,
            [int(candidate == action) for candidate in self._catalogue.actions],
        )

    @abstractmethod
    def _select(self, specification: MatrixSpecification[ActionT]) -> ActionT: ...
