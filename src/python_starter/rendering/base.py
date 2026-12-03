"""Generic capability contract declared before concrete strategies."""

from typing import Protocol


class Renderer[InputT, OutputT](Protocol):
    """Convert a specific input type into a specific output type."""

    def render(self, value: InputT, /) -> OutputT:
        """Render one value without changing it."""
        ...
