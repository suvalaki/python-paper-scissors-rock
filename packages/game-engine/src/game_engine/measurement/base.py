"""Declared stage labels let applications extend engine timing vocabulary."""

from abc import abstractmethod
from enum import Enum
from typing import Protocol

from game_engine.contracts.middleware.models import Invocation
from game_engine.measurement.samples import Operation


class StageLabeler[StageT: Enum](Protocol):
    @abstractmethod
    def label(self, invocation: Invocation[StageT], /) -> Operation | None:
        """Return a stable operation identity, or exclude this stage."""
        ...
