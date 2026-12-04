"""Every game consumer shares a definition that imports with only the engine."""

import subprocess
import sys
from pathlib import Path


def test_definition_import_has_no_cli_policy_or_training_dependency() -> None:
    project = Path(__file__).resolve().parents[1]
    root = project.parents[2]
    code = "import sys; sys.path[:0]=sys.argv[1:]; import rps_game_definition.game; assert not {'rock_paper_scissors','game_cli','policy_training','pydantic','numpy','torch'}.intersection(sys.modules)"
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-S",
            "-c",
            code,
            str(project / "src"),
            str(root / "packages/game-engine/src"),
        ],
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
