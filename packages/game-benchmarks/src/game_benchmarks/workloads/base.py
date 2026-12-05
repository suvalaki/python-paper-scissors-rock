"""The complete work performed by one pyperf function invocation."""

from typing import Protocol


class BenchmarkWorkload(Protocol):
    def __call__(self) -> None: ...
