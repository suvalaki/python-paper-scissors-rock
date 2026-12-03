"""Intentional static errors; run the explicit ty command in the README."""

from python_starter.models import Message
from python_starter.rendering.base import Renderer
from python_starter.rendering.batch import render_batch
from python_starter.rendering.plain import PlainRenderer

renderer: Renderer[Message, str] = PlainRenderer()

# Expected invalid-assignment: the renderer returns str, not int.
wrong_output: list[int] = render_batch([Message(text="hello")], renderer)

# Expected invalid-argument-type: the renderer accepts Message, not int.
wrong_input: list[str] = render_batch([123], renderer)
