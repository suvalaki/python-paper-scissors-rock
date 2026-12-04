"""Concrete defaults and generic custom matrices meet at the same training API."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from fixed_policy.settings import FixedPolicySettings
from policy_training.cli import main as generic_main
from policy_training.settings.experiments import OpponentExperiment
from rock_paper_scissors.training.cli import main as app_main


def test_generic_training_requires_a_declared_game_and_app_supplies_defaults(
    tmp_path: Path,
) -> None:
    with pytest.raises(ValidationError):
        OpponentExperiment()
    outputs = [
        "--table",
        str(tmp_path / "t.json"),
        "--checkpoint",
        str(tmp_path / "c.json"),
        "--report",
        str(tmp_path / "r.json"),
    ]
    assert app_main(["train", "--segments", "1", *outputs]) == 0
    assert generic_main(["train", "--segments", "1", *outputs]) == 2
    custom = OpponentExperiment(
        actions=("left", "right"),
        rewards=((0, 2), (-2, 0)),
        opponents=(FixedPolicySettings[str](choice="right"),),
        rounds=2,
    )
    assert (
        generic_main(
            [
                "train",
                "--experiment",
                custom.model_dump_json(),
                "--segments",
                "1",
                *outputs,
            ]
        )
        == 0
    )
