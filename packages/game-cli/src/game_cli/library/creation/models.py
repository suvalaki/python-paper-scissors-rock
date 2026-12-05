"""Forms retain a definition's declared structure through validation and saving."""

from collections.abc import Hashable
from dataclasses import dataclass

from game_cli.library.creation.choice import ChoiceParameter
from game_cli.library.creation.integer import IntegerParameter
from game_cli.library.creation.number import NumberParameter
from game_cli.library.creation.text import TextParameter
from game_cli.library.models import ImportPreview, PolicyDescription

type PolicyParameter = (
    TextParameter | IntegerParameter | NumberParameter | ChoiceParameter
)


@dataclass(frozen=True, slots=True)
class PolicyTemplate:
    id: str
    label: str
    description: str
    parameters: tuple[PolicyParameter, ...]


@dataclass(frozen=True, slots=True)
class ParameterValue:
    name: str
    value: str


@dataclass(frozen=True, slots=True)
class PolicyDraft:
    template: str
    id: str
    label: str
    description: str
    parameters: tuple[ParameterValue, ...]


@dataclass(frozen=True, slots=True)
class PolicyCreationPreview[ActionT: Hashable, DefinitionT]:
    policy: PolicyDescription[ActionT]
    persistence: ImportPreview[DefinitionT]
