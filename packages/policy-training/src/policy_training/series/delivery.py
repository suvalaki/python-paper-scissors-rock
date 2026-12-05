"""A matching post-commit token and player view are required to consume one action."""

from collections.abc import Hashable

from dataset_support.series.partitions import SeriesSlice
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import Continuing, PlayerTransition
from policy_support.tabular.identities import StateId
from policy_support.tabular.models import LearningSample
from policy_training.series.state import PendingCursor


def require_delivery[ActionT: Hashable](
    pending: PendingCursor[ActionT],
    sample: LearningSample[StateId, ActionT],
    transition: PlayerTransition[MatrixObservation[ActionT], ActionT],
    interval: SeriesSlice,
) -> None:
    if (
        sample.decision != pending.decision
        or sample.state != pending.encoded_state
        or sample.action != pending.action
    ):
        raise ValueError(
            "source delivery differs from its prepared decision/state/action"
        )
    if (
        transition.before != pending.observation
        or transition.action != pending.action
        or transition.reward != sample.reward
    ):
        raise ValueError("source delivery differs from its permitted player transition")
    if isinstance(sample.boundary, Continuing) != (pending.index + 1 < interval.stop):
        raise ValueError(
            "source delivery boundary differs from its declared segment extent"
        )
    require_successor(pending, transition)


def require_successor[ActionT: Hashable](
    pending: PendingCursor[ActionT],
    transition: PlayerTransition[MatrixObservation[ActionT], ActionT],
) -> None:
    after = transition.after
    if (
        after.player is not pending.observation.player
        or after.specification != pending.observation.specification
        or after.state.context != pending.observation.state.context
        or after.state.completed_rounds != pending.decision.round_number
    ):
        raise ValueError("source delivery has an inconsistent successor observation")
