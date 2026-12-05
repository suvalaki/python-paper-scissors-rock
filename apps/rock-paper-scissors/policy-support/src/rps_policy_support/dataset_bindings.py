"""Named application configuration composes reusable source and example providers."""

import tomllib
from contextlib import ExitStack
from datetime import time
from decimal import Decimal
from functools import cache
from importlib.resources import as_file, files
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field

from daily_market_news.builder import DailyMarketNewsBuilder
from dataset_support.features import ContextObservation
from dataset_support.models import DatasetArtifact
from dataset_support.prediction import PredictionExample
from market_direction_examples.builder import MarketExamplesBuilder
from market_direction_examples.provenance import MarketExamplesProvenance
from stock_close_actions.bands import DirectionBand


class DatasetConfiguration(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    id: str = Field(min_length=1)
    ticker: str = Field(min_length=1)
    resource_package: str
    prices: str
    announcements: str
    publisher_zone: str
    exchange_zone: str
    news_cutoff: time
    flat_threshold: Decimal = Decimal("0.5")

    def build(
        self, window: int = 8
    ) -> DatasetArtifact[
        PredictionExample[ContextObservation, DirectionBand], MarketExamplesProvenance
    ]:
        with ExitStack() as stack:
            resources = files(self.resource_package)
            prices = stack.enter_context(as_file(resources.joinpath(self.prices)))
            news = stack.enter_context(as_file(resources.joinpath(self.announcements)))
            source = DailyMarketNewsBuilder(
                self.ticker,
                prices,
                news,
                ZoneInfo(self.publisher_zone),
                ZoneInfo(self.exchange_zone),
                self.news_cutoff,
            ).build()
        return MarketExamplesBuilder(
            source.history.snapshot(),
            self.ticker,
            window,
            self.flat_threshold,
            ZoneInfo(self.exchange_zone),
        ).build()


class DatasetCatalogue(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    schema_version: int
    datasets: tuple[DatasetConfiguration, ...]


@cache
def dataset_catalogue() -> DatasetCatalogue:
    with files("rps_policy_support").joinpath("datasets.toml").open("rb") as stream:
        return DatasetCatalogue.model_validate(tomllib.load(stream))


def dataset_configuration(identifier: str) -> DatasetConfiguration:
    matches = tuple(
        item for item in dataset_catalogue().datasets if item.id == identifier
    )
    if len(matches) != 1:
        raise ValueError(f"expected one application dataset {identifier!r}")
    return matches[0]
