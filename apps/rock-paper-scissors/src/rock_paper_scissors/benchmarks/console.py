"""Configure and complete console gameplay using fresh scripted streams."""

from dataclasses import dataclass
from typing import override

from game_benchmarks.settings import WorkloadSettings
from game_benchmarks.workloads.base import BenchmarkWorkload
from rock_paper_scissors.benchmarks.application import application_timings


@dataclass(frozen=True)
class ConsoleWorkload(BenchmarkWorkload):
    settings: WorkloadSettings

    @override
    def __call__(self) -> None:
        application_timings(
            self.settings.rounds, self.settings.seed, self.settings.sample_limit
        )
