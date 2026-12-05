"""Keep the compatibility schema behind an opaque typed CLI adapter."""

from typing import override

from rock_paper_scissors.experience.legacy_play import LegacyPlayRequest
from rock_paper_scissors.experience.play_compatibility_base import CompatibilityPlay
from rock_paper_scissors.experience.results import MatchResult
from rock_paper_scissors.experience.service import RpsExperience


class ParsedLegacyPlay(CompatibilityPlay):
    def __init__(self, request: LegacyPlayRequest) -> None:
        self.request = request

    @override
    def resolve(self, service: RpsExperience) -> MatchResult:
        return self.request.resolve(service)
