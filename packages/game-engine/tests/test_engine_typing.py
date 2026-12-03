"""Check positive typing and reject only the intended contract violations."""

import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[3]
_EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "type_contracts"


def _check(path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "ty",
            "check",
            "--project",
            str(_ROOT),
            "--output-format",
            "concise",
            "--color",
            "never",
            str(path),
        ],
        cwd=_ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


def test_valid_engine_contract_relationships() -> None:
    result = _check(_EXAMPLES / "valid.py")
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize(
    ("name", "codes"),
    [
        ("wrong_policy.py", ("invalid-assignment", "invalid-argument-type")),
        ("wrong_feedback.py", ("invalid-assignment",)),
        (
            "wrong_history.py",
            ("invalid-assignment", "invalid-argument-type", "invalid-assignment"),
        ),
        (
            "wrong_environment.py",
            ("invalid-assignment", "invalid-argument-type", "invalid-assignment"),
        ),
        ("wrong_codec.py", ("invalid-argument-type", "invalid-assignment")),
        ("wrong_outcome.py", ("invalid-argument-type",)),
    ],
)
def test_invalid_contracts_fail_for_the_intended_reasons(
    name: str, codes: tuple[str, ...]
) -> None:
    result = _check(_EXAMPLES / name)
    output = result.stdout + result.stderr
    assert result.returncode == 1, output
    diagnostics = re.findall(r"(?m)^(.+):\d+:\d+: error\[([a-z-]+)\]", output)
    assert Counter(code for _, code in diagnostics) == Counter(codes), output
    assert {Path(path).name for path, _ in diagnostics} == {name}, output
