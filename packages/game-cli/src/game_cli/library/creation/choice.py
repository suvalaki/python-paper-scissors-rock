"""A construction parameter with a declared finite choice set."""

from dataclasses import dataclass

from game_cli.library.creation.parameter import Parameter


@dataclass(frozen=True, slots=True)
class ChoiceParameter(Parameter):
    choices: tuple[str, ...]
