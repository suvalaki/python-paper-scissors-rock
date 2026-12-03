"""Full-run aggregates plus a bounded recent window for latency quantiles."""

from collections import deque
from dataclasses import dataclass
from math import ceil
from typing import override

from game_engine.contracts.measurement.base import MeasurementSink
from game_engine.domain.validation import require_count, require_finite
from game_engine.measurement.samples import Operation, Timing


@dataclass(frozen=True, slots=True)
class TimingSummary:
    operation: Operation
    count: int
    total_wall_ns: int
    total_cpu_ns: int
    min_wall_ns: int
    max_wall_ns: int
    recent_wall_ns: tuple[int, ...]

    def quantile_ns(self, fraction: float) -> int:
        require_finite(fraction, name="quantile fraction")
        if not 0 <= fraction <= 1:
            raise ValueError("quantile fraction must be between zero and one")
        ordered = sorted(self.recent_wall_ns)
        return ordered[max(0, ceil(fraction * len(ordered)) - 1)]


@dataclass(slots=True)
class _Accumulator:
    samples: deque[int]
    count: int = 0
    wall: int = 0
    cpu: int = 0
    minimum: int = 0
    maximum: int = 0

    def add(self, sample: Timing) -> None:
        self.minimum = (
            min(self.minimum, sample.wall_ns) if self.count else sample.wall_ns
        )
        self.maximum = max(self.maximum, sample.wall_ns)
        self.count += 1
        self.wall += sample.wall_ns
        self.cpu += sample.cpu_ns
        self.samples.append(sample.wall_ns)


class BoundedTimings(MeasurementSink[Timing]):
    """Memory is bounded by operation count times sample_limit, not round count."""

    def __init__(self, sample_limit: int = 1024) -> None:
        require_count(sample_limit, minimum=1, name="sample limit")
        self._limit = sample_limit
        self._operations: dict[Operation, _Accumulator] = {}

    @override
    def record(self, sample: Timing, /) -> None:
        accumulator = self._operations.get(sample.operation)
        if accumulator is None:
            accumulator = _Accumulator(deque(maxlen=self._limit))
            self._operations[sample.operation] = accumulator
        accumulator.add(sample)

    def snapshot(self) -> tuple[TimingSummary, ...]:
        return tuple(
            TimingSummary(
                operation,
                accumulator.count,
                accumulator.wall,
                accumulator.cpu,
                accumulator.minimum,
                accumulator.maximum,
                tuple(accumulator.samples),
            )
            for operation, accumulator in self._operations.items()
        )
