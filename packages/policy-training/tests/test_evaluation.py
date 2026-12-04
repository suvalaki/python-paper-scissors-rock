"""Held-out evaluation keeps immutable source tables and explicit adaptation."""

import pytest

from policy_training.evaluation import AdaptiveEvaluation, FrozenEvaluation, evaluate
from policy_training.experiment import Experiment
from policy_training.settings.learners import QLearningLearner, SarsaLearner
from policy_training.versions import inference
from random_policy.settings import RandomPolicySettings
from rock_paper_scissors.training.experiments import OpponentExperiment


def test_frozen_and_adaptive_reports_are_reproducible_and_separate() -> None:
    config = OpponentExperiment(rounds=15, opponents=(RandomPolicySettings[str](),))
    run = Experiment(config)
    run.train(2)
    snapshot = run.snapshots()[0]
    artifact = inference(snapshot)
    for behavior in (FrozenEvaluation(), AdaptiveEvaluation()):
        results = evaluate(config, artifact, (101, 102, 103), behavior)
        assert results == evaluate(config, artifact, (101, 102, 103), behavior)
        assert all(
            0 < item.visited_state_actions <= item.available_state_actions
            for item in results
        )
        assert all(item.behavior == behavior.identity for item in results)
    assert run.snapshots()[0] == snapshot


@pytest.mark.parametrize("seeds", [(), (17,), (1, 1), (True,), (-1,)])
def test_invalid_or_training_seeds_rejected(seeds: tuple[int, ...]) -> None:
    config = OpponentExperiment()
    artifact = inference(Experiment(config).snapshots()[0])
    with pytest.raises(ValueError):
        evaluate(config, artifact, seeds, FrozenEvaluation())


def test_conflicting_algorithm_and_seed_overrides_rejected() -> None:
    sarsa = OpponentExperiment(learner=SarsaLearner())
    artifact = inference(Experiment(sarsa).snapshots()[0])
    with pytest.raises(ValueError, match="algorithm"):
        evaluate(OpponentExperiment(), artifact, (101,), FrozenEvaluation())
    random_override = OpponentExperiment(opponents=(RandomPolicySettings[str](seed=5),))
    with pytest.raises(ValueError, match="opponent seed"):
        evaluate(
            random_override,
            inference(Experiment(random_override).snapshots()[0]),
            (101,),
            FrozenEvaluation(),
        )
    learner_override = OpponentExperiment(learner=QLearningLearner(seed=5))
    with pytest.raises(ValueError, match="learner seed"):
        evaluate(
            learner_override,
            inference(Experiment(learner_override).snapshots()[0]),
            (101,),
            AdaptiveEvaluation(),
        )
