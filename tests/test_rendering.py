"""Substitutable strategies and preserved generic input/output relationships."""

from typing import assert_type, override

from python_starter.models import Message
from python_starter.rendering.base import Renderer
from python_starter.rendering.batch import render_batch
from python_starter.rendering.json import JsonRenderer
from python_starter.rendering.plain import PlainRenderer


class LengthRenderer(Renderer[Message, int]):
    """A caller-defined capability with a different output type."""

    @override
    def render(self, value: Message, /) -> int:
        return len(value.text)


def test_plain_renderer_preserves_content() -> None:
    assert PlainRenderer().render(Message(text="hello, 世界")) == "hello, 世界"


def test_json_renderer_escapes_and_round_trips_text() -> None:
    message = Message(text='Hello "Python"\n世界')
    rendered = JsonRenderer().render(message)
    assert Message.model_validate_json(rendered) == message
    assert '\\"Python\\"' in rendered


def test_batch_accepts_a_generator_and_preserves_order() -> None:
    messages = (Message(text=text) for text in ["first", "second"])
    result = render_batch(messages, PlainRenderer())
    assert_type(result, list[str])
    assert result == ["first", "second"]


def test_custom_strategy_changes_output_type_without_changing_batch() -> None:
    result = render_batch([Message(text="hello"), Message(text="hi")], LengthRenderer())
    assert_type(result, list[int])
    assert result == [5, 2]


def test_structural_implementation_needs_no_inheritance() -> None:
    class NumberRenderer:
        def render(self, value: int, /) -> str:
            return str(value)

    result = render_batch([1, 20], NumberRenderer())
    assert_type(result, list[str])
    assert result == ["1", "20"]


def test_empty_batch_has_no_results() -> None:
    assert render_batch([], PlainRenderer()) == []
