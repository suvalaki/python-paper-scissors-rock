"""Public presentation/screen composition rejects mismatched generic actions."""

import subprocess
import sys
from pathlib import Path


def test_tui_message_port_retains_action_type() -> None:
    project = Path(__file__).resolve().parents[1]
    checker = Path(sys.executable).parent / (
        "ty.exe" if sys.platform == "win32" else "ty"
    )
    for name, expected in (("valid_tui.py", 0), ("wrong_tui.py", 1)):
        result = subprocess.run(
            [str(checker), "check", str(project / "examples/type_contracts" / name)],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert result.returncode == expected, result.stdout + result.stderr
        if expected:
            assert "invalid-argument-type" in result.stdout
