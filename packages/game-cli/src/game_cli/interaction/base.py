"""Applications declare controls compatible with their composed input parser."""

from collections.abc import Hashable
from typing import Protocol

from game_cli.interaction.models import HumanAction
from game_engine.domain.choices import ChoiceCatalogue


class HumanActions[ActionT: Hashable](Protocol):
    def for_catalogue(
        self, catalogue: ChoiceCatalogue[ActionT]
    ) -> tuple[HumanAction[ActionT], ...]: ...
