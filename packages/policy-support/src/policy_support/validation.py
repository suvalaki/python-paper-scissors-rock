"""Validate lifecycle continuity before changing private policy state."""

from collections.abc import Hashable

from game_engine.domain.feedback import RoundCompleted, SessionStarted
from game_engine.domain.identities import PlayerId
from game_engine.domain.state import MatrixObservation, RoundResult
from policy_support.sample import RoundSample


def validate_start[ActionT: Hashable](
    event: SessionStarted[MatrixObservation[ActionT]], actions: tuple[ActionT, ...]
) -> None:
    observation = event.observation
    if (
        event.session != observation.state.context.session
        or event.player != observation.player
        or observation.actions != actions
        or observation.state.completed_rounds != 0
    ):
        raise ValueError("session start must identify a fresh compatible observation")


def completed_sample[ActionT: Hashable](
    current: MatrixObservation[ActionT],
    event: RoundCompleted[MatrixObservation[ActionT], ActionT],
) -> RoundSample[ActionT]:
    _validate_continuity(current, event)
    latest = _revealed_round(current, event)
    opponent = PlayerId.SECOND if current.player is PlayerId.FIRST else PlayerId.FIRST
    own = latest.actions.choices.for_player(current.player)
    other = latest.actions.choices.for_player(opponent)
    if own not in current.actions or other not in current.actions:
        raise ValueError("completed actions must belong to the declared catalogue")
    return RoundSample(
        own,
        other,
        event.transition.reward.value,
        latest.rewards.for_player(opponent).value,
    )


def _validate_continuity[ActionT: Hashable](
    current: MatrixObservation[ActionT],
    event: RoundCompleted[MatrixObservation[ActionT], ActionT],
) -> None:
    transition = event.transition
    after = transition.after
    if (
        event.player != current.player
        or transition.before != current
        or after.player != current.player
        or after.specification != current.specification
        or after.state.context != current.state.context
        or event.decision.session != current.state.context.session
        or event.decision.round_number != current.state.completed_rounds + 1
    ):
        raise ValueError(
            "completed feedback must extend the current player observation"
        )


def _revealed_round[ActionT: Hashable](
    current: MatrixObservation[ActionT],
    event: RoundCompleted[MatrixObservation[ActionT], ActionT],
) -> RoundResult[ActionT]:
    transition = event.transition
    latest = transition.after.state.latest
    if latest is None:
        raise ValueError("completed feedback requires a revealed round")
    if (
        latest.actions.decision != event.decision
        or transition.action != latest.actions.choices.for_player(current.player)
        or transition.reward != latest.rewards.for_player(current.player)
    ):
        raise ValueError("completed feedback must match the revealed round")
    return latest
