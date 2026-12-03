"""System clocks suitable for elapsed and process-time measurements."""

from time import perf_counter_ns, process_time_ns
from typing import override

from game_engine.contracts.measurement.base import Clock


class SystemClock(Clock):
    @override
    def wall_ns(self) -> int:
        return perf_counter_ns()

    @override
    def cpu_ns(self) -> int:
        return process_time_ns()
