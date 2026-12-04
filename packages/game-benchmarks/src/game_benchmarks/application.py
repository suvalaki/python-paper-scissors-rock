"""Measure console assembly through the same callbacks as application gameplay."""

from collections.abc import Hashable

from game_benchmarks.console_labels import ConsoleStageLabeler
from game_benchmarks.profiles.base import ConsoleProfile
from game_benchmarks.telemetry import BenchmarkTelemetry, session_counts
from game_benchmarks.validation import Workload, require_completed
from game_engine.measurement.aggregates import BoundedTimings
from game_engine.measurement.samples import Operation


class DiscardingOutput:
    def write(self, text: str, /) -> int:
        return len(text)

    def flush(self) -> None:
        pass


def application_timings[ActionT: Hashable](
    profile: ConsoleProfile[ActionT], rounds: int, seed: int, sample_limit: int
) -> BoundedTimings:
    telemetry = BenchmarkTelemetry(sample_limit, ConsoleStageLabeler())
    application, command = profile.configure(telemetry, rounds, seed)
    report = application.play(command, profile.input(rounds), DiscardingOutput())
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
