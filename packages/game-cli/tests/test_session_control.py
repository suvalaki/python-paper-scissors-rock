"""Pause/step and stop govern one runtime without blocking UI-thread control."""

from queue import Empty, Queue
from threading import Thread
from uuid import UUID

import pytest

from game_cli.sessions.control import PlaybackControl
from game_cli.sessions.participant import ControlledParticipant
from game_cli.sessions.states import Paused, Stopped
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.decisions import SelectedAction
from game_engine.domain.identities import SessionContext, SessionId
from game_engine.domain.outcomes import CancelledSession
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation, MatrixState
from game_engine.domain.transitions import Transition
from game_engine.duration.until_exit import UntilExit
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.history.retained import RetainedHistory
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_engine.runtime.results import RunReport, RuntimeEvent
from game_engine.runtime.session import SessionPlan

type Observation = MatrixObservation[int]
type Record = Transition[Observation, int]


class Fixed:
    def choose(self, observation: Observation, /) -> SelectedAction[int]:
        return SelectedAction(0)


class RoundLog:
    def __init__(self) -> None:
        self.rounds: Queue[int] = Queue()

    def render(self, event: RuntimeEvent[Observation, int], /) -> None:
        if isinstance(event, Transition):
            self.rounds.put(event.decision.round_number)


def test_pause_steps_exact_rounds_and_stop_releases_a_long_wait() -> None:
    control = PlaybackControl(60.0)
    control.pause()
    env = MatrixEnvironment(
        ZeroSumMatrixRules(MatrixSpecification(ChoiceCatalogue((0,)), ((0.0,),)))
    )
    log = RoundLog()
    plan = SessionPlan[MatrixState[int], Observation, int](
        SessionContext(SessionId(UUID(int=75))),
        UntilExit(),
        env,
        PlayerPair(ControlledParticipant(Fixed(), control), Fixed()),
        lambda: RetainedHistory[Record](2),
        log,
        PlayerPair((), ()),
    )
    reports: Queue[RunReport[Record]] = Queue()
    worker = Thread(target=lambda: reports.put(plan.run()))
    worker.start()
    try:
        with pytest.raises(Empty):
            log.rounds.get(timeout=0.03)
        control.step()
        assert log.rounds.get(timeout=2) == 1
        assert isinstance(control.state, Paused)
        with pytest.raises(Empty):
            log.rounds.get(timeout=0.03)
        control.step()
        assert log.rounds.get(timeout=2) == 2
        control.resume()
        with pytest.raises(Empty):
            log.rounds.get(timeout=0.03)
        control.stop()
        worker.join(timeout=2)
        assert not worker.is_alive()
        report = reports.get_nowait()
        assert isinstance(report.outcome, CancelledSession)
        assert report.outcome.progress.completed_rounds == 2
        assert isinstance(control.state, Stopped)
    finally:
        control.stop()
        worker.join(timeout=2)


@pytest.mark.parametrize("pace", [-1.0, float("nan"), float("inf")])
def test_invalid_pacing_is_rejected(pace: float) -> None:
    with pytest.raises(ValueError):
        PlaybackControl(pace)
