"""JSON rendering strategy."""

from typing import override

from python_starter.models import Message
from python_starter.rendering.base import Renderer


class JsonRenderer(Renderer[Message, str]):
    """Serialize the validated model as a JSON object."""

    @override
    def render(self, value: Message, /) -> str:
        return value.model_dump_json()
