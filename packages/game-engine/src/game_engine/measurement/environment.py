"""Environment timing delegates state and preserves transition identity."""

from typing import override

from game_engine.contracts.environments.base import Environment
from game_engine.domain.decisions import JointAction
from game_engine.domain.identities import PlayerId, SessionContext
from game_engine.domain.players import PlayerPair
from game_engine.domain.transitions import Transition
from game_engine.measurement.samples import Operation
from game_engine.measurement.timing import OperationTimer


class TimedEnvironment[StateT, ObservationT, ActionT](
    Environment[StateT, ObservationT, ActionT]
):
    def __init__(
        self,
        environment: Environment[StateT, ObservationT, ActionT],
        timer: OperationTimer,
    ) -> None:
        self._environment, self._timer = environment, timer

    @property
    @override
    def state(self) -> StateT:
        return self._environment.state

    @override
    def reset(self, context: SessionContext, /) -> PlayerPair[ObservationT]:
        return self._timer.measure(
            Operation.RESET, lambda: self._environment.reset(context)
        )

    @override
    def observe(self, player: PlayerId, /) -> ObservationT:
        return self._environment.observe(player)

    @override
    def step(
        self, actions: JointAction[ActionT], /
    ) -> Transition[ObservationT, ActionT]:
        return self._timer.measure(
            Operation.TRANSITION, lambda: self._environment.step(actions)
        )
