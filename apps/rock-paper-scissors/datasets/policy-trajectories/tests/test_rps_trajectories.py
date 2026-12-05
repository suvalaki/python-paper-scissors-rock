"""Game binding delegates to the materializer and actually initializes memory."""

import pytest
from pydantic import ValidationError

from fixed_policy.settings import FixedPolicySettings
from mirror_last_policy.settings import MirrorLastPolicySettings
from policy_trajectories.settings import PolicyTrajectoriesSettings
from rock_paper_scissors.game import Gesture
from rps_policy_trajectories.settings import RpsPolicyTrajectoriesSettings


def test_history_policy_receives_feedback_and_resets() -> None:
    settings = RpsPolicyTrajectoriesSettings(
        plan=PolicyTrajectoriesSettings(segments=2, rounds_per_segment=3, seed=4),
        first=FixedPolicySettings[Gesture](choice=Gesture.PAPER),
        second=MirrorLastPolicySettings[Gesture](),
    )
    records = settings.builder().build().history.snapshot()
    assert records[1].transition.players.second.action is Gesture.PAPER
    assert records[2].transition.players.second.action is Gesture.PAPER
    assert records[3].transition.players.second.before.state.completed_rounds == 0
    assert records[4].transition.players.second.action is Gesture.PAPER


def test_adaptive_policies_are_rejected_by_initial_schema() -> None:
    with pytest.raises(ValidationError):
        RpsPolicyTrajectoriesSettings.model_validate(
            {
                "plan": {"segments": 1, "rounds_per_segment": 2, "seed": 1},
                "first": {"kind": "sarsa"},
                "second": {"kind": "random"},
            }
        )
