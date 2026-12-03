"""Validated input shared by rendering strategies."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints


class Message(BaseModel):
    """A nonblank message, normalized once at the input boundary."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)] = (
        "Hello, Python!"
    )
