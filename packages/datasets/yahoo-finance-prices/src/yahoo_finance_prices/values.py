"""Strict primitive parsing at the external library boundary."""

from decimal import Decimal, InvalidOperation
from typing import TypeIs

from stock_close_actions.validation import require_decimal
from yahoo_finance_prices.errors import YahooSourceError


def is_mapping(value: object) -> TypeIs[dict[str, object]]:
    return isinstance(value, dict) and all(isinstance(key, str) for key in value)


def is_list(value: object) -> TypeIs[list[object]]:
    return isinstance(value, list)


def objects(value: object) -> list[object]:
    if not is_list(value):
        raise YahooSourceError("Yahoo response field must be an array")
    return value


def text(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise YahooSourceError("Yahoo metadata field must be nonblank text")
    return value


def decimal_close(value: object) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise YahooSourceError("Yahoo close must be numeric")
    try:
        result = Decimal(str(value))
    except InvalidOperation as error:
        raise YahooSourceError("invalid Yahoo close") from error
    require_decimal(result, "Yahoo close")
    if result <= 0:
        raise YahooSourceError("Yahoo close must be positive")
    return result
