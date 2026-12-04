"""Core generation imports with only the engine and standard library available."""

import subprocess
import sys
from pathlib import Path


def test_provider_core_has_no_settings_or_application_dependency() -> None:
    root = Path(__file__).resolve().parents[3]
    paths = [
        root / p / "src"
        for p in (
            "packages/game-engine",
            "packages/dataset-support",
            "packages/datasets/fixed-actions",
            "packages/datasets/seeded-random-actions",
        )
    ]
    code = (
        "import sys; sys.path[:0] = sys.argv[1:]; "
        "from game_engine.domain.choices import ChoiceCatalogue; "
        "from fixed_actions.builder import FixedActionsBuilder; "
        "from seeded_random_actions.builder import SeededRandomActionsBuilder; "
        "FixedActionsBuilder(ChoiceCatalogue(('a','b')), 'a', 2).build(); "
        "SeededRandomActionsBuilder(ChoiceCatalogue(('a','b')), 2, 9).build(); "
        "assert not {'pydantic','pydantic_settings','numpy','torch','skrl','yfinance',"
        "'rock_paper_scissors','game_cli'}.intersection(sys.modules)"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-S", "-c", code, *map(str, paths)],
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
