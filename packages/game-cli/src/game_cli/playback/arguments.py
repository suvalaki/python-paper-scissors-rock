"""CLI controls for a finite interval of a verified action-series file."""

from collections.abc import Callable, Hashable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

from dataset_support.series.file import load_action_series
from dataset_support.series.partitions import Partition
from dataset_support.series.source import SourceReference
from game_cli.playback.opponent import PlaybackOpponent
from game_cli.playback.selection import PlaybackSelection
from game_engine.domain.choices import ChoiceCatalogue


@dataclass(frozen=True, slots=True)
class RecordedOpponent[ActionT: Hashable]:
    source: SourceReference
    opponent: PlaybackOpponent[ActionT]


class DatasetPlaybackArguments(BaseModel):
    dataset: Path | None = Field(
        default=None,
        description="Action series JSON for the opponent. Defaults to all remaining moves.",
    )
    partition: Literal["train", "validation", "test"] | None = Field(
        default=None, description="Use this partition from a dataset experiment."
    )
    start: int = Field(
        default=0,
        ge=0,
        description="Zero-based offset in the selected dataset partition or full series.",
    )

    @model_validator(mode="after")
    def require_dataset_path(self) -> Self:
        if self.dataset is None and (
            self.partition is not None or "start" in self.model_fields_set
        ):
            raise ValueError("--start and --partition require --dataset")
        return self

    def recorded_opponent[ActionT: Hashable](
        self,
        catalogue: ChoiceCatalogue[ActionT],
        encode: Callable[[ActionT], str],
        count: int | None = None,
    ) -> RecordedOpponent[ActionT]:
        if self.dataset is None:
            raise ValueError("playback requires --dataset FILE")
        recording = load_action_series(self.dataset)
        source = recording.source
        labels = tuple(encode(action) for action in catalogue.actions)
        source.require_catalogue(labels)
        actions = dict(zip(labels, catalogue.actions, strict=True))
        interval = recording.interval(
            Partition(self.partition) if self.partition else None
        )
        selected = PlaybackSelection(self.start, count).select(
            source.actions, first=interval.start, stop=interval.stop
        )
        playback = PlaybackOpponent(
            catalogue, tuple(actions[label] for label in selected)
        )
        return RecordedOpponent(source.source, playback)
