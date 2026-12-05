"""Generic stock imports and record types do not depend on market/ML packages."""

import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize("fixture,expected", [("valid.py", 0), ("wrong.py", 1)])
def test_band_and_action_relationships(fixture: str, expected: int) -> None:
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


def test_core_imports_without_market_client_or_numerical_packages() -> None:
    root = Path(__file__).resolve().parents[4]
    paths = [
        root / p / "src"
        for p in (
            "packages/game-engine",
            "packages/dataset-support",
            "packages/datasets/stock-close-actions",
        )
    ]
    code = (
        "import sys; sys.path[:0]=sys.argv[1:]; "
        "from decimal import Decimal; from stock_close_actions.three_bands import ThreeBandClassifier; "
        "import stock_close_actions.builder, stock_close_actions.five_bands; "
        "ThreeBandClassifier(Decimal('0')).classify(Decimal('1')); "
        "assert not {'pydantic','pydantic_settings','numpy','pandas','yfinance','exchange_calendars',"
        "'torch','skrl','game_cli','rock_paper_scissors','policy_training'}.intersection(sys.modules)"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-S", "-c", code, *map(str, paths)],
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
