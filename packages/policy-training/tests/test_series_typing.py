"""Source action identities stay generic through the collection actor port."""

import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    "fixture,expected", [("series_valid.py", 0), ("series_wrong.py", 1)]
)
def test_series_actor_types(fixture: str, expected: int) -> None:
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
