"""Bijective prefix encoding and rolling updates over declared catalogue order."""

from collections.abc import Hashable
from typing import override

from game_engine.domain.choices import ChoiceCatalogue
from policy_support.tabular.encoding.base import RollingStateEncoder
from policy_support.tabular.history import JointHistory, JointMove
from policy_support.tabular.identities import StateId
from policy_support.tabular.space import HistorySpace


class JointHistoryEncoder[ActionT: Hashable](
    RollingStateEncoder[JointHistory[ActionT], StateId, JointMove[ActionT]]
):
    def __init__(
        self, catalogue: ChoiceCatalogue[ActionT], space: HistorySpace
    ) -> None:
        if len(catalogue.actions) != space.choice_count:
            raise ValueError("catalogue must match the declared choice count")
        self._catalogue, self._space = catalogue, space
        self._indices = {
            action: index for index, action in enumerate(catalogue.actions)
        }

    @property
    @override
    def initial(self) -> StateId:
        return StateId(0)

    @property
    @override
    def state_count(self) -> int:
        return self._space.shape.context_states

    @override
    def encode(self, observation: JointHistory[ActionT], /) -> StateId:
        offset = self._space.offset(len(observation.moves))
        code = 0
        for move in observation.moves:
            code = code * self._space.base + self._joint_index(move)
        return StateId(offset + code)

    @override
    def decode(self, state: StateId, /) -> JointHistory[ActionT]:
        length = self._space.length(state)
        code = state.index - self._space.offset(length)
        moves: list[JointMove[ActionT]] = []
        for _ in range(length):
            code, joint = divmod(code, self._space.base)
            own, opponent = divmod(joint, self._space.choice_count)
            moves.append(
                JointMove(
                    self._catalogue.actions[own], self._catalogue.actions[opponent]
                )
            )
        return JointHistory(tuple(reversed(moves)))

    @override
    def advance(self, state: StateId, move: JointMove[ActionT], /) -> StateId:
        length = self._space.length(state)
        joint = self._joint_index(move)
        if self._space.history_length == 0:
            return self.initial
        code = state.index - self._space.offset(length)
        if length == self._space.history_length:
            code %= self._space.width(length - 1)
        next_length = min(length + 1, self._space.history_length)
        return StateId(
            self._space.offset(next_length) + code * self._space.base + joint
        )

    def _joint_index(self, move: JointMove[ActionT]) -> int:
        try:
            return (
                self._indices[move.own] * self._space.choice_count
                + self._indices[move.opponent]
            )
        except (KeyError, TypeError) as error:
            raise ValueError(
                "joint move actions must belong to the catalogue"
            ) from error
