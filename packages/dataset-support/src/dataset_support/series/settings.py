"""Portable action snapshots declare their catalogue and verify their digest."""

from __future__ import annotations

from collections.abc import Hashable
from typing import TYPE_CHECKING, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from dataset_support.limits import DEFAULT_LIMITS
from dataset_support.series.encoded import EncodedActions
from dataset_support.series.source import ActionSeries, SourceReference
from game_engine.domain.choices import ChoiceCatalogue

if TYPE_CHECKING:
    from dataset_support.series.base import ActionRecord
    from game_engine.contracts.history.base import HistoryReader
    from policy_support.artifacts.base import ActionCodec


class ActionSeriesSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    format: Literal["training-action-series-v1"] = "training-action-series-v1"
    source: SourceReference
    catalogue: tuple[str, ...] = Field(min_length=1)
    actions: tuple[str, ...] = Field(
        min_length=1, max_length=DEFAULT_LIMITS.max_records
    )
    codec: str = Field(min_length=1)
    digest: str = Field(pattern="^[0-9a-f]{64}$")

    def require_catalogue(self, actions: tuple[str, ...]) -> None:
        if self.catalogue != actions:
            raise ValueError("dataset catalogue identity/order differs from the game")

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
