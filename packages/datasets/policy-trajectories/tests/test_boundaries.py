"""Independent type fixtures and source imports retain the reusable boundary."""

import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize("fixture,expected", [("valid.py", 0), ("wrong.py", 1)])
def test_factory_and_transition_types(fixture: str, expected: int) -> None:
    project = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "ty",
            "check",
            str(project / "examples/type_contracts" / fixture),
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == expected, result.stdout + result.stderr
    if expected:
        assert "invalid-argument-type" in result.stdout


def test_core_imports_without_frameworks_or_app() -> None:
    root = Path(__file__).resolve().parents[4]
    paths = [
        root / p / "src"
        for p in (
            "packages/game-engine",
            "packages/dataset-support",
            "packages/datasets/policy-trajectories",
        )
    ]
    code = (
        "import sys; sys.path[:0]=sys.argv[1:]; "
        "import policy_trajectories.builder, policy_trajectories.decision_only, policy_trajectories.feedback_only, policy_trajectories.validation; "
        "assert not {'numpy','torch','skrl','pydantic','pydantic_settings','game_cli',"
        "'rock_paper_scissors','policy_training','yfinance'}.intersection(sys.modules)"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-S", "-c", code, *map(str, paths)],
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
