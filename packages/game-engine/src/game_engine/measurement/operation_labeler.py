"""Convenience timer stages already use the measurement vocabulary."""

from typing import override

from game_engine.callbacks.events import Invocation
from game_engine.measurement.base import StageLabeler
from game_engine.measurement.samples import Operation


class OperationLabeler(StageLabeler[Operation]):
    @override
    def label(self, invocation: Invocation[Operation], /) -> Operation:
        return invocation.stage
