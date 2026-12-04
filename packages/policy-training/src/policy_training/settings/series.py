"""Bounded embedded source snapshots make checkpoint resume independent of downloads."""

from collections.abc import Hashable
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from game_engine.contracts.history.base import HistoryReader
from game_engine.domain.choices import ChoiceCatalogue
from policy_support.artifacts.base import ActionCodec
from policy_training.series.base import ActionRecord
from policy_training.series.encoded import EncodedActions
from policy_training.series.source import ActionSeries, SourceReference


class ActionSeriesSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    format: Literal["training-action-series-v1"] = "training-action-series-v1"
    source: SourceReference
    catalogue: tuple[str, ...] = Field(min_length=1)
    actions: tuple[str, ...] = Field(min_length=1, max_length=1_000_000)
    codec: str = Field(min_length=1)
    digest: str = Field(pattern="^[0-9a-f]{64}$")

    def series(self) -> ActionSeries[str]:
        series = ActionSeries(
            ChoiceCatalogue(self.catalogue),
            self.actions,
            self.source,
            EncodedActions(self.codec),
        )
        if series.digest != self.digest:
            raise ValueError("source digest does not match embedded action snapshot")
        return series

    @model_validator(mode="after")
    def require_digest(self) -> Self:
        self.series()
        return self

    @classmethod
    def from_history[ActionT: Hashable](
        cls,
        history: HistoryReader[ActionRecord[ActionT]],
        catalogue: ChoiceCatalogue[ActionT],
        source: SourceReference,
        codec: ActionCodec[ActionT],
    ) -> Self:
        series = ActionSeries.from_history(history, catalogue, source, codec)
        return cls(
            source=source,
            catalogue=tuple(codec.encode(action) for action in catalogue.actions),
            actions=tuple(codec.encode(action) for action in series.actions),
            codec=codec.identity,
            digest=series.digest,
        )
