"""Shared behavior independent of input shape and output representation."""

from collections.abc import Iterable

from python_starter.rendering.base import Renderer


def render_batch[InputT, OutputT](
    values: Iterable[InputT], renderer: Renderer[InputT, OutputT]
) -> list[OutputT]:
    """Preserve order and the renderer's precise output type."""
    return [renderer.render(value) for value in values]
