"""A renderer's input and output types remain connected across a batch."""

from typing import assert_type

from python_starter.models import Message
from python_starter.rendering.base import Renderer
from python_starter.rendering.batch import render_batch
from python_starter.rendering.plain import PlainRenderer

renderer: Renderer[Message, str] = PlainRenderer()

# Message inputs and str outputs satisfy the declared renderer contract.
output: list[str] = render_batch([Message(text="hello")], renderer)
assert_type(output, list[str])
