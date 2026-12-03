"""A fixed two-player shape that retains its value type."""

from dataclasses import dataclass
from typing import assert_never

from game_engine.domain.identities import PlayerId


@dataclass(frozen=True, slots=True)
class PlayerPair[ValueT]:
    """Exactly one value for each player, without string-keyed mappings."""

    first: ValueT
    second: ValueT

    def for_player(self, player: PlayerId, /) -> ValueT:
        match player:
            case PlayerId.FIRST:
                return self.first
            case PlayerId.SECOND:
                return self.second
            case _:
                assert_never(player)
