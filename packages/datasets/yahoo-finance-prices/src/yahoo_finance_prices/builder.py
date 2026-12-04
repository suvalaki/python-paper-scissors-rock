"""Compose the selected client/calendar without changing global library settings."""

from dataclasses import dataclass
from datetime import timedelta

from yahoo_finance_prices.base import Clock, SessionCalendar, YahooClient
from yahoo_finance_prices.source import YahooFinancePriceSource


@dataclass(frozen=True, slots=True)
class YahooFinancePricesBuilder:
    client: YahooClient
    calendar: SessionCalendar
    clock: Clock
    availability_delay: timedelta

    def build(self) -> YahooFinancePriceSource:
        return YahooFinancePriceSource(
            self.client, self.calendar, self.clock, self.availability_delay
        )
