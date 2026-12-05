"""Optional Yahoo composition; importing base settings never requires the loader."""

from pydantic_settings import BaseSettings, SettingsConfigDict

from rps_stock_close_actions.builder import RpsStockCloseActionsBuilder
from rps_stock_close_actions.settings import RpsStockCloseActionsSettings
from yahoo_finance_prices.settings import YahooFinanceSettings


class RpsYahooStockSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RPS_YAHOO_STOCK_",
        env_nested_delimiter="__",
        frozen=True,
        extra="forbid",
    )
    dataset: RpsStockCloseActionsSettings
    source: YahooFinanceSettings

    def builder(self) -> RpsStockCloseActionsBuilder:
        return self.dataset.builder(self.source.builder().build())
