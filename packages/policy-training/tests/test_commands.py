"""Train, resume, evaluate, diagnose and play reloaded tables through real apps."""

import json
from io import StringIO
from pathlib import Path

import pytest

from game_engine.domain.outcomes import CompletedSession
from policy_support.artifacts.files import read_json
from policy_support.artifacts.json_data import mapping, sequence
from policy_training.checkpoints import load_checkpoint
from policy_training.settings.learners import QLearningLearner, SarsaLearner
from rock_paper_scissors.application import GameApplication
from rps_policy_support.training.experiments import OpponentExperiment
from rps_q_learning_policy.entrypoints import legacy_training as main


@pytest.mark.parametrize(
    "learner,opponent",
    [(SarsaLearner(), "frozen-sarsa"), (QLearningLearner(), "frozen-q-learning")],
)
def test_commands_export_reload_play_evaluate_resume(
    tmp_path: Path, learner: SarsaLearner | QLearningLearner, opponent: str
) -> None:
    config = OpponentExperiment(learner=learner, rounds=5)
    table, checkpoint, report = (
        tmp_path / name for name in ("table.json", "checkpoint.json", "train.json")
    )
    outputs = [
        "--table",
        str(table),
        "--checkpoint",
        str(checkpoint),
        "--report",
        str(report),
    ]
    assert (
        main(
            [
                "train",
                "--experiment",
                config.model_dump_json(),
                "--segments",
                "2",
                *outputs,
            ]
        )
        == 0
    )
    app = GameApplication()
    game = app.play(
        app.configure(["play", "--rounds", "3", opponent, "--path", str(table)]),
        StringIO("rock\npaper\nscissors\n"),
        StringIO(),
    )
    assert isinstance(game.outcome, CompletedSession)
    before = table.read_bytes()
    for command in ("evaluate-frozen", "evaluate-adaptive"):
        evaluation = tmp_path / f"{command}.json"
        assert (
            main(
                [
                    command,
                    "--table",
                    str(table),
                    "--report",
                    str(evaluation),
                    "--experiment",
                    config.model_dump_json(),
                ]
            )
            == 0
        )
        result = mapping(
            read_json(evaluation),
            {
                "format",
                "behavior",
                "configuration",
                "versions",
                "results",
                "source_artifact",
            },
        )
        assert len(sequence(result["results"])) == 6
    assert table.read_bytes() == before
    assert (
        main(["resume", "--source", str(checkpoint), "--segments", "1", *outputs]) == 0
    )
    assert load_checkpoint(checkpoint).next_segment == 3


def test_diagnostic_callback_counts_and_memory(tmp_path: Path) -> None:
    path = tmp_path / "diagnostic.json"
    config = OpponentExperiment(rounds=4)
    assert (
        main(
            [
                "diagnose",
                "--report",
                str(path),
                "--segments",
                "2",
                "--experiment",
                config.model_dump_json(),
            ]
        )
        == 0
    )
    data = mapping(
        read_json(path),
        {
            "format",
            "configuration",
            "versions",
            "operations",
            "dense_storage",
            "python_memory",
            "memory_scope",
        },
    )
    operations = sequence(data["operations"])
    counts = {}
    for value in operations:
        assert isinstance(value, dict)
        counts[value["operation"]] = value["count"]
    assert counts["learner_update"] == 8
    assert counts["feedback"] == 8
    assert counts["collection"] == 8
    assert counts["policy_decision"] == 16
    assert sequence(data["dense_storage"])


def test_configuration_and_input_failures(tmp_path: Path) -> None:
    same = str(tmp_path / "same.json")
    assert main(["train", "--table", same, "--checkpoint", same, "--report", same]) == 2
    assert (
        main(
            [
                "resume",
                "--source",
                same,
                "--table",
                same + "t",
                "--checkpoint",
                same + "c",
                "--report",
                same + "r",
            ]
        )
        == 1
    )
    assert (
        main(
            [
                "train",
                "--table",
                same + "t",
                "--checkpoint",
                same + "c",
                "--report",
                same + "r",
                "--segments",
                "0",
            ]
        )
        == 2
    )


def test_tampered_checkpoints_are_rejected(tmp_path: Path) -> None:
    table, checkpoint, report = (
        tmp_path / name for name in ("table.json", "checkpoint.json", "report.json")
    )
    assert (
        main(
            [
                "train",
                "--segments",
                "1",
                "--table",
                str(table),
                "--checkpoint",
                str(checkpoint),
                "--report",
                str(report),
            ]
        )
        == 0
    )
    original = checkpoint.read_text()
    for field, replacement in (
        ("format", "unknown"),
        ("trainer_version", "0"),
        ("next_segment", 999),
        ("learners", []),
    ):
        raw: object = json.loads(original)
        assert isinstance(raw, dict)
        raw[field] = replacement
        checkpoint.write_text(json.dumps(raw))
        with pytest.raises(ValueError):
            load_checkpoint(checkpoint)
