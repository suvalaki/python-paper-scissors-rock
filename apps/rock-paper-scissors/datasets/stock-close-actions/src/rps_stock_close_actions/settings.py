"""Thresholds, basis and all three action assignments are required choices."""

from decimal import Decimal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from rps_game_definition.game import Gesture
from rps_stock_close_actions.builder import RpsStockCloseActionsBuilder
from stock_close_actions.base import PriceSource
from stock_close_actions.settings import StockCloseActionsSettings


class RpsStockCloseActionsSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RPS_STOCK_",
        env_nested_delimiter="__",
        frozen=True,
        extra="forbid",
        allow_inf_nan=False,
    )
    plan: StockCloseActionsSettings
    deadband: Decimal = Field(ge=0)
    down: Gesture
    same: Gesture
    up: Gesture

    def builder(self, source: PriceSource) -> RpsStockCloseActionsBuilder:
        return RpsStockCloseActionsBuilder(
            self.plan, source, self.deadband, self.down, self.same, self.up
        )
