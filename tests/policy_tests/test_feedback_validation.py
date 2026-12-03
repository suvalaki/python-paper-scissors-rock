"""Invalid feedback cannot contaminate a subsequent valid policy decision."""

from dataclasses import replace
from uuid import UUID

import pytest

from game_engine.domain.decisions import JointAction
from game_engine.domain.feedback import RoundCompleted
from game_engine.domain.identities import DecisionId, PlayerId, SessionId
from game_engine.domain.players import PlayerPair
from game_engine.domain.rewards import Reward
from mirror_last_policy.builder import MirrorLastPolicyBuilder

from .support import SPECIFICATION, harness


def test_invalid_completed_feedback_is_rejected_before_recording_evidence() -> None:
    game = harness(MirrorLastPolicyBuilder[int]())
    before = game.observation
    decision = DecisionId(game.session, 1)
    record = game.environment.step(JointAction(decision, PlayerPair(0, 1)))
    transition = record.players.first
    event = RoundCompleted(decision, game.player, transition)
    after = transition.after
    latest = after.state.latest
    assert latest is not None
    other_session = SessionId(UUID(int=99))
    other_decision = DecisionId(other_session, 1)
    bad_specification = replace(SPECIFICATION, tolerance=0.01)

    invalid = (
        replace(event, player=PlayerId.SECOND),
        replace(event, transition=replace(transition, before=after)),
        replace(
            event,
            transition=replace(
                transition, after=replace(after, player=PlayerId.SECOND)
            ),
        ),
        replace(
            event,
            transition=replace(
                transition, after=replace(after, specification=bad_specification)
            ),
        ),
        replace(
            event,
            transition=replace(
                transition,
                after=replace(
                    after,
                    state=replace(
                        after.state,
                        context=replace(after.state.context, session=other_session),
                    ),
                ),
            ),
        ),
        replace(event, decision=other_decision),
        replace(event, decision=DecisionId(game.session, 2)),
        replace(
            event,
            transition=replace(
                transition,
                after=replace(after, state=replace(after.state, latest=None)),
            ),
        ),
        replace(event, transition=replace(transition, action=2)),
        replace(event, transition=replace(transition, reward=Reward(99.0))),
        replace(
            event,
            transition=replace(
                transition,
                after=replace(
                    after,
                    state=replace(
                        after.state,
                        latest=replace(
                            latest,
                            actions=replace(latest.actions, decision=other_decision),
                        ),
                    ),
                ),
            ),
        ),
        replace(
            event,
            transition=replace(
                transition,
                after=replace(
                    after,
                    state=replace(
                        after.state,
                        latest=replace(
                            latest,
                            actions=replace(latest.actions, choices=PlayerPair(0, 99)),
                        ),
                    ),
                ),
            ),
        ),
        replace(
            event,
            transition=replace(
                transition,
                action=99,
                after=replace(
                    after,
                    state=replace(
                        after.state,
                        latest=replace(
                            latest,
                            actions=replace(latest.actions, choices=PlayerPair(99, 1)),
                        ),
                    ),
                ),
            ),
        ),
    )
    for malformed in invalid:
        with pytest.raises(ValueError):
            game.policy.receive(malformed)
        assert game.policy.choose(before) == 0
    game.policy.receive(event)
    assert game.choose() == 1
    with pytest.raises(ValueError, match="extend"):
        game.policy.receive(event)
    game.finish()
    with pytest.raises(ValueError, match="start"):
        game.policy.receive(event)
