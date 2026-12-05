"""Select a library recipe or construct a typed opponent for this match."""

from pathlib import Path
from typing import Self, override

from pydantic import ConfigDict, Field, model_validator
from pydantic_settings import (
    CliPositionalArg,
    CliSuppress,
    CliUnknownArgs,
    SettingsError,
)

from rock_paper_scissors.commands import OpponentSettings, PlayCommand
from rock_paper_scissors.experience.command_base import ExperienceCommand
from rock_paper_scissors.experience.dataset_playback import DatasetArguments
from rock_paper_scissors.experience.play_compatibility_base import CompatibilityPlay
from rock_paper_scissors.experience.results import MatchResult
from rock_paper_scissors.experience.service import RpsExperience
from rock_paper_scissors.library.creation.identity import PolicyKind


class PlayRequest(DatasetArguments, ExperienceCommand):
    """Play as a human against a named library opponent or an inline configuration.

    Examples: play fixed-rock --rounds 5; play "Always rock" --forever;
    play --policy fixed -- --choice paper;
    play --policy sarsa -- --history 2 --epsilon 0.1.
    Recorded opponent: play --dataset docs/examples/fixed-rock.json --partition test.
    Use policies list to find opponents. Quote display names containing spaces.
    Put match options before -- and policy options after it.
    Policy help: play --policy sarsa -- --help.
    Enter rock/paper/scissors (or 1/2/3); q or Ctrl+C ends play with statistics.
    """

    model_config = ConfigDict(extra="forbid", frozen=True, arbitrary_types_allowed=True)

    opponent: CliPositionalArg[str | None] = Field(
        default=None,
        description="Library policy ID or unique exact display name. Omit when using --policy. See policies list.",
    )
    policy: PolicyKind | None = Field(
        default=None,
        description="Construct this registered policy type for this match. Overrides OPPONENT; never edits the library. Pass its options after --.",
    )
    policy_manifest: Path | None = Field(
        default=None,
        description="Additional policy-library TOML, layered last for this invocation. Relative artifact paths are relative to this file.",
    )
    remaining: CliUnknownArgs
    configured_policy: CliSuppress[OpponentSettings | None] = None
    legacy: CliSuppress[CompatibilityPlay | None] = None

    @model_validator(mode="after")
    def exclusive_opponent(self) -> Self:
        if self.dataset is not None and (
            self.opponent is not None or self.policy is not None
        ):
            raise ValueError(
                "choose one opponent: a named policy, --policy, or --dataset"
            )
        return self

    @override
    def resolve(self, service: RpsExperience) -> MatchResult:
        if self.dataset is not None:
            return MatchResult(
                service.recorded_match(self, None, self.playback_rounds, self.seed)
            )
        if self.legacy is not None:
            return self.legacy.resolve(service)
        if self.remaining:
            raise SettingsError(
                "unexpected play arguments; put policy options after --"
            )
        if self.configured_policy is not None:
            command = service.application.configure_request(
                PlayCommand(
                    rounds=self.rounds, seed=self.seed, opponent=self.configured_policy
                )
            )
            return MatchResult(service.direct_match(command, self.duration()))
        if self.policy is not None:
            raise SettingsError(
                "policy configuration was not parsed; use play --policy KIND -- OPTIONS"
            )
        if self.opponent is None:
            raise SettingsError(
                "choose an opponent: play NAME (see policies list), or play --policy KIND -- OPTIONS"
            )
        return MatchResult(
            service.named_match(self.opponent, self.duration(), self.seed)
        )
