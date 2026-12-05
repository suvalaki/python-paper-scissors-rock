"""Named commands reject another policy before updates or output writes."""

from collections.abc import Callable
from pathlib import Path

import pytest

from policy_training.checkpoints import load_checkpoint
from policy_training.experiment import Experiment
from policy_training.settings.learners import QLearningLearner, SarsaLearner
from rps_policy_support.training.opponents import RpsOpponentExperiment
from rps_q_learning_policy.entrypoints import training as q_training
from rps_sarsa_policy.entrypoints import training as sarsa_training


@pytest.mark.parametrize(
    "producer,other,learner",
    [
        (q_training, sarsa_training, QLearningLearner()),
        (sarsa_training, q_training, SarsaLearner()),
    ],
)
def test_resume_is_owned_and_remains_exact(
    tmp_path: Path,
    producer: Callable[[list[str] | None], int],
    other: Callable[[list[str] | None], int],
    learner: QLearningLearner | SarsaLearner,
) -> None:
    settings = RpsOpponentExperiment(rounds=2, learner=learner)
    source = tmp_path / "source.json"
    assert (
        producer(
            [
                "train",
                "--experiment",
                settings.model_dump_json(),
                "--segments",
                "1",
                "--table",
                str(tmp_path / "first-table.json"),
                "--checkpoint",
                str(source),
                "--report",
                str(tmp_path / "first-report.json"),
            ]
        )
        == 0
    )
    original = source.read_bytes()
    table, checkpoint, report = (
        tmp_path / name for name in ("table.json", "checkpoint.json", "report.json")
    )
    arguments = [
        "resume",
        "--source",
        str(source),
        "--segments",
        "1",
        "--table",
        str(table),
        "--checkpoint",
        str(checkpoint),
        "--report",
        str(report),
    ]
    assert other(arguments) == 1
    assert not table.exists() and not checkpoint.exists() and not report.exists()
    assert source.read_bytes() == original
    assert producer(arguments) == 0
    whole = Experiment(settings)
    whole.train(2)
    assert load_checkpoint(checkpoint).snapshots() == whole.snapshots()
