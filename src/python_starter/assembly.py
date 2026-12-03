"""Choose and construct a strategy once at the application boundary."""

from collections.abc import Callable, Mapping

from python_starter.models import Message
from python_starter.rendering.base import Renderer
from python_starter.rendering.json import JsonRenderer
from python_starter.rendering.plain import PlainRenderer
from python_starter.settings import OutputFormat, OutputSettings

_RENDERERS: Mapping[OutputFormat, Callable[[], Renderer[Message, str]]] = {
    "plain": PlainRenderer,
    "json": JsonRenderer,
}


def build_renderer(settings: OutputSettings) -> Renderer[Message, str]:
    """Assemble through the shared contract; strategies need no mode switches."""
    return _RENDERERS[settings.format]()
