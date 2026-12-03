"""Derive console metadata from the public pre-decision observation."""

from game_cli.game import Observation
from game_engine.contracts.middleware.models import PlayerScope
from game_engine.domain.identities import DecisionId


def player_scope(observation: Observation) -> PlayerScope:
    state = observation.state
    return PlayerScope(
        DecisionId(state.context.session, state.completed_rounds + 1),
        observation.player,
    )
