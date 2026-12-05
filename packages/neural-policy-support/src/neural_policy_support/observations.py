"""Immutable, owned neural features at the domain-to-backend boundary."""

from dataclasses import dataclass

from neural_policy_support.validation import (
    require_aligned_windows,
    require_finite_values,
    require_rectangle,
    require_token_indices,
)


@dataclass(frozen=True, slots=True)
class FeatureWindow:
    numeric: tuple[tuple[float, ...], ...]
    news: tuple[tuple[int, ...], ...]
    mask: tuple[bool, ...]

    def __post_init__(self) -> None:
        require_aligned_windows(self.numeric, self.news, self.mask)
        require_rectangle(self.numeric, "numeric")
        require_rectangle(self.news, "news")
        require_finite_values(self.numeric)
        require_token_indices(self.news)
