"""Intentional invalid fixtures must fail for their declared type violations."""

import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = Path(__file__).resolve().parents[1] / "examples/type_contracts"


@pytest.mark.parametrize(
    "filename,expected",
    [
        ("valid.py", ()),
        ("wrong_state.py", ("invalid-argument-type",)),
        ("wrong_action.py", ("invalid-argument-type",)),
        ("wrong_snapshot.py", ("invalid-argument-type", "invalid-assignment")),
        ("wrong_encoder.py", ("invalid-assignment", "invalid-argument-type")),
        ("wrong_composition.py", ("invalid-assignment",) * 3),
    ],
)
def test_tabular_contract_types(filename: str, expected: tuple[str, ...]) -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "ty",
            "check",
            "--project",
            str(ROOT),
            "--output-format",
            "concise",
            "--color",
            "never",
            str(EXAMPLES / filename),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    output = result.stdout + result.stderr
    diagnostics = re.findall(r"(?m)^(.+):\d+:\d+: error\[([a-z-]+)\]", output)
    assert result.returncode == (1 if expected else 0), output
    assert Counter(code for _, code in diagnostics) == Counter(expected), output
    assert {Path(path).name for path, _ in diagnostics} <= {filename}, output
