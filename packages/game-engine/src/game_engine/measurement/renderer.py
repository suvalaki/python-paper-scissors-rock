"""Time presentation independently of environment work."""

from typing import override

from game_engine.contracts.rendering.base import Renderer
from game_engine.measurement.samples import Operation
from game_engine.measurement.timing import OperationTimer


class TimedRenderer[EventT](Renderer[EventT]):
    def __init__(self, renderer: Renderer[EventT], timer: OperationTimer) -> None:
        self._renderer, self._timer = renderer, timer

    @override
    def render(self, event: EventT, /) -> None:
        self._timer.measure(Operation.RENDER, lambda: self._renderer.render(event))
