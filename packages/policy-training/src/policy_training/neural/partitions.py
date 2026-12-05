"""Experiment-owned chronological partitions work with any recorded target dataset."""

from dataclasses import asdict, dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, TypeAdapter

from dataset_support.features import ContextObservation
from dataset_support.prediction import PredictionExample


class ChronologicalSettings(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    train_percent: int = Field(default=70, ge=1, le=98)
    validation_percent: int = Field(default=15, ge=1, le=98)

    def ranges(
        self, count: int
    ) -> tuple[tuple[int, int], tuple[int, int], tuple[int, int]]:
        train = count * self.train_percent // 100
        validation = count * (self.train_percent + self.validation_percent) // 100
        intervals = ((0, train), (train, validation), (validation, count))
        if min(stop - start for start, stop in intervals) < 1:
            raise ValueError(
                "chronological configuration must provide nonempty ordered train/validation/test intervals"
            )
        return intervals


@dataclass(frozen=True, slots=True)
class Period:
    first: str
    last: str
    targets: int
    decisions_with_interval_news: int
    decisions_with_lookback_news: int


def period[TargetT](
    examples: tuple[PredictionExample[ContextObservation, TargetT], ...],
    start: int,
    stop: int,
) -> Period:
    views = tuple(example.observation for example in examples[start:stop])
    return Period(
        examples[start].identifier,
        examples[stop - 1].identifier,
        stop - start,
        sum(any(c.values[-1] for c in view.text) for view in views),
        sum(any(any(c.values) for c in view.text) for view in views),
    )


@dataclass(frozen=True, slots=True)
class DatasetSplits:
    train: Period
    validation: Period
    test: Period
    dataset: str
    source_sha256: str
    schema_sha256: str
    examples_sha256: str
    projection_sha256: str
    objective: Literal["prediction", "rps"] = "prediction"

    @property
    def fingerprint(self) -> str:
        # Existing packaged artifacts recorded the consumed raw records' digest.
        return self.source_sha256

    def report(self) -> dict[str, JsonValue]:
        return TypeAdapter(dict[str, JsonValue]).validate_python(asdict(self))
