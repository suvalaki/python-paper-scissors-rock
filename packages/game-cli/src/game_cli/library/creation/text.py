"""A textual construction parameter, including artifact paths."""

from dataclasses import dataclass

from game_cli.library.creation.parameter import Parameter


@dataclass(frozen=True, slots=True)
class TextParameter(Parameter):
    pass
