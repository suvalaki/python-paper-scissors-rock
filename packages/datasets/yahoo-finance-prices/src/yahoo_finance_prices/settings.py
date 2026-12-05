"""Market dependencies belong to this independently installed source project."""

from datetime import timedelta
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, CliSuppress, SettingsConfigDict

from dataset_support.settings import Count
from yahoo_finance_prices.builder import YahooFinancePricesBuilder


class YahooFinanceSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="YAHOO_FINANCE_",
        env_nested_delimiter="__",
        frozen=True,
        extra="forbid",
        allow_inf_nan=False,
    )
    kind: CliSuppress[Literal["yahoo-finance"]] = "yahoo-finance"
    calendar_name: str = Field(min_length=1)
    availability_delay_seconds: Count = Field(
        ge=0, le=timedelta.max.days * 86400 + 86399
    )
    timeout: float = Field(default=10, gt=0)

    @field_validator("timeout", mode="before")
    @classmethod
    def require_real_timeout(cls, value: object) -> object:
        if isinstance(value, bool):
            raise ValueError("timeout must be a real duration, not a boolean")
        return value

    def builder(self) -> YahooFinancePricesBuilder:
        from yahoo_finance_prices.calendar import ExchangeSessionCalendar
        from yahoo_finance_prices.client import LibraryYahooClient
        from yahoo_finance_prices.clock import SystemClock

        return YahooFinancePricesBuilder(
            LibraryYahooClient(self.timeout),
            ExchangeSessionCalendar(self.calendar_name),
            SystemClock(),
            timedelta(seconds=self.availability_delay_seconds),
        )
