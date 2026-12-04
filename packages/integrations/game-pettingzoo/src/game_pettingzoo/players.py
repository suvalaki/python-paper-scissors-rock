"""Stable closed player names and precisely typed pair conversion."""

from collections.abc import Mapping
from typing import Literal

from game_engine.domain.players import PlayerPair

type AgentId = Literal["first", "second"]
AGENTS: tuple[AgentId, AgentId] = ("first", "second")


def agent_dict[T](pair: PlayerPair[T]) -> dict[AgentId, T]:
    return {"first": pair.first, "second": pair.second}


def player_pair[T](values: Mapping[AgentId, T]) -> PlayerPair[T]:
    if set(values) != set(AGENTS):
        raise ValueError("exactly both player names are required")
    return PlayerPair(values["first"], values["second"])
