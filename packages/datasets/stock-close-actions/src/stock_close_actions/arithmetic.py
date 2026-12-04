"""Explicit decimal context makes transforms independent of ambient precision."""

from decimal import (
    ROUND_HALF_EVEN,
    Context,
    Decimal,
    DecimalException,
    DivisionByZero,
    InvalidOperation,
    Overflow,
    localcontext,
)

from stock_close_actions.validation import require_decimal


def percentage_change(previous: Decimal, current: Decimal) -> Decimal:
    require_decimal(previous, "previous close")
    require_decimal(current, "current close")
    if previous <= 0 or current <= 0:
        raise ValueError("percentage changes require positive closes")
    try:
        with localcontext(
            Context(
                prec=34,
                rounding=ROUND_HALF_EVEN,
                Emin=-999999,
                Emax=999999,
                capitals=1,
                clamp=0,
                flags=[],
                traps=[InvalidOperation, DivisionByZero, Overflow],
            )
        ):
            result = (current - previous) / previous * Decimal(100)
    except DecimalException as error:
        raise ValueError(
            "price change exceeds supported decimal arithmetic range"
        ) from error
    require_decimal(result, "percentage change")
    return result
