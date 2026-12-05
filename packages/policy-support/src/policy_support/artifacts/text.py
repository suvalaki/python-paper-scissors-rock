"""Text actions retain their domain type through the caller's catalogue."""

from typing import override

from policy_support.artifacts.base import ActionCodec


class TextActions[ActionT: str](ActionCodec[ActionT]):
    @property
    @override
    def identity(self) -> str:
        return "text-v1"

    @override
    def encode(self, action: ActionT, /) -> str:
        return action
