"""Ordinary inference recipes need only their installed policy package."""

from typing import override

from game_cli.library.models import Ready
from rock_paper_scissors.library.dependency_base import DependencyCheck


class ReadyDependencies(DependencyCheck):
    @override
    def availability(self) -> Ready:
        return Ready()
