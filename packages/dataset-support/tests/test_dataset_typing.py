"""The builder port retains record, action and provenance types."""

import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize("name,expected", [("valid.py", 0), ("wrong.py", 1)])
def test_generic_relationships(name: str, expected: int) -> None:
    fixture = Path(__file__).resolve().parents[1] / "examples/type_contracts" / name
    result = subprocess.run(
        [sys.executable, "-m", "ty", "check", str(fixture)],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == expected, result.stdout + result.stderr
    if expected:
        assert "invalid-assignment" in result.stdout
