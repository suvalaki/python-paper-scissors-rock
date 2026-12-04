"""Optional adapters do not introduce learning dependencies into game packages."""

import subprocess
import sys


def test_parallel_adapter_import_does_not_load_skrl_torch_or_terminal_app() -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            "import sys; import game_pettingzoo.environment; assert not {'torch', 'skrl', 'game_skrl', 'game_cli', 'pydantic_settings'} & set(sys.modules)",
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
