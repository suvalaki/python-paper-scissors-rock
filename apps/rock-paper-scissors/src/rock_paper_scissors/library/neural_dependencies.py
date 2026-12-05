"""Report the optional CPU inference dependencies without importing PyTorch."""

from dataclasses import dataclass
from importlib.util import find_spec
from typing import override

from game_cli.library.models import Availability, Ready, Unavailable
from rock_paper_scissors.library.dependency_base import DependencyCheck


@dataclass(frozen=True, slots=True)
class NeuralDependencies(DependencyCheck):
    module: str
    package: str

    @override
    def availability(self) -> Availability:
        if find_spec("torch") is None or find_spec(self.module) is None:
            return Unavailable(
                f"Install {self.package}[learning] to use this pretrained opponent."
            )
        return Ready()
