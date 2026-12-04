"""Dataset experiments explicitly bind immutable snapshots and chronological ranges."""

from typing import Literal, Self

from pydantic import model_validator

from policy_training.settings.base import ExperimentBase
from policy_training.settings.partitions import PartitionSettings
from policy_training.settings.series import ActionSeriesSettings


class DatasetExperiment(ExperimentBase):
    kind: Literal["dataset"] = "dataset"
    source: ActionSeriesSettings
    partitions: PartitionSettings

    @model_validator(mode="after")
    def validate_source(self) -> Self:
        if self.source.catalogue != self.actions:
            raise ValueError("dataset catalogue identity/order differs from the game")
        self.partitions.plan().require_extent(len(self.source.actions), self.rounds)
        return self
