"""Lightweight optional-command diagnostics shared by concrete policy packages."""

import sys
from importlib.util import find_spec


def training_is_available() -> bool:
    return find_spec("policy_training") is not None


def missing_training(package: str) -> int:
    try:
        sys.stderr.write(f"Install {package}[training] to use this command.\n")
    except (OSError, UnicodeError, ValueError):
        return 2
    return 2
