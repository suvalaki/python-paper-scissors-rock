"""Count fields reject booleans while accepting CLI integer text."""

from typing import Annotated

from pydantic import BeforeValidator


def reject_boolean(value: object) -> object:
    if isinstance(value, bool):
        raise ValueError("counts must be integers, not booleans")
    return value


type Count = Annotated[int, BeforeValidator(reject_boolean)]
