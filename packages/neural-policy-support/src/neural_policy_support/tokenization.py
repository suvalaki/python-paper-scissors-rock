"""Deterministic text preparation is shared by training and inference."""

import re
from dataclasses import dataclass
from hashlib import blake2s


@dataclass(frozen=True, slots=True)
class HashTokenizer:
    vocabulary_size: int = 4096
    token_count: int = 24

    def __post_init__(self) -> None:
        if self.vocabulary_size < 2 or self.token_count < 1:
            raise ValueError("tokenizer needs a vocabulary and positive token capacity")

    @property
    def identity(self) -> tuple[str, int, int]:
        return ("blake2s-word-v1", self.vocabulary_size, self.token_count)

    def encode(self, texts: tuple[str, ...]) -> tuple[int, ...]:
        words = [
            word for text in texts for word in re.findall(r"[^\W_]+", text.casefold())
        ]
        tokens = tuple(
            1
            + int.from_bytes(blake2s(word.encode(), digest_size=4).digest(), "big")
            % (self.vocabulary_size - 1)
            for word in words[-self.token_count :]
        )
        return tokens + (0,) * (self.token_count - len(tokens))
