"""A parsed compatibility command resolves through the shared match service."""

from abc import ABC, abstractmethod

from rock_paper_scissors.experience.results import MatchResult
from rock_paper_scissors.experience.service import RpsExperience


class CompatibilityPlay(ABC):
    @abstractmethod
    def resolve(self, service: RpsExperience) -> MatchResult: ...
