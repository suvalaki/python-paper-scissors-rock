"""Persisted training tokens are already encoded; retain the original codec identity."""

from dataclasses import dataclass
from typing import override

from policy_support.artifacts.base import ActionCodec


@dataclass(frozen=True, slots=True)
class EncodedActions(ActionCodec[str]):
    schema: str

    @property
    @override
    def identity(self) -> str:
        return self.schema

    @override
    def encode(self, action: str, /) -> str:
        return action
