"""Assemble callback timing and reject incomplete benchmark evidence."""

from collections.abc import Mapping
from enum import Enum

from game_benchmarks.errors import BenchmarkError
from game_engine.callbacks.dispatcher import CallbackDispatcher
from game_engine.callbacks.events import OperationEvent, RuntimeNotification
from game_engine.measurement.aggregates import BoundedTimings
from game_engine.measurement.base import StageLabeler
from game_engine.measurement.callback import TimingCallback
from game_engine.measurement.clock import SystemClock
from game_engine.measurement.samples import Operation


class BenchmarkTelemetry[StageT: Enum]:
    def __init__(self, sample_limit: int, labeler: StageLabeler[StageT]) -> None:
        self.timings = BoundedTimings(sample_limit)
        self._observer = TimingCallback(SystemClock(), self.timings, labeler)
        self.callbacks = CallbackDispatcher[
            OperationEvent[StageT] | RuntimeNotification
        ]((self._observer,))

    def require_healthy(self) -> None:
        diagnostics = self.callbacks.diagnostics()
        if diagnostics.total_failures:
            detail = (
                diagnostics.failures[0].message
                if diagnostics.failures
                else "failures were dropped"
            )
            raise BenchmarkError(f"benchmark callback telemetry failed: {detail}")
        if self._observer.pending_count:
            raise BenchmarkError(
                "benchmark callback telemetry has unfinished operations"
            )

    def require_counts(self, expected: Mapping[Operation, int]) -> None:
        self.require_healthy()
        counts = {item.operation: item.count for item in self.timings.snapshot()}
        for operation, count in expected.items():
            observed = counts.get(operation, 0)
            if observed != count:
                raise BenchmarkError(
                    f"benchmark callback telemetry incomplete for {operation}: "
                    f"expected {count}, recorded {observed}"
                )

    def require_minimums(self, expected: Mapping[Operation, int]) -> None:
        self.require_healthy()
        counts = {item.operation: item.count for item in self.timings.snapshot()}
        for operation, minimum in expected.items():
            if counts.get(operation, 0) < minimum:
                raise BenchmarkError(
                    f"benchmark callback telemetry incomplete for {operation}: "
                    f"expected at least {minimum}, recorded {counts.get(operation, 0)}"
                )


def session_counts(rounds: int) -> dict[Operation, int]:
    """Required operations for healthy completed or human-cancelled matrix play."""
    return {
        Operation.SESSION: 1,
        Operation.HISTORY_CREATE: 1,
        Operation.HISTORY_READ: 1,
        Operation.RESET: 1,
        Operation.TRANSITION: rounds,
        Operation.HISTORY_APPEND: rounds,
        Operation.ROUND: rounds,
        Operation.RENDER: rounds + 1,
    }
