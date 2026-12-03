"""A typed measurement destination for later instrumentation."""

from abc import abstractmethod
from typing import Protocol


class MeasurementSink[SampleT](Protocol):
    """Record a declared sample shape without prescribing its collection."""

    @abstractmethod
    def record(self, sample: SampleT, /) -> None: ...


class Clock(Protocol):
    """Separate monotonic wall time from process CPU consumption."""

    @abstractmethod
    def wall_ns(self) -> int: ...

    @abstractmethod
    def cpu_ns(self) -> int: ...
