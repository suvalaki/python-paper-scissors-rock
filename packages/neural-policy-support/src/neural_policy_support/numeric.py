"""Explicit required or masked numeric selections preserve missing-value meaning."""

from dataclasses import dataclass
from math import isfinite
from typing import Literal, Protocol, override

from dataset_support.features import ContextObservation


class NumericInput(Protocol):
    @property
    def source_name(self) -> str: ...
    @property
    def names(self) -> tuple[str, ...]: ...
    @property
    def specification(self) -> tuple[Literal["required", "masked"], float | None]: ...
    def columns(
        self, observation: ContextObservation
    ) -> tuple[tuple[float, ...], ...]: ...


@dataclass(frozen=True, slots=True)
class RequiredNumeric(NumericInput):
    name: str

    @property
    @override
    def source_name(self) -> str:
        return self.name

    @property
    @override
    def names(self) -> tuple[str, ...]:
        return (self.name,)

    @property
    @override
    def specification(self) -> tuple[Literal["required", "masked"], float | None]:
        return ("required", None)

    @override
    def columns(self, observation: ContextObservation) -> tuple[tuple[float, ...], ...]:
        column = observation.numeric_column(self.name)
        if not all(column.present):
            raise ValueError(f"required numeric field {self.name!r} has missing values")
        return (column.values,)


@dataclass(frozen=True, slots=True)
class MaskedNumeric(NumericInput):
    name: str
    fill: float = 0.0

    @property
    @override
    def source_name(self) -> str:
        return self.name

    def __post_init__(self) -> None:
        if not isfinite(self.fill):
            raise ValueError("numeric missing-value fill must be finite")

    @property
    @override
    def names(self) -> tuple[str, ...]:
        return (self.name, self.name + ".present")

    @property
    @override
    def specification(self) -> tuple[Literal["required", "masked"], float | None]:
        return ("masked", self.fill)

    @override
    def columns(self, observation: ContextObservation) -> tuple[tuple[float, ...], ...]:
        column = observation.numeric_column(self.name)
        return (
            tuple(
                value if present else self.fill
                for value, present in zip(column.values, column.present, strict=True)
            ),
            tuple(float(present) for present in column.present),
        )
