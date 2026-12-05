"""Dataset experiments explicitly bind immutable snapshots and chronological ranges."""

from typing import Literal, Self

from pydantic import model_validator

from dataset_support.series.partition_settings import PartitionSettings
from dataset_support.series.partitions import ChronologicalPartitions
from dataset_support.series.settings import ActionSeriesSettings
from game_engine.domain.validation import require_count
from policy_training.settings.base import ExperimentBase


class DatasetExperiment(ExperimentBase):
    kind: Literal["dataset"] = "dataset"
    source: ActionSeriesSettings
    partitions: PartitionSettings

    @model_validator(mode="after")
    def validate_source(self) -> Self:
        self.source.require_catalogue(self.actions)
        plan = self.partitions.plan()
        plan.require_extent(len(self.source.actions))
        require_complete_segments(plan, self.rounds)
        return self


def require_complete_segments(plan: ChronologicalPartitions, rounds: int) -> None:
    require_count(rounds, minimum=1, name="segment rounds")
    if any(part.length % rounds for part in (plan.train, plan.validation, plan.test)):
        raise ValueError(
            "initial dataset collection requires complete equal-sized segments"
        )
