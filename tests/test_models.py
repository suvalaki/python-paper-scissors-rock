"""Input-boundary validation and immutable valid state."""

import pytest
from pydantic import ValidationError

from python_starter.models import Message


def test_message_normalizes_surrounding_whitespace() -> None:
    assert Message(text="  hello  ").text == "hello"


@pytest.mark.parametrize("text", ["", " ", "\n\t"])
def test_blank_message_is_not_a_valid_state(text: str) -> None:
    with pytest.raises(ValidationError, match="at least 1 character"):
        Message(text=text)


def test_valid_message_cannot_be_mutated_into_invalid_state() -> None:
    message = Message(text="hello")
    with pytest.raises(ValidationError, match="frozen"):
        # Deliberately bypass the static guarantee to test runtime immutability.
        message.text = ""  # ty: ignore[invalid-assignment]


def test_unknown_message_fields_are_rejected() -> None:
    with pytest.raises(ValidationError, match="Extra inputs"):
        Message.model_validate({"text": "hello", "typo": "surprise"})
