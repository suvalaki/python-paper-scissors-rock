"""A typed play request declares how its opponent is assembled."""

from abc import ABC, abstractmethod
from collections.abc import Hashable

from game_cli.commands.base import MatchSettings
from game_cli.opponent import ConfiguredOpponent
from game_engine.domain.choices import ChoiceCatalogue


class PlayCommand[ActionT: Hashable](MatchSettings, ABC):
    @abstractmethod
    def build_opponent(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> ConfiguredOpponent[ActionT]: ...
