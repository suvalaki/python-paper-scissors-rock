"""Existing text-only compositions do not invent parser tokens or shortcut keys."""

from collections.abc import Hashable
from typing import override

from game_cli.interaction.base import HumanActions
from game_cli.interaction.models import HumanAction
from game_engine.domain.choices import ChoiceCatalogue


class TextOnlyHumanActions[ActionT: Hashable](HumanActions[ActionT]):
    @override
    def for_catalogue(
        self, catalogue: ChoiceCatalogue[ActionT]
    ) -> tuple[HumanAction[ActionT], ...]:
        return ()
