"""Compatibility adapter for the original opponent subcommands."""

from typing import override

from pydantic_settings import CliSubCommand

from rock_paper_scissors.experience.command_base import ExperienceCommand
from rock_paper_scissors.experience.duration import DurationArguments
from rock_paper_scissors.experience.named_policy import NamedPolicy
from rock_paper_scissors.experience.random_policy_pool import RandomPolicyPool
from rock_paper_scissors.experience.results import MatchResult
from rock_paper_scissors.experience.service import RpsExperience
from rock_paper_scissors.settings import PlayArguments


class LegacyPlayRequest(PlayArguments, DurationArguments, ExperienceCommand):
    """Compatibility syntax; prefer play NAME or play --policy KIND -- OPTIONS."""

    from_library: CliSubCommand[NamedPolicy]
    random_from_library: CliSubCommand[RandomPolicyPool]

    @override
    def resolve(self, service: RpsExperience) -> MatchResult:
        if self.from_library is not None:
            return MatchResult(
                service.named_match(
                    self.from_library.policy, self.duration(), self.seed
                )
            )
        if self.random_from_library is not None:
            return MatchResult(
                service.random_match(
                    self.random_from_library.pool, self.duration(), self.seed
                )
            )
        arguments = PlayArguments.model_validate(
            self.model_dump(exclude={"forever", "from_library", "random_from_library"})
        )
        return MatchResult(service.legacy_match(arguments, self.duration()))
