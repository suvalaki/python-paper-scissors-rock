"""Configure and complete console gameplay using fresh scripted streams."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_benchmarks.application import application_timings
from game_benchmarks.profiles.base import ConsoleProfile
from game_benchmarks.settings import WorkloadSettings
from game_benchmarks.workloads.base import BenchmarkWorkload


@dataclass(frozen=True)
class ConsoleWorkload[ActionT: Hashable](BenchmarkWorkload):
    settings: WorkloadSettings
    profile: ConsoleProfile[ActionT]

    @override
    def __call__(self) -> None:
        application_timings(
            self.profile,
            self.settings.rounds,
            self.settings.seed,
            self.settings.sample_limit,
        )
