"""Input, output, and human presentation are independently injectable."""

from abc import abstractmethod
from collections.abc import Hashable
from typing import Protocol

from game_engine.contracts.observations.base import SupportsActions
from game_engine.contracts.policies.base import Policy
from game_engine.contracts.rendering.base import Renderer
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.runtime.results import RuntimeEvent


class TextInput(Protocol):
    @abstractmethod
    def readline(self) -> str: ...


class TextOutput(Protocol):
    @abstractmethod
    def write(self, text: str, /) -> int: ...

    @abstractmethod
    def flush(self) -> None: ...


class HumanPresentation[ObservationT](Protocol):
    @abstractmethod
    def prompt(self, observation: ObservationT, /) -> None: ...

    @abstractmethod
    def invalid(self, raw: str, /) -> None: ...


class ConsolePresentation[ObservationT, ActionT](
    HumanPresentation[ObservationT],
    Renderer[RuntimeEvent[ObservationT, ActionT]],
    Protocol,
):
    """The terminal view supplies both human prompts and runtime presentation."""


class OpponentConfiguration[ActionT: Hashable](Protocol):
    @abstractmethod
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None
    ) -> Policy[SupportsActions[ActionT], ActionT]: ...
