"""Declared numeric payload widths; no numeric framework is imported."""

from enum import Enum


class ValuePrecision(Enum):
    FLOAT32 = 4
    FLOAT64 = 8

    @property
    def bytes_per_value(self) -> int:
        return self.value
