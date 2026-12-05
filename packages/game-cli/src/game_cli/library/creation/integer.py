"""An integer construction parameter."""

from dataclasses import dataclass

from game_cli.library.creation.parameter import Parameter


@dataclass(frozen=True, slots=True)
class IntegerParameter(Parameter):
    pass
