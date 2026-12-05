"""Validate feature records independently of policies and numerical frameworks."""

from datetime import datetime
from itertools import pairwise
from math import isfinite


def require_field_names(names: tuple[str, ...]) -> None:
    if not names or any(not name or name != name.strip() for name in names):
        raise ValueError("feature names must be explicit nonempty identifiers")
    if len(set(names)) != len(names):
        raise ValueError("feature names must be unique")


def require_numeric_values(values: tuple[float, ...]) -> None:
    if any(not isfinite(value) for value in values):
        raise ValueError("numeric feature values must be finite")


def require_column_lengths(lengths: tuple[int, ...], expected: int) -> None:
    if any(length != expected for length in lengths):
        raise ValueError("feature columns must align with observation times")


def require_times(times: tuple[datetime, ...], decision_at: datetime) -> None:
    if not times or decision_at.utcoffset() is None:
        raise ValueError(
            "observations need nonempty history and an aware decision cutoff"
        )
    if any(time.utcoffset() is None for time in times):
        raise ValueError("feature timestamps must be timezone aware")
    if any(a >= b for a, b in pairwise(times)):
        raise ValueError("feature timestamps must be strictly chronological")
    if times[-1] > decision_at:
        raise ValueError("future features cannot enter a decision observation")
