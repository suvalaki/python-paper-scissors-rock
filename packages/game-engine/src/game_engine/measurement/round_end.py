"""Complete timing after a committed round is delivered and presented."""

from typing import override

from game_engine.contracts.rendering.base import Renderer
from game_engine.domain.transitions import Transition
from game_engine.measurement.rounds import RoundBoundary
from game_engine.runtime.results import RuntimeEvent


class RoundEndRenderer[ObservationT, ActionT](
    Renderer[RuntimeEvent[ObservationT, ActionT]]
):
    def __init__(
        self,
        renderer: Renderer[RuntimeEvent[ObservationT, ActionT]],
        boundary: RoundBoundary,
    ) -> None:
        self._renderer, self._boundary = renderer, boundary

    @override
    def render(self, event: RuntimeEvent[ObservationT, ActionT], /) -> None:
        try:
            self._renderer.render(event)
        finally:
            if isinstance(event, Transition):
                self._boundary.finish()
            else:
                self._boundary.cancel()
