"""Slider scales own value/position conversion and keyboard increments."""

from abc import ABC, abstractmethod


class SliderScale(ABC):
    @property
    @abstractmethod
    def minimum(self) -> float: ...

    @property
    @abstractmethod
    def maximum(self) -> float: ...

    @abstractmethod
    def clamp(self, value: float) -> float: ...

    @abstractmethod
    def quantize(self, value: float) -> float: ...

    @abstractmethod
    def at_fraction(self, fraction: float) -> float: ...

    @abstractmethod
    def fraction(self, value: float) -> float: ...

    @abstractmethod
    def nudge(self, value: float, steps: int) -> float: ...
