"""A library identity takes priority over a bare compatibility command name."""

from typing import override

from pydantic_settings import CliApp, SettingsError

from game_engine.duration.base import SessionDuration
from rock_paper_scissors.experience.play_compatibility_base import CompatibilityPlay
from rock_paper_scissors.experience.results import MatchResult
from rock_paper_scissors.experience.service import RpsExperience
from rock_paper_scissors.experience.settings import LegacyShellSettings


class NamedOrLegacyPlay(CompatibilityPlay):
    def __init__(
        self,
        name: str,
        arguments: tuple[str, ...],
        duration: SessionDuration,
        seed: int | None,
    ) -> None:
        self.name, self.arguments, self.duration, self.seed = (
            name,
            arguments,
            duration,
            seed,
        )

    @override
    def resolve(self, service: RpsExperience) -> MatchResult:
        if any(
            self.name in (entry.id, entry.label) for entry in service.library.entries
        ):
            return MatchResult(service.named_match(self.name, self.duration, self.seed))
        settings = CliApp.run(
            LegacyShellSettings, cli_args=list(self.arguments), cli_exit_on_error=False
        )
        if settings.play is None:
            raise SettingsError("the compatibility play command is required")
        return settings.play.resolve(service)
