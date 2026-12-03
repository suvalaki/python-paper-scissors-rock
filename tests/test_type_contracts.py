"""Run retained examples through the real, locked type checker."""

import re
import subprocess
import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
_EXAMPLES = _PROJECT_ROOT / "examples" / "type_contracts"


def _check_example(path: Path) -> subprocess.CompletedProcess[str]:
    """Use pytest's interpreter so ty and application dependencies share an env."""
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "ty",
            "check",
            "--project",
            str(_PROJECT_ROOT),
            "--output-format",
            "concise",
            "--color",
            "never",
            str(path),
        ],
        cwd=_PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


def test_valid_generic_contract_passes_type_checking() -> None:
    result = _check_example(_EXAMPLES / "valid.py")
    assert result.returncode == 0, result.stdout + result.stderr


def test_invalid_generic_contract_fails_for_exactly_the_intended_mismatches() -> None:
    result = _check_example(_EXAMPLES / "invalid.py")
    output = result.stdout + result.stderr
    assert result.returncode == 1, output
    diagnostics = re.findall(r"(?m)^(.+):\d+:\d+: error\[([a-z-]+)\]", output)
    # Import failures, missing ty, and unexpected diagnostics must fail this test.
    assert len(diagnostics) == 2, output
    assert {(Path(path).name, code) for path, code in diagnostics} == {
        ("invalid.py", "invalid-assignment"),
        ("invalid.py", "invalid-argument-type"),
    }, output
