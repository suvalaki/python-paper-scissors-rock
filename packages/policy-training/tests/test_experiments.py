"""Real joint-action training, complete ownership and exact boundary resume."""

from pathlib import Path

import pytest

from fixed_policy.settings import FixedPolicySettings
from policy_support.artifacts.tables import load_table
from policy_support.artifacts.text import TextActions
from policy_training.checkpoints import export_primary, load_checkpoint, save_checkpoint
from policy_training.experiment import Experiment
from policy_training.settings.learners import QLearningLearner, SarsaLearner
from rock_paper_scissors.training.experiments import (
    OpponentExperiment,
    SelfPlayExperiment,
)


@pytest.mark.parametrize(
    "learner",
    [SarsaLearner(history=1, epsilon=0.5), QLearningLearner(history=1, epsilon=0.5)],
)
@pytest.mark.parametrize("position", ["first", "second"])
def test_train_export_and_exact_resume(
    tmp_path: Path, learner: SarsaLearner | QLearningLearner, position: str
) -> None:
    # Pydantic validates the external closed position identity.
    config = OpponentExperiment.model_validate(
        {"learner": learner, "position": position, "rounds": 9}
    )
    uninterrupted = Experiment(config)
    expected = uninterrupted.train(4)
    partial = Experiment(config)
    assert partial.train(2) == expected[:2]
    checkpoint = tmp_path / "checkpoint.json"
    save_checkpoint(checkpoint, partial)
    resumed = load_checkpoint(checkpoint)
    assert resumed.next_segment == 2
    assert resumed.train(2) == expected[2:]
    assert resumed.snapshots() == uninterrupted.snapshots()
    export = tmp_path / "inference.json"
    export_primary(export, resumed)
    artifact = load_table(
        export, config.specification(), config.player, TextActions[str]()
    )
    assert artifact.table == resumed.snapshots()[0].table
    assert resumed.snapshots()[0].updates == 36


def test_self_play_restores_both_persistent_learners(tmp_path: Path) -> None:
    config = SelfPlayExperiment(
        rounds=7, learner=QLearningLearner(epsilon=0.5), peer=SarsaLearner(epsilon=0.5)
    )
    whole = Experiment(config)
    expected = whole.train(4)
    split = Experiment(config)
    assert split.train(1) == expected[:1]
    path = tmp_path / "self-play.json"
    save_checkpoint(path, split)
    resumed = load_checkpoint(path)
    assert resumed.train(3) == expected[1:]
    assert resumed.snapshots() == whole.snapshots()
    assert len(resumed.snapshots()) == 2


def test_noncyclic_matrix_training_and_seed_interleaving() -> None:
    config = OpponentExperiment(
        actions=("a", "b"),
        rewards=((0, 3), (-3, 0)),
        opponents=(FixedPolicySettings[str](choice="b"),),
        rounds=12,
        learner=QLearningLearner(history=0, discount=0, epsilon=0.5),
    )
    independent = Experiment(config)
    independent.train(3)
    first, second = Experiment(config), Experiment(config)
    for _ in range(3):
        first.train(1)
        second.train(1)
    assert first.snapshots() == second.snapshots() == independent.snapshots()
    assert any(any(row) for row in first.snapshots()[0].table.values)


def test_opaque_or_adaptive_unrestored_opponents_rejected() -> None:
    with pytest.raises(ValueError):
        OpponentExperiment.model_validate({"opponents": [{"kind": "q-learning"}]})
    with pytest.raises(ValueError):
        SelfPlayExperiment(peer=SarsaLearner(history=2))
