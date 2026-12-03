"""Measured assembly preserves the exact terminal transcript and canonical result."""

import io

from game_cli.assembly import build_game
from game_cli.opponents.random import RandomOpponentSettings
from game_cli.participants.timed_input import TimedInput
from game_cli.rendering.timed_output import TimedOutput
from game_cli.settings import PlayCommand
from game_engine.domain.players import PlayerPair
from game_engine.measurement.aggregates import BoundedTimings
from game_engine.measurement.clock import SystemClock
from game_engine.measurement.samples import Operation
from game_engine.measurement.session import MeasuredSession
from game_engine.measurement.timing import OperationTimer


def test_measured_console_matches_normal_output() -> None:
    settings = PlayCommand(
        rounds=3, seed=42, random=RandomOpponentSettings(), fixed=None
    )
    direct_output, measured_output = io.StringIO(), io.StringIO()
    direct = build_game(
        settings,
        RandomOpponentSettings(),
        io.StringIO("rock\npaper\nscissors\n"),
        direct_output,
    ).run()
    timings = BoundedTimings(2)
    timer = OperationTimer(SystemClock(), timings)
    measured = build_game(
        settings,
        RandomOpponentSettings(),
        TimedInput(io.StringIO("rock\npaper\nscissors\n"), timer),
        TimedOutput(measured_output, timer),
    )
    result = MeasuredSession(
        measured, timer, PlayerPair(Operation.HUMAN_DECISION, Operation.POLICY_DECISION)
    ).run()
    assert (
        result.outcome.progress.completed_rounds
        == direct.outcome.progress.completed_rounds
        == 3
    )
    assert measured_output.getvalue() == direct_output.getvalue()
    by_operation = {item.operation: item for item in timings.snapshot()}
    assert by_operation[Operation.HUMAN_WAIT].count == 3
    assert by_operation[Operation.POLICY_DECISION].count == 3
    assert by_operation[Operation.OUTPUT].count > 3
