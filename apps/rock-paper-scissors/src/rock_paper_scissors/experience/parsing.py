"""Pydantic Settings owns parsing and every command resolves through one service."""

import sys

from pydantic import ValidationError
from pydantic_settings import CliApp, SettingsError, get_subcommand

from rock_paper_scissors.application import GameApplication
from rock_paper_scissors.experience.command_base import ExperienceCommand
from rock_paper_scissors.experience.legacy_named_play import NamedOrLegacyPlay
from rock_paper_scissors.experience.parsed_legacy_play import ParsedLegacyPlay
from rock_paper_scissors.experience.play_request import PlayRequest
from rock_paper_scissors.experience.policy_options import parse_policy_options
from rock_paper_scissors.experience.results import ExperienceResult, TextResult
from rock_paper_scissors.experience.service import RpsExperience
from rock_paper_scissors.experience.settings import LegacyShellSettings, ShellSettings
from rock_paper_scissors.library.creation.identity import PolicyKind

_LEGACY_COMMANDS = {kind.value for kind in PolicyKind} | {
    "from-library",
    "random-from-library",
}


def _parse_outer(arguments: list[str]) -> ShellSettings:
    try:
        return CliApp.run(ShellSettings, cli_args=arguments, cli_exit_on_error=False)
    except ValidationError as original:
        # The original from-library --policy ID uses the same option spelling.
        # Let its declared schema recognize it, without manually parsing options.
        try:
            legacy = CliApp.run(
                LegacyShellSettings, cli_args=arguments, cli_exit_on_error=False
            )
        except (SettingsError, ValidationError):
            raise original from None
        if legacy.play is None:
            raise original from None
        request = PlayRequest(
            rounds=legacy.play.rounds,
            seed=legacy.play.seed,
            legacy=ParsedLegacyPlay(legacy.play),
        )
        return ShellSettings.model_validate(
            {**legacy.model_dump(exclude={"play"}), "play": request}
        )


def _compatibility_request(
    settings: ShellSettings, arguments: list[str]
) -> ShellSettings:
    legacy = CliApp.run(
        LegacyShellSettings, cli_args=arguments, cli_exit_on_error=False
    )
    if settings.play is None or legacy.play is None:
        raise SettingsError("the compatibility play command is required")
    request = settings.play.model_copy(
        update={"legacy": ParsedLegacyPlay(legacy.play), "remaining": []}
    )
    return settings.model_copy(update={"play": request})


def _is_compatibility_request(play: PlayRequest) -> bool:
    return (play.opponent == "from-library" and play.policy is not None) or (
        play.policy is None
        and play.opponent in _LEGACY_COMMANDS
        and bool(play.remaining)
    )


def _inline_request(settings: ShellSettings, options: list[str]) -> ShellSettings:
    play = settings.play
    if play is None or play.policy is None:
        raise SettingsError("inline policy options require play --policy KIND")
    if play.remaining:
        raise SettingsError(
            "put policy arguments after --; example: play --policy fixed -- --choice rock"
        )
    configured = parse_policy_options(play.policy, options)
    return settings.model_copy(
        update={"play": play.model_copy(update={"configured_policy": configured})}
    )


def _named_request(settings: ShellSettings, arguments: list[str]) -> ShellSettings:
    play = settings.play
    if play is None:
        return settings
    if play.remaining:
        raise SettingsError(
            f"unexpected play arguments: {' '.join(play.remaining)}; use play --help"
        )
    if play.opponent in _LEGACY_COMMANDS:
        fallback = NamedOrLegacyPlay(
            play.opponent, tuple(arguments), play.duration(), play.seed
        )
        return settings.model_copy(
            update={"play": play.model_copy(update={"legacy": fallback})}
        )
    return settings


def parse(args: list[str] | None = None) -> ShellSettings:
    arguments = list(sys.argv[1:] if args is None else args)
    separator = arguments.index("--") if "--" in arguments else len(arguments)
    outer, options = arguments[:separator], arguments[separator + 1 :]
    settings = _parse_outer(outer)
    play = settings.play
    if play is None:
        if separator < len(arguments):
            raise SettingsError(
                "-- policy options are supported only by play --policy KIND"
            )
        return settings
    if separator < len(arguments):
        return _inline_request(settings, options)
    if play.legacy is not None or _is_compatibility_request(play):
        return (
            settings
            if play.legacy is not None
            else _compatibility_request(settings, outer)
        )
    if play.policy is not None:
        return _inline_request(settings, options)
    return _named_request(settings, outer)


def resolve_settings(
    settings: ShellSettings,
    application: GameApplication | None = None,
    *,
    service: RpsExperience | None = None,
) -> ExperienceResult:
    try:
        if service is None:
            service = RpsExperience(settings.library_configuration(), application)
        command: object = get_subcommand(settings, is_required=False)
        if command is None:
            return TextResult(service.welcome())
        if not isinstance(command, ExperienceCommand):
            raise SettingsError("the selected command has no application handler")
        return command.resolve(service)
    except (ValueError, OSError) as error:
        raise SettingsError(str(error)) from error


def resolve(
    args: list[str] | None = None, application: GameApplication | None = None
) -> ExperienceResult:
    return resolve_settings(parse(args), application)
