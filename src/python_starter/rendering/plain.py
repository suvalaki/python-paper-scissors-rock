"""Plain-text rendering strategy."""

from typing import override

from python_starter.models import Message
from python_starter.rendering.base import Renderer


class PlainRenderer(Renderer[Message, str]):
    """Render a message as normalized plain text."""

    @override
    def render(self, value: Message, /) -> str:
        return value.text
