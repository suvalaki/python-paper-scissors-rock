"""Persisted action tokens are already encoded; retain the original codec identity."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class EncodedActions:
    schema: str

    @property
    def identity(self) -> str:
        return self.schema

    def encode(self, action: str, /) -> str:
        return action
