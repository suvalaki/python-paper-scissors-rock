"""Assemble and complete a session with fresh callback instrumentation."""

from dataclasses import dataclass
from typing import override

from game_benchmarks.observed import observed_timings
from game_benchmarks.settings import WorkloadSettings
from game_benchmarks.workloads.base import BenchmarkWorkload


@dataclass(frozen=True)
class ObservedWorkload(BenchmarkWorkload):
    settings: WorkloadSettings

    @override
    def __call__(self) -> None:
        observed_timings(self.settings)
