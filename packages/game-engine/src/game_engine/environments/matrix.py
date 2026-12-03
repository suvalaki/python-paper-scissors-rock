"""Atomic scalar transitions over a symmetric zero-sum reward matrix."""

from collections.abc import Hashable
from typing import override

from game_engine.contracts.environments.base import Environment
from game_engine.domain.decisions import JointAction
from game_engine.domain.errors import InvalidActionError
from game_engine.domain.identities import PlayerId, SessionContext
from game_engine.domain.players import PlayerPair
from game_engine.domain.rewards import Reward
from game_engine.domain.state import MatrixObservation, MatrixState, RoundResult
from game_engine.domain.transitions import Continuing, PlayerTransition, Transition
from game_engine.rules.base import MatrixRules


class MatrixEnvironment[ActionT: Hashable](
    Environment[MatrixState[ActionT], MatrixObservation[ActionT], ActionT]
):
    """Only reset and successful joint actions replace the canonical snapshot."""

    def __init__(self, rules: MatrixRules[ActionT]) -> None:
        self._rules = rules
        self._state: MatrixState[ActionT] | None = None

    @property
    @override
    def state(self) -> MatrixState[ActionT]:
        if self._state is None:
            raise RuntimeError("reset the environment before use")
        return self._state

    @override
    def reset(
        self, context: SessionContext, /
    ) -> PlayerPair[MatrixObservation[ActionT]]:
        self._state = MatrixState(context, PlayerPair(Reward(0.0), Reward(0.0)))
        return self._observations(self.state)

    @override
    def observe(self, player: PlayerId, /) -> MatrixObservation[ActionT]:
        return self._observations(self.state).for_player(player)

    def _observations(
        self, state: MatrixState[ActionT]
    ) -> PlayerPair[MatrixObservation[ActionT]]:
        return PlayerPair(
            MatrixObservation(PlayerId.FIRST, self._rules.specification, state),
            MatrixObservation(PlayerId.SECOND, self._rules.specification, state),
        )

    @override
    def step(
        self, actions: JointAction[ActionT], /
    ) -> Transition[MatrixObservation[ActionT], ActionT]:
        before = self.state
        if (
            actions.decision.session != before.context.session
            or actions.decision.round_number != before.completed_rounds + 1
        ):
            raise InvalidActionError("decision does not identify the next round")
        rewards = self._rules.evaluate(actions.choices)
        scores = PlayerPair(
            Reward(before.scores.first.value + rewards.first.value),
            Reward(before.scores.second.value + rewards.second.value),
        )
        after = MatrixState(before.context, scores, RoundResult(actions, rewards))
        old_views, new_views = self._observations(before), self._observations(after)
        record = Transition(
            actions.decision,
            PlayerPair(
                PlayerTransition(
                    old_views.first,
                    actions.choices.first,
                    rewards.first,
                    new_views.first,
                ),
                PlayerTransition(
                    old_views.second,
                    actions.choices.second,
                    rewards.second,
                    new_views.second,
                ),
            ),
            Continuing(),
        )
        self._state = after
        return record
