"""Named, framework-free numeric and text observations shared by dataset consumers."""

import json
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256

from dataset_support.feature_validation import (
    require_column_lengths,
    require_field_names,
    require_numeric_values,
    require_times,
)


@dataclass(frozen=True, slots=True)
class NumericField:
    name: str
    unit: str = ""


@dataclass(frozen=True, slots=True)
class TextField:
    name: str


@dataclass(frozen=True, slots=True)
class FeatureSchema:
    numeric: tuple[NumericField, ...]
    text: tuple[TextField, ...] = ()
    version: int = 1

    def __post_init__(self) -> None:
        require_field_names(tuple(field.name for field in (*self.numeric, *self.text)))
        if self.version < 1:
            raise ValueError("feature schema version must be positive")

    @property
    def identity(self) -> str:
        payload = [
            self.version,
            [(f.name, f.unit) for f in self.numeric],
            [f.name for f in self.text],
        ]
        return sha256(json.dumps(payload, separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True, slots=True)
class NumericColumn:
    name: str
    values: tuple[float, ...]
    present: tuple[bool, ...]

    def __post_init__(self) -> None:
        require_numeric_values(self.values)
        if len(self.values) != len(self.present):
            raise ValueError("numeric values and presence masks must align")


@dataclass(frozen=True, slots=True)
class TextColumn:
    name: str
    values: tuple[tuple[str, ...], ...]


@dataclass(frozen=True, slots=True)
class ContextObservation:
    schema: FeatureSchema
    numeric: tuple[NumericColumn, ...]
    text: tuple[TextColumn, ...]
    times: tuple[datetime, ...]
    decision_at: datetime

    def __post_init__(self) -> None:
        require_times(self.times, self.decision_at)
        if tuple(c.name for c in self.numeric) != tuple(
            f.name for f in self.schema.numeric
        ):
            raise ValueError("numeric columns must match the declared schema order")
        if tuple(c.name for c in self.text) != tuple(f.name for f in self.schema.text):
            raise ValueError("text columns must match the declared schema order")
        require_column_lengths(
            tuple(len(c.values) for c in (*self.numeric, *self.text)), len(self.times)
        )

    def numeric_column(self, name: str) -> NumericColumn:
        for column in self.numeric:
            if column.name == name:
                return column
        raise ValueError(f"dataset does not provide numeric field {name!r}")

    def text_column(self, name: str) -> TextColumn:
        for column in self.text:
            if column.name == name:
                return column
        raise ValueError(f"dataset does not provide text field {name!r}")
