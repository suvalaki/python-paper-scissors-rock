"""Headless diagnostics have no concrete application workload."""

from typing import override

from game_benchmarks.profiles.base import ApplicationMeasurements
from game_engine.measurement.aggregates import BoundedTimings


class EmptyApplicationMeasurements(ApplicationMeasurements):
    @override
    def __call__(self, rounds: int, seed: int, sample_limit: int) -> BoundedTimings:
        return BoundedTimings(sample_limit)
