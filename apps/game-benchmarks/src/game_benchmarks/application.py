"""Measure console assembly through the same callbacks as application gameplay."""

import io

from game_benchmarks.console_labels import ConsoleStageLabeler
from game_benchmarks.telemetry import BenchmarkTelemetry, session_counts
from game_benchmarks.validation import Workload, require_completed
from game_cli.application import GameApplication
from game_cli.callbacks.events import ConsoleStage
from game_cli.commands.play import PlayCommand
from game_engine.contracts.middleware.models import RuntimeStage
from game_engine.measurement.aggregates import BoundedTimings
from game_engine.measurement.samples import Operation


class DiscardingOutput:
    def write(self, text: str, /) -> int:
        return len(text)

    def flush(self) -> None:
        pass


def configure_game(
    telemetry: BenchmarkTelemetry[RuntimeStage | ConsoleStage], rounds: int, seed: int
) -> tuple[GameApplication, PlayCommand]:
    application = GameApplication(callbacks=telemetry.callbacks)
    command = application.configure(
        [
            "play",
            "--rounds",
            str(rounds),
            "--seed",
            str(seed),
            "random",
            "--seed",
            str(seed),
        ]
    )
    return application, command


def application_timings(rounds: int, seed: int, sample_limit: int) -> BoundedTimings:
    telemetry = BenchmarkTelemetry(sample_limit, ConsoleStageLabeler())
    application, command = configure_game(telemetry, rounds, seed)
    report = application.play(
        command, io.StringIO("rock\n" * rounds), DiscardingOutput()
    )
    telemetry.require_healthy()
    require_completed(report, rounds, Workload.APPLICATION)
    expected = session_counts(rounds)
    expected.update(
        {
            Operation.CONFIGURATION: 1,
            Operation.ASSEMBLY: 1,
            Operation.HUMAN_DECISION: rounds,
            Operation.POLICY_DECISION: rounds,
            Operation.PROMPT: rounds,
            Operation.HUMAN_WAIT: rounds,
            Operation.INPUT_VALIDATION: rounds,
        }
    )
    telemetry.require_counts(expected)
    telemetry.require_minimums({Operation.OUTPUT: rounds + 1})
    return telemetry.timings
