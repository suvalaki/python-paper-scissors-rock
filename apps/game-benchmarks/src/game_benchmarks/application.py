"""Measure the same console assembly with scripted input and discarded output."""

import io

from game_cli.assembly import build_game
from game_cli.opponents.random import RandomOpponentSettings
from game_cli.participants.timed_input import TimedInput
from game_cli.rendering.timed_output import TimedOutput
from game_cli.settings import PlayCommand
from game_engine.domain.outcomes import CompletedSession
from game_engine.domain.players import PlayerPair
from game_engine.measurement.aggregates import BoundedTimings
from game_engine.measurement.clock import SystemClock
from game_engine.measurement.samples import Operation
from game_engine.measurement.session import MeasuredSession
from game_engine.measurement.timing import OperationTimer


class DiscardingOutput:
    def write(self, text: str, /) -> int:
        return len(text)

    def flush(self) -> None:
        pass


def application_timings(rounds: int, seed: int, sample_limit: int) -> BoundedTimings:
    timings = BoundedTimings(sample_limit)
    timer = OperationTimer(SystemClock(), timings)
    settings = timer.measure(
        Operation.CONFIGURATION,
        lambda: PlayCommand(
            rounds=rounds, seed=seed, random=RandomOpponentSettings(), fixed=None
        ),
    )
    source = TimedInput(io.StringIO("rock\n" * rounds), timer)
    output = TimedOutput(DiscardingOutput(), timer)
    plan = timer.measure(
        Operation.ASSEMBLY,
        lambda: build_game(settings, RandomOpponentSettings(), source, output),
    )
    report = MeasuredSession(
        plan, timer, PlayerPair(Operation.HUMAN_DECISION, Operation.POLICY_DECISION)
    ).run()
    if not isinstance(report.outcome, CompletedSession) or report.diagnostics:
        raise RuntimeError("application benchmark failed")
    return timings
