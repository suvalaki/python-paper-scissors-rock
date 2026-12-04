"""Repeated updates do not retain the disabled library writer's timing samples."""

from learner_tests.support import backend, session

from game_engine.domain.boundaries import RoundLimitReached
from game_engine.domain.identities import DecisionId
from game_engine.domain.rewards import Reward
from policy_support.tabular.identities import StateId
from policy_support.tabular.models import LearningSample
from skrl_policy_support.library import PublicAgent


def test_library_diagnostics_remain_bounded_without_an_active_writer() -> None:
    learner = backend()
    assert isinstance(learner.agent, PublicAgent)
    for index in range(1, 101):
        identity = session(index)
        learner.begin(identity)
        prepared = learner.prepare(DecisionId(identity, 1), StateId(0))
        learner.learn(
            LearningSample(
                prepared.decision,
                prepared.state,
                prepared.action,
                Reward(1),
                StateId(1),
                RoundLimitReached(),
            )
        )
        assert not learner.agent.agent.tracking_data
    assert learner.snapshot().updates == 100
