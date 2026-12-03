"""Observe the same runtime stages used by every other callback consumer."""

from typing import override

from game_engine.callbacks.combined import CombinedCallbacks
from game_engine.callbacks.dispatcher import CallbackDispatcher
from game_engine.callbacks.events import RuntimeCallbackEvent
from game_engine.contracts.sessions.base import RunnableSession
from game_engine.domain.players import PlayerPair
from game_engine.domain.transitions import Transition
from game_engine.measurement.labels import RuntimeStageLabeler
from game_engine.measurement.samples import Operation
from game_engine.measurement.timing import OperationTimer
from game_engine.runtime.results import RunReport
from game_engine.runtime.session import SessionPlan


class MeasuredSession[StateT, ObservationT, ActionT](
    RunnableSession[Transition[ObservationT, ActionT]]
):
    def __init__(
        self,
        plan: SessionPlan[StateT, ObservationT, ActionT],
        timer: OperationTimer,
        participant_operations: PlayerPair[Operation],
    ) -> None:
        self._plan = plan
        measured = CallbackDispatcher[RuntimeCallbackEvent[ObservationT, ActionT]](
            (timer.callback(RuntimeStageLabeler(participant_operations)),)
        )
        self._callbacks = (
            measured
            if plan.callbacks is None
            else CombinedCallbacks((plan.callbacks, measured))
        )

    @override
    def run(self) -> RunReport[Transition[ObservationT, ActionT]]:
        return self._plan.run_with_callbacks(self._callbacks)
