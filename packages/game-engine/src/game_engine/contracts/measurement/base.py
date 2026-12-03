"""A typed measurement destination for later instrumentation."""

from abc import abstractmethod
from typing import Protocol


class MeasurementSink[SampleT](Protocol):
    """Record a declared sample shape without prescribing its collection."""

    @abstractmethod
    def record(self, sample: SampleT, /) -> None: ...
