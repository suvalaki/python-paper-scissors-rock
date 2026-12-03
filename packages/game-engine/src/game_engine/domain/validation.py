"""Shared scalar invariants for trusted domain records."""

from math import isfinite


def require_count(value: int, *, minimum: int, name: str) -> None:
    """Reject boolean counters and values below the declared lower bound."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(
            f"{name} must be an integer greater than or equal to {minimum}"
        )


def require_finite(value: float, *, name: str) -> None:
    """Keep non-finite values out of numerical domain records."""
    if isinstance(value, bool) or not isfinite(value):
        raise ValueError(f"{name} must be a finite number")
