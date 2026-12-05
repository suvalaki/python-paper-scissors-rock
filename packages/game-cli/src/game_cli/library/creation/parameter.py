"""Common declared data for a construction parameter."""

from abc import ABC
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Parameter(ABC):
    name: str
    label: str
    description: str
    initial: str
