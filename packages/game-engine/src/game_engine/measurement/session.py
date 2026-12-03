"""Assemble timed delegates around the same session plan and core runtime."""

from typing import override

from game_engine.contracts.history.base import HistoryStore
from game_engine.contracts.sessions.base import RunnableSession
from game_engine.domain.players import PlayerPair
from game_engine.domain.transitions import Transition
from game_engine.measurement.environment import TimedEnvironment
from game_engine.measurement.feedback import TimedFeedback
from game_engine.measurement.history import TimedHistory
from game_engine.measurement.participant import TimedParticipant
from game_engine.measurement.renderer import TimedRenderer
from game_engine.measurement.round_end import RoundEndRenderer
from game_engine.measurement.round_start import RoundStartParticipant
from game_engine.measurement.rounds import RoundBoundary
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
        self._plan, self._timer = plan, timer
        boundary = RoundBoundary(timer)
        self._measured = SessionPlan(
            plan.context,
            plan.rounds,
            TimedEnvironment(plan.environment, timer),
            PlayerPair(
                RoundStartParticipant(
                    TimedParticipant(
                        plan.participants.first, timer, participant_operations.first
                    ),
                    boundary,
                ),
                TimedParticipant(
                    plan.participants.second, timer, participant_operations.second
                ),
            ),
            self._history,
            RoundEndRenderer(TimedRenderer(plan.renderer, timer), boundary),
            PlayerPair(
                tuple(
                    TimedFeedback(receiver, timer) for receiver in plan.feedback.first
                ),
                tuple(
                    TimedFeedback(receiver, timer) for receiver in plan.feedback.second
                ),
            ),
            plan.resources,
        )

    def _history(self) -> HistoryStore[Transition[ObservationT, ActionT]]:
        return TimedHistory(self._plan.history_factory(), self._timer)

    @override
    def run(self) -> RunReport[Transition[ObservationT, ActionT]]:
        return self._timer.measure(Operation.SESSION, self._measured.run)
