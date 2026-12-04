"""Concrete training measurement settings reuse the shared pyperf runner."""

from policy_training.benchmark import run_with_settings
from rock_paper_scissors.training.settings import RpsBenchmarkSettings


def main(args: list[str] | None = None) -> int:
    return run_with_settings(args, RpsBenchmarkSettings)
