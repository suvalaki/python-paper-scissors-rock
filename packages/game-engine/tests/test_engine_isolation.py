"""The installed public API remains usable without optional dependencies."""

import subprocess
import sys
from importlib.resources import files
from pathlib import Path


def test_all_engine_modules_import_with_only_the_standard_library() -> None:
    source = Path(__file__).resolve().parents[1] / "src"
    script = (
        "import importlib, pkgutil, sys; "
        "sys.path.insert(0, sys.argv[1]); "
        "import game_engine; "
        "modules = tuple(pkgutil.walk_packages(game_engine.__path__, 'game_engine.')); "
        "[importlib.import_module(module.name) for module in modules]; "
        "assert modules; "
        "print(len(modules))"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-S", "-c", script, str(source)],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert int(result.stdout.strip()) > 0


def test_engine_distribution_exposes_type_information() -> None:
    assert files("game_engine").joinpath("py.typed").is_file()
