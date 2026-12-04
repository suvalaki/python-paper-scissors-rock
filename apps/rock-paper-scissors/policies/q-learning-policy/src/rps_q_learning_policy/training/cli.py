"""Launch this policy's training configuration through shared dispatch."""

from policy_training.cli import run_with_settings
from rps_q_learning_policy.training.settings import RpsTrainingSettings


def main(args: list[str] | None = None) -> int:
    return run_with_settings(args, RpsTrainingSettings)


if __name__ == "__main__":
    raise SystemExit(main())
