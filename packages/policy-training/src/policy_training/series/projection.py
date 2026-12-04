"""Explicitly project one recorded player; old rewards never become learner updates."""

from collections.abc import Hashable

from dataset_support.frozen_history import FrozenHistory
from dataset_support.materialized import MaterializedRound
from dataset_support.models import ActionPoint
from game_engine.contracts.history.base import HistoryReader
from game_engine.domain.boundaries import classify_round_boundary
from game_engine.domain.identities import PlayerId
from game_engine.domain.transitions import Continuing


def project_player_actions[ObservationT, ActionT: Hashable](
    history: HistoryReader[MaterializedRound[ObservationT, ActionT]], player: PlayerId
) -> FrozenHistory[ActionPoint[ActionT]]:
    records = history.snapshot()
    if not records:
        raise ValueError("projection requires one complete nonempty trajectory segment")
    session = records[0].transition.decision.session
    for index, record in enumerate(records, start=1):
        decision = record.transition.decision
        if decision.session != session or decision.round_number != index:
            raise ValueError("project one contiguous trajectory segment at a time")
        if isinstance(record.boundary, Continuing) != (index < len(records)):
            raise ValueError(
                "trajectory projection requires a complete segment boundary"
            )
        expected = classify_round_boundary(
            record.transition.ending, round_number=index, round_limit=len(records)
        )
        if record.boundary != expected:
            raise ValueError(
                "trajectory projection boundary differs from its transition ending"
            )
    return FrozenHistory(
        tuple(
            ActionPoint(index, record.transition.players.for_player(player).action)
            for index, record in enumerate(records)
        )
    )
