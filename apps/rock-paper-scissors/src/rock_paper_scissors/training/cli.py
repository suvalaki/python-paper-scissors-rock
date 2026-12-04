"""The app's training command supplies concrete defaults to shared dispatch."""

from policy_training.cli import run_with_settings
from rock_paper_scissors.training.settings import RpsTrainingSettings


def main(args: list[str] | None = None) -> int:
    return run_with_settings(args, RpsTrainingSettings)


if __name__ == "__main__":
    raise SystemExit(main())
