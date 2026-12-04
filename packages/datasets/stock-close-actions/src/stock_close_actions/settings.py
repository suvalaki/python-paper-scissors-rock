"""Explicit range, basis and extent; source and classification remain injected."""

from collections.abc import Hashable
from datetime import UTC, date
from typing import Literal

from pydantic import AwareDatetime, Field
from pydantic_settings import CliSuppress, SettingsConfigDict

from dataset_support.settings import Count, FiniteDatasetSettings
from stock_close_actions.base import ChoiceMapping, DeltaClassifier, PriceSource
from stock_close_actions.builder import StockCloseActionsBuilder
from stock_close_actions.prices import CloseBasis, Instrument, PriceRequest


class StockCloseActionsSettings(FiniteDatasetSettings):
    model_config = SettingsConfigDict(env_prefix="STOCK_CLOSE_ACTIONS_")
    kind: CliSuppress[Literal["stock-close-actions"]] = "stock-close-actions"
    record_count: Count = Field(ge=1)
    instrument: Instrument
    start_session: date
    end_session: date
    basis: CloseBasis
    as_of: AwareDatetime

    def builder[BandT: Hashable, ActionT: Hashable](
        self,
        source: PriceSource,
        classifier: DeltaClassifier[BandT],
        mapping: ChoiceMapping[BandT, ActionT],
    ) -> StockCloseActionsBuilder[BandT, ActionT]:
        request = PriceRequest(
            self.instrument,
            self.start_session,
            self.end_session,
            self.record_count + 1,
            self.basis,
            self.as_of.astimezone(UTC),
        )
        return StockCloseActionsBuilder(
            request, source, classifier, mapping, self.limits()
        )
