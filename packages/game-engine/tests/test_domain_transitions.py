"""Completed records retain action/observation relationships and private views."""

from dataclasses import FrozenInstanceError, dataclass
from math import inf, nan
from typing import assert_type

import pytest

from game_engine.domain.choices import ChoiceId
from game_engine.domain.decisions import JointAction
from game_engine.domain.feedback import RoundCompleted
from game_engine.domain.identities import DecisionId, PlayerId
from game_engine.domain.players import PlayerPair
from game_engine.domain.rewards import Reward
from game_engine.domain.transitions import (
    Continuing,
    PlayerTransition,
    Terminated,
    Transition,
)


@dataclass(frozen=True)
class View:
    message: str


def test_player_lookup_preserves_exact_value_type() -> None:
    values = PlayerPair(View("first-only"), View("second-only"))
    assert_type(values.for_player(PlayerId.FIRST), View)
    assert values.for_player(PlayerId.FIRST).message == "first-only"
    assert values.for_player(PlayerId.SECOND).message == "second-only"


@pytest.mark.parametrize("value", [nan, inf, -inf, True])
def test_rewards_reject_non_finite_and_boolean_values(value: float) -> None:
    with pytest.raises(ValueError, match="finite"):
        Reward(value)


@pytest.mark.parametrize("value", [-2.0, 0.0, 3.5])
def test_rewards_do_not_impose_a_specific_rule_strategy(value: float) -> None:
    assert Reward(value).value == value


def test_joint_actions_require_both_choices_for_one_decision(
    decision_id: DecisionId,
) -> None:
    choices = PlayerPair(ChoiceId(0), ChoiceId(1))
    joint = JointAction(decision_id, choices)
    assert_type(joint, JointAction[ChoiceId])
    assert joint.choices.for_player(PlayerId.SECOND) == ChoiceId(1)
    assert joint.decision == decision_id


def test_policy_feedback_contains_only_its_player_transition(
    decision_id: DecisionId,
) -> None:
    first = PlayerTransition(
        View("first-before"), ChoiceId(0), Reward(1), View("first-after")
    )
    second = PlayerTransition(
        View("second-before"), ChoiceId(1), Reward(-1), View("second-after")
    )
    transition = Transition(decision_id, PlayerPair(first, second), Continuing())
    feedback = RoundCompleted(
        decision_id, PlayerId.FIRST, transition.players.for_player(PlayerId.FIRST)
    )
    assert_type(feedback, RoundCompleted[View, ChoiceId])
    assert feedback.transition is first
    assert feedback.transition.after.message == "first-after"
    assert not hasattr(feedback, "players")
    assert not hasattr(feedback.transition, "opponent_observation")
    with pytest.raises(FrozenInstanceError):
        first.reward = Reward(0)  # ty: ignore[invalid-assignment]


def test_environment_ending_is_explicit_and_independent_of_reward(
    decision_id: DecisionId,
) -> None:
    player = PlayerTransition(View("before"), ChoiceId(0), Reward(-1), View("after"))
    continuing = Transition(decision_id, PlayerPair(player, player), Continuing())
    terminal = Transition(decision_id, continuing.players, Terminated())
    assert isinstance(continuing.ending, Continuing)
    assert isinstance(terminal.ending, Terminated)
    assert continuing.players == terminal.players
