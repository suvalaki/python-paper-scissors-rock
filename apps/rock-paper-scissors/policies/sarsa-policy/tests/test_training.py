"""The concrete SARSA package owns typed defaults and its training entry point."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from policy_training.checkpoints import load_checkpoint
from rps_sarsa_policy import entrypoints
from rps_sarsa_policy.training.experiments import RpsSarsaOpponentExperiment


def test_owned_sarsa_configuration_trains_the_sarsa_backend(tmp_path: Path) -> None:
    configuration = RpsSarsaOpponentExperiment(rounds=2)
    checkpoint = tmp_path / "checkpoint.json"
    assert (
        entrypoints.training(
            [
                "train",
                "--experiment",
                configuration.model_dump_json(),
                "--segments",
                "1",
                "--table",
                str(tmp_path / "table.json"),
                "--checkpoint",
                str(checkpoint),
                "--report",
                str(tmp_path / "report.json"),
            ]
        )
        == 0
    )
    result = load_checkpoint(checkpoint)
    assert result.snapshots()[0].algorithm.value == "sarsa"
    assert result.snapshots()[0].updates == 2
    with pytest.raises(ValidationError):
        RpsSarsaOpponentExperiment.model_validate({"learner": {"kind": "q-learning"}})


def test_base_install_reports_its_own_optional_dependency(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(entrypoints, "training_is_available", lambda: False)
    for command in (entrypoints.training, entrypoints.benchmark):
        assert command(["--help"]) == 2
        assert (
            capsys.readouterr().err
            == "Install rps-sarsa-policy[training] to use this command.\n"
        )


def test_owned_dataset_and_self_play_commands(tmp_path: Path) -> None:
    from dataset_support import FrozenHistory
    from dataset_support.models import ActionPoint
    from dataset_support.series.partition_settings import (
        PartitionSettings,
        SliceSettings,
    )
    from dataset_support.series.settings import ActionSeriesSettings
    from dataset_support.series.source import SourceReference
    from policy_support.artifacts.text import TextActions
    from rps_game_definition.game import STANDARD_GAME, Gesture
    from rps_sarsa_policy.training.experiments import (
        RpsSarsaDatasetExperiment,
        RpsSarsaSelfPlayExperiment,
    )

    history = FrozenHistory(
        tuple(ActionPoint(index, Gesture.ROCK) for index in range(3))
    )
    source = ActionSeriesSettings.from_history(
        history,
        STANDARD_GAME.catalogue,
        SourceReference("fixed", "rock-v1"),
        TextActions[Gesture](),
    )
    partitions = PartitionSettings(
        train=SliceSettings(start=0, stop=1),
        validation=SliceSettings(start=1, stop=2),
        test=SliceSettings(start=2, stop=3),
    )
    configurations = (
        (RpsSarsaDatasetExperiment(source=source, partitions=partitions, rounds=1), 1),
        (RpsSarsaSelfPlayExperiment(rounds=1), 2),
    )

    for configuration, expected_learners in configurations:
        directory = tmp_path / configuration.kind
        checkpoint = directory / "checkpoint.json"
        assert (
            entrypoints.training(
                [
                    "train",
                    "--experiment",
                    configuration.model_dump_json(),
                    "--segments",
                    "1",
                    "--table",
                    str(directory / "table.json"),
                    "--checkpoint",
                    str(checkpoint),
                    "--report",
                    str(directory / "report.json"),
                ]
            )
            == 0
        )
        snapshots = load_checkpoint(checkpoint).snapshots()
        assert len(snapshots) == expected_learners
        assert all(snapshot.updates == 1 for snapshot in snapshots)
