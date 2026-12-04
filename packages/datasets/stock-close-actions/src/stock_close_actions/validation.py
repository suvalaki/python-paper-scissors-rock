"""Strict domain values avoid implicit coercion at a price-source boundary."""

from collections.abc import Hashable
from datetime import datetime, timedelta
from decimal import Decimal


def require_decimal(value: Decimal, name: str) -> None:
    if not isinstance(value, Decimal) or not value.is_finite():
        raise ValueError(f"{name} must be a finite Decimal")


def require_utc(value: datetime, name: str) -> None:
    if (
        not isinstance(value, datetime)
        or value.tzinfo is None
        or value.utcoffset() != timedelta(0)
    ):
        raise ValueError(f"{name} must be an aware UTC datetime")


def require_identities[IdentityT: Hashable](
    values: tuple[IdentityT, ...], name: str
) -> None:
    if not isinstance(values, tuple) or not values or len(set(values)) != len(values):
        raise ValueError(f"{name} must be nonempty immutable unique identities")
