"""Only this selected package imports the maintained yfinance client."""

from dataclasses import dataclass
from datetime import timedelta
from typing import override

import yfinance

from stock_close_actions.prices import CloseBasis, PriceRequest
from yahoo_finance_prices.base import YahooClient
from yahoo_finance_prices.decoding import decode_response
from yahoo_finance_prices.errors import YahooSourceError
from yahoo_finance_prices.models import YahooResponse

_COLUMNS = {CloseBasis.RAW: "Close", CloseBasis.ADJUSTED: "Adj Close"}


@dataclass(frozen=True, slots=True)
class LibraryYahooClient(YahooClient):
    timeout: float = 10.0

    @override
    def fetch(self, request: PriceRequest) -> YahooResponse:
        try:
            ticker = yfinance.Ticker(request.instrument.symbol)
            frame = ticker.history(
                start=request.start_session.isoformat(),
                end=(request.end_session + timedelta(days=1)).isoformat(),
                interval="1d",
                auto_adjust=False,
                back_adjust=False,
                repair=False,
                keepna=True,
                rounding=False,
                actions=True,
                prepost=False,
                timeout=self.timeout,
            )
            table: object = frame.to_dict(orient="split")
            metadata: object = ticker.get_history_metadata()
            return decode_response(table, metadata, _COLUMNS[request.basis])
        except YahooSourceError:
            raise
        except Exception as error:
            raise YahooSourceError(
                "Yahoo price request failed or returned invalid data"
            ) from error
