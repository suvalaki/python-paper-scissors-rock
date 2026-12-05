"""A privileged source is consumed only after matching committed delivery."""

from dataclasses import replace
from uuid import uuid4

import pytest

from game_engine.domain.boundaries import RoundLimitReached
from game_engine.domain.decisions import JointAction
from game_engine.domain.identities import (
    DecisionId,
    PlayerId,
    SessionContext,
    SessionId,
)
from game_engine.domain.players import PlayerPair
from game_engine.domain.rewards import Reward
from game_engine.domain.transitions import Continuing, Terminated
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from policy_support.artifacts.text import TextActions
from policy_support.tabular.identities import StateId
from policy_support.tabular.models import LearningSample
from policy_training.series.actor import SeriesActor
from policy_training.series.partitions import SeriesSlice
from policy_training.series.source import ActionSeries, SourceReference
from policy_training.settings.learners import QLearningLearner
from rps_policy_support.training.experiments import OpponentExperiment


def test_pending_action_is_stable_and_only_matching_delivery_advances() -> None:
    config = OpponentExperiment()
    spec = config.specification()
    series = ActionSeries(
        spec.catalogue,
        ("rock", "paper"),
        SourceReference("fixture", "v1"),
        TextActions[str](),
    )
    actor = SeriesActor(series, SeriesSlice(0, 1))
    environment = MatrixEnvironment(ZeroSumMatrixRules(spec))
    environment.reset(SessionContext(SessionId(uuid4())))
    before = environment.observe(PlayerId.SECOND)
    decision = DecisionId(before.state.context.session, 1)
    shape = QLearningLearner().options().space(spec.catalogue).shape
    with pytest.raises(RuntimeError, match="not ready"):
        actor.choose(decision, before, StateId(0))
    actor.start(before, shape)
    assert actor.choose(decision, before, StateId(0)) == "rock"
    assert actor.choose(decision, before, StateId(0)) == "rock"
    assert actor.cursor == 0
    with pytest.raises(ValueError, match="pending"):
        actor.choose(replace(decision, round_number=2), before, StateId(0))
    transition = environment.step(
        JointAction(decision, PlayerPair("paper", "rock"))
    ).players.second
    sample = LearningSample(
        decision, StateId(0), "rock", transition.reward, StateId(1), RoundLimitReached()
    )
    with pytest.raises(ValueError, match="boundary"):
        actor.deliver(replace(sample, boundary=Continuing()), transition)
    assert actor.cursor == 0
    for changed in (
        replace(sample, action="paper"),
        replace(sample, state=StateId(1)),
        replace(sample, decision=replace(decision, round_number=2)),
        replace(sample, reward=Reward(100)),
    ):
        with pytest.raises(ValueError):
            actor.deliver(changed, transition)
        assert actor.cursor == 0
    with pytest.raises(RuntimeError, match="missing delivery"):
        actor.finish(transition.after, RoundLimitReached())
    actor.deliver(sample, transition)
    assert actor.cursor == 1
    with pytest.raises(RuntimeError, match="prepared"):
        actor.deliver(sample, transition)
    with pytest.raises(ValueError, match="exhausted"):
        actor.choose(DecisionId(decision.session, 2), transition.after, StateId(1))
    actor.finish(transition.after, RoundLimitReached())
    with pytest.raises(RuntimeError):
        actor.start(before, shape)
    with pytest.raises(RuntimeError):
        actor.choose(decision, before, StateId(0))


def test_quarantine_preserves_cursor_and_blocks_reuse() -> None:
    config = OpponentExperiment()
    spec = config.specification()
    actor = SeriesActor(
        ActionSeries(
            spec.catalogue,
            ("rock",),
            SourceReference("fixture", "v1"),
            TextActions[str](),
        ),
        SeriesSlice(0, 1),
    )
    environment = MatrixEnvironment(ZeroSumMatrixRules(spec))
    environment.reset(SessionContext(SessionId(uuid4())))
    before = environment.observe(PlayerId.FIRST)
    actor.start(before, QLearningLearner().options().space(spec.catalogue).shape)
    decision = DecisionId(before.state.context.session, 1)
    actor.choose(decision, before, StateId(0))
    actor.quarantine()
    assert actor.cursor == 0
    with pytest.raises(RuntimeError):
        actor.choose(decision, before, StateId(0))


@pytest.mark.parametrize("boundary", [RoundLimitReached(), Terminated()])
def test_interior_ending_cannot_advance_or_skip_source(
    boundary: RoundLimitReached | Terminated,
) -> None:
    config = OpponentExperiment()
    spec = config.specification()
    actor = SeriesActor(
        ActionSeries(
            spec.catalogue,
            ("rock", "paper"),
            SourceReference("fixture", "v1"),
            TextActions[str](),
        ),
        SeriesSlice(0, 2),
    )
    environment = MatrixEnvironment(ZeroSumMatrixRules(spec))
    environment.reset(SessionContext(SessionId(uuid4())))
    before = environment.observe(PlayerId.FIRST)
    actor.start(before, QLearningLearner().options().space(spec.catalogue).shape)
    decision = DecisionId(before.state.context.session, 1)
    actor.choose(decision, before, StateId(0))
    transition = environment.step(
        JointAction(decision, PlayerPair("rock", "paper"))
    ).players.first
    sample = LearningSample(
        decision, StateId(0), "rock", transition.reward, StateId(1), boundary
    )
    with pytest.raises(ValueError, match="boundary"):
        actor.deliver(sample, transition)
    assert actor.cursor == 0
    with pytest.raises(ValueError, match="pending"):
        actor.choose(DecisionId(decision.session, 2), transition.after, StateId(1))
