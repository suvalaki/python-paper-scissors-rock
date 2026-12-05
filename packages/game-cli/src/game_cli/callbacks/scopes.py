"""Derive console metadata from the public pre-decision observation."""

from collections.abc import Hashable

from game_engine.contracts.middleware.models import PlayerScope
from game_engine.domain.identities import DecisionId
from game_engine.domain.state import MatrixObservation


def player_scope[ActionT: Hashable](
    observation: MatrixObservation[ActionT],
) -> PlayerScope:
    state = observation.state
    return PlayerScope(
        DecisionId(state.context.session, state.completed_rounds + 1),
        observation.player,
    )
