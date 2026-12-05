"""Verify packaged AAPL instances against the published runs from outside the repo."""

import hashlib
import json
from dataclasses import asdict
from pathlib import Path

import pytest

from policy_training.cli import main
from policy_training.neural.experiments import evaluate_named_policy
from rps_dqn_policy.instances import named_policy as dqn_policy
from rps_ppo_policy.instances import named_policies, named_policy

REPORTS = Path(__file__).resolve().parents[2] / "benchmarks" / "reports" / "market-rl"


@pytest.mark.parametrize("identity", [p.id for p in named_policies()])
def test_packaged_ppo_replays_its_published_metrics(
    identity: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    instance = named_policy(identity)
    report = json.loads((REPORTS / f"{identity}.json").read_bytes())
    with instance.checkpoint() as checkpoint:
        assert (
            hashlib.sha256(checkpoint.read_bytes()).hexdigest()
            == report["checkpoint_sha256"]
        )
    assert instance.configuration.kind.value == report["model"]["kind"]
    assert instance.configuration.width == report["model"]["width"]
    assert (
        json.loads(json.dumps(asdict(evaluate_named_policy(identity))))
        == report["test"]
    )


def test_dqn_can_be_evaluated_by_name_from_an_empty_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    instance = dqn_policy()
    report = json.loads((REPORTS / f"{instance.id}.json").read_bytes())
    with instance.checkpoint() as checkpoint:
        assert (
            hashlib.sha256(checkpoint.read_bytes()).hexdigest()
            == report["checkpoint_sha256"]
        )
    assert instance.configuration.discount == report["config"]["discount"]
    assert instance.configuration.width == report["model"]["width"]
    assert main(["evaluate-neural", "--policy", instance.id]) == 0
    assert json.loads(capsys.readouterr().out) == report["test"]


@pytest.mark.parametrize("identity", ["rps-mlp", "rps-dqn"])
def test_policy_train_accepts_both_neural_learners_and_replays_custom_checkpoint(
    identity: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        main(
            [
                "train-neural",
                "--policy",
                identity,
                "--episodes",
                "1",
                "--width",
                "8",
                "--seed",
                "33",
                "--output",
                str(tmp_path),
            ]
        )
        == 0
    )
    capsys.readouterr()
    report = json.loads((tmp_path / f"{identity}.json").read_bytes())
    assert report["model"]["width"] == 8
    assert report["config"]["episodes"] == 1
    assert report["seed"] == 33
    path = tmp_path / f"{identity}.pt"
    assert (
        main(["evaluate-neural", "--policy", identity, "--checkpoint", str(path)]) == 0
    )
    assert json.loads(capsys.readouterr().out) == report["test"]


def test_evaluation_rejects_weights_from_a_different_named_policy(
    capsys: pytest.CaptureFixture[str],
) -> None:
    wrong = named_policy("market-mlp")
    with wrong.checkpoint() as source:
        assert (
            main(
                [
                    "evaluate-neural",
                    "--policy",
                    "market-news",
                    "--checkpoint",
                    str(source),
                ]
            )
            == 1
        )
    assert "different policy" in capsys.readouterr().err
