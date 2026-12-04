"""Strict JSON boundary helpers return typed values instead of leaking Any."""

from math import isfinite
from typing import TypeIs


def _object(value: object) -> TypeIs[dict[str, object]]:
    return isinstance(value, dict) and all(isinstance(key, str) for key in value)


def mapping(value: object, keys: set[str]) -> dict[str, object]:
    if not _object(value) or set(value) != keys:
        raise ValueError(f"expected object fields {sorted(keys)}")
    return value


def _list(value: object) -> TypeIs[list[object]]:
    return isinstance(value, list)


def sequence(value: object, length: int | None = None) -> list[object]:
    if not _list(value) or (length is not None and len(value) != length):
        raise ValueError("invalid array length/type")
    return value


def text(value: object) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError("expected nonempty text")
    return value


def integer(value: object, minimum: int = 0) -> int:
    if type(value) is not int or value < minimum:
        raise ValueError("expected an integer within its range")
    return value


def number(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("expected a finite number")
    try:
        if isfinite(value):
            return value
    except OverflowError as error:
        raise ValueError("number exceeds supported range") from error
    raise ValueError("expected a finite number")


def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result
