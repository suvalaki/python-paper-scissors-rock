"""Headless runs consume the same typed events without output."""

from typing import override

from game_engine.contracts.rendering.base import Renderer


class NullRenderer[EventT](Renderer[EventT]):
    """Discard presentation while preserving the event contract."""

    @override
    def render(self, event: EventT, /) -> None:
        pass
