"""Adaptive availability inspects module specifications without importing Torch."""

from dataclasses import dataclass
from importlib.util import find_spec
from typing import override

from game_cli.library.models import Availability, Ready, Unavailable
from rock_paper_scissors.library.dependency_base import DependencyCheck


@dataclass(frozen=True, slots=True)
class LearningDependencies(DependencyCheck):
    extra: str

    @override
    def availability(self) -> Availability:
        modules = ("skrl_policy_support", "skrl", "torch", "gymnasium", "numpy")
        if all(find_spec(name) is not None for name in modules):
            return Ready()
        return Unavailable(
            f"Install {self.extra}[learning] to use this adaptive policy."
        )
