"""This policy's training profile reuses native pyperf tooling."""

from policy_training.benchmark import run_with_settings
from rps_q_learning_policy.training.settings import RpsBenchmarkSettings


def main(args: list[str] | None = None) -> int:
    return run_with_settings(args, RpsBenchmarkSettings)
