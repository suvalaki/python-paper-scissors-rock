"""Library integration uses explicit adjustment flags and strict table decoding."""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING
from zoneinfo import ZoneInfo

import pandas as pd
import pytest
from dataset_tests.stock_support import fixture_prices

from stock_close_actions.prices import CloseBasis
from yahoo_finance_prices.client import LibraryYahooClient
from yahoo_finance_prices.decoding import decode_response
from yahoo_finance_prices.errors import YahooSourceError

if TYPE_CHECKING:
    from stock_close_actions.prices import PriceRequest


def test_library_flags_basis_and_end_exclusivity(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests: list[dict[str, object]] = []
    symbols: list[str] = []
    frame = pd.DataFrame(
        {"Close": [100.0, 102.0], "Adj Close": [50.0, 51.0]},
        index=pd.DatetimeIndex(["2026-11-23", "2026-11-24"], tz="America/New_York"),
    )

    class Ticker:
        def __init__(self, symbol: str) -> None:
            symbols.append(symbol)

        def history(self, **kwargs: object) -> pd.DataFrame:
            requests.append(kwargs)
            return frame

        def get_history_metadata(self) -> dict[str, object]:
            return {
                "symbol": "TEST",
                "exchangeName": "NYQ",
                "currency": "USD",
                "exchangeTimezoneName": "America/New_York",
            }

    monkeypatch.setattr("yahoo_finance_prices.client.yfinance.Ticker", Ticker)
    from dataclasses import replace

    request = fixture_prices((Decimal(100), Decimal(102))).request
    client = LibraryYahooClient(timeout=7)
    assert client.fetch(request).quotes[0].close == Decimal(100)
    assert client.fetch(replace(request, basis=CloseBasis.ADJUSTED)).quotes[
        0
    ].close == Decimal(50)
    assert symbols == ["TEST", "TEST"]
    assert requests[0] == {
        "start": "2026-11-23",
        "end": "2026-11-25",
        "interval": "1d",
        "auto_adjust": False,
        "back_adjust": False,
        "repair": False,
        "keepna": True,
        "rounding": False,
        "actions": True,
        "prepost": False,
        "timeout": 7,
    }


@pytest.mark.parametrize(
    "price", [True, None, "100", float("nan"), float("inf"), 0, -1]
)
def test_invalid_foreign_cells_are_rejected(price: object) -> None:
    table = {
        "index": [datetime(2026, 11, 23, tzinfo=ZoneInfo("America/New_York"))],
        "columns": ["Close"],
        "data": [[price]],
    }
    metadata = {
        "symbol": "TEST",
        "exchangeName": "NYQ",
        "currency": "USD",
        "exchangeTimezoneName": "America/New_York",
    }
    with pytest.raises(ValueError):
        decode_response(table, metadata, "Close")


def test_empty_missing_columns_metadata_and_bad_labels_are_rejected() -> None:
    good = {
        "index": [datetime(2026, 11, 23, tzinfo=ZoneInfo("America/New_York"))],
        "columns": ["Close"],
        "data": [[100]],
    }
    metadata = {
        "symbol": "TEST",
        "exchangeName": "NYQ",
        "currency": "USD",
        "exchangeTimezoneName": "America/New_York",
    }
    for table in (
        {},
        {**good, "index": []},
        {**good, "columns": ["other"]},
        {**good, "columns": ["Close", "Close"]},
        {**good, "data": [[]]},
        {**good, "index": [datetime(2026, 11, 23)]},
        {
            **good,
            "index": [datetime(2026, 11, 23, 12, tzinfo=ZoneInfo("America/New_York"))],
        },
    ):
        with pytest.raises(YahooSourceError):
            decode_response(table, metadata, "Close")
    with pytest.raises(YahooSourceError):
        decode_response(good, {}, "Close")


def test_network_errors_are_named_and_preserve_cause(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def unavailable(symbol: str) -> object:
        raise TimeoutError("fixture timeout")

    monkeypatch.setattr("yahoo_finance_prices.client.yfinance.Ticker", unavailable)
    request: PriceRequest = fixture_prices((Decimal(100), Decimal(101))).request
    with pytest.raises(YahooSourceError) as caught:
        LibraryYahooClient().fetch(request)
    assert isinstance(caught.value.__cause__, TimeoutError)
