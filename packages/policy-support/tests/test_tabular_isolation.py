"""All tabular foundations import without frameworks or application code."""

import subprocess
import sys
from pathlib import Path


def test_complete_tabular_api_is_framework_free() -> None:
    project = Path(__file__).resolve().parents[1]
    script = (
        "import importlib, pkgutil, sys; sys.path[:0] = sys.argv[1:]; "
        "import policy_support.tabular; "
        "[importlib.import_module(item.name) for item in pkgutil.walk_packages("
        "policy_support.tabular.__path__, prefix='policy_support.tabular.')]; "
        "assert not {'skrl','torch','numpy','pettingzoo','pydantic','pydantic_settings',"
        "'game_cli','game_benchmarks'}.intersection(sys.modules)"
    )
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-S",
            "-c",
            script,
            str(project / "src"),
            str(project.parent / "game-engine/src"),
        ],
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
