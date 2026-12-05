"""Validate feature shapes and values without a numerical framework."""

from math import isfinite


def require_aligned_windows(
    numeric: tuple[tuple[float, ...], ...],
    news: tuple[tuple[int, ...], ...],
    mask: tuple[bool, ...],
) -> None:
    if not numeric or len({len(numeric), len(news), len(mask)}) != 1:
        raise ValueError("feature channels must have the same nonempty window")


def require_rectangle[ValueT](rows: tuple[tuple[ValueT, ...], ...], name: str) -> None:
    if not rows[0] or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError(f"{name} features require a rectangular nonempty channel")


def require_finite_values(rows: tuple[tuple[float, ...], ...]) -> None:
    if any(not isfinite(value) for row in rows for value in row):
        raise ValueError("numeric features must be finite")


def require_token_indices(rows: tuple[tuple[int, ...], ...]) -> None:
    if any(type(token) is not int or token < 0 for row in rows for token in row):
        raise ValueError("news token indices must be nonnegative integers")
