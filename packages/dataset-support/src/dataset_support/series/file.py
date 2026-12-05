"""Read a verified JSON action snapshot or the dataset portion of an experiment."""

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from dataset_support.series.partition_settings import PartitionSettings
from dataset_support.series.partitions import Partition, SeriesSlice
from dataset_support.series.settings import ActionSeriesSettings
from policy_support.artifacts.files import read_json


class _ExperimentEnvelope(BaseModel):
    """Only the data fields belong to the reader; other settings belong to the trainer."""

    model_config = ConfigDict(frozen=True, extra="ignore")
    kind: Literal["dataset"]
    source: ActionSeriesSettings
    partitions: PartitionSettings
    actions: tuple[str, ...] | None = None


@dataclass(frozen=True, slots=True)
class ActionSeriesFile:
    source: ActionSeriesSettings
    partitions: PartitionSettings | None = None

    def __post_init__(self) -> None:
        if self.partitions is not None:
            self.partitions.plan().require_extent(len(self.source.actions))

    def interval(self, partition: Partition | None = None) -> SeriesSlice:
        """Return absolute half-open bounds in the original snapshot."""
        if partition is None:
            return SeriesSlice(0, len(self.source.actions))
        if self.partitions is None:
            raise ValueError("this action series declares no named partitions")
        return self.partitions.plan().select(partition)


def load_action_series(path: Path) -> ActionSeriesFile:
    value = read_json(path)
    if isinstance(value, dict) and "kind" in value:
        envelope = _ExperimentEnvelope.model_validate(value)
        if envelope.actions is not None:
            envelope.source.require_catalogue(envelope.actions)
        return ActionSeriesFile(envelope.source, envelope.partitions)
    return ActionSeriesFile(ActionSeriesSettings.model_validate(value))
