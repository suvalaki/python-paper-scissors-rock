"""Invalid source values and incomplete session ranges fail before publication."""

from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from typing import cast

import pytest
from dataset_tests.stock_support import AS_OF, FixturePriceSource, fixture_prices
from pydantic import ValidationError

from stock_close_actions.prices import DailyClose
from stock_close_actions.settings import StockCloseActionsSettings


@pytest.mark.parametrize(
    "value",
    [
        0,
        -1,
        True,
        False,
        100.0,
        "100",
        Decimal(0),
        Decimal(-1),
        Decimal("NaN"),
        Decimal("Infinity"),
    ],
)
def test_price_domain_rejects_invalid_values(value: object) -> None:
    prices = fixture_prices((Decimal(100), Decimal(101)))
    with pytest.raises(ValueError):
        DailyClose(prices.closes[0].session, cast("Decimal", value), AS_OF)


def test_snapshot_rejects_duplicates_gaps_disorder_future_and_extent() -> None:
    prices = fixture_prices((Decimal(100), Decimal(101), Decimal(102)))
    for closes in (
        prices.closes[:2],
        tuple(reversed(prices.closes)),
        (prices.closes[0], prices.closes[0], prices.closes[2]),
        (
            prices.closes[0],
            prices.closes[1],
            replace(prices.closes[2], available_at=AS_OF + timedelta(seconds=1)),
        ),
    ):
        with pytest.raises(ValueError):
            replace(prices, closes=closes)
    with pytest.raises(ValueError):
        replace(
            prices,
            expected_sessions=(
                prices.expected_sessions[0],
                prices.expected_sessions[2],
            ),
        )
    with pytest.raises(ValueError):
        replace(prices, fetched_at=AS_OF - timedelta(seconds=1))
    with pytest.raises(ValueError):
        replace(
            prices, request=replace(prices.request, as_of=AS_OF.replace(tzinfo=None))
        )


@pytest.mark.parametrize("count", [True, 1.0, 0, -1])
def test_provider_settings_keep_strict_counts(count: object) -> None:
    prices = fixture_prices((Decimal(100), Decimal(101)))
    request = prices.request
    with pytest.raises(ValidationError):
        StockCloseActionsSettings.model_validate(
            {
                "record_count": count,
                "instrument": request.instrument,
                "start_session": request.start_session,
                "end_session": request.end_session,
                "basis": request.basis,
                "as_of": request.as_of,
            }
        )


def test_settings_preserve_request_values() -> None:
    prices = fixture_prices((Decimal(100), Decimal(101)))
    request = prices.request
    settings = StockCloseActionsSettings(
        record_count=1,
        instrument=request.instrument,
        start_session=request.start_session,
        end_session=request.end_session,
        basis=request.basis,
        as_of=request.as_of,
    )
    assert settings.record_count == 1
    assert FixturePriceSource(prices).snapshot.request == request
