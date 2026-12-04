"""Chronological ranges and the supported cold-start context are explicit schemas."""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from dataset_support.settings import Count
from policy_training.series.partitions import ChronologicalPartitions, SeriesSlice


class SliceSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    start: Count = Field(ge=0)
    stop: Count = Field(ge=1)

    def slice(self) -> SeriesSlice:
        return SeriesSlice(self.start, self.stop)


class ColdStartContext(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    kind: Literal["cold-start"] = "cold-start"


class PartitionSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    train: SliceSettings
    validation: SliceSettings
    test: SliceSettings
    context: ColdStartContext = Field(default_factory=ColdStartContext)

    def plan(self) -> ChronologicalPartitions:
        return ChronologicalPartitions(
            self.train.slice(), self.validation.slice(), self.test.slice()
        )

    @model_validator(mode="after")
    def require_chronology(self) -> Self:
        self.plan()
        return self
