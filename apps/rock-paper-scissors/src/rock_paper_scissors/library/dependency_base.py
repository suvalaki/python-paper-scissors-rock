"""Availability checks do not import or instantiate optional learners."""

from abc import abstractmethod
from typing import Protocol

from game_cli.library.models import Availability


class DependencyCheck(Protocol):
    @abstractmethod
    def availability(self) -> Availability: ...
