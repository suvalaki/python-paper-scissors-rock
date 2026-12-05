"""Inference installs advertise training with an actionable optional-extra message."""

from rps_policy_support.entrypoints import missing_training, training_is_available


def training(args: list[str] | None = None) -> int:
    if not training_is_available():
        return missing_training("rps-q-learning-policy")
    from rps_q_learning_policy.training.cli import main

    return main(args)


def benchmark(args: list[str] | None = None) -> int:
    if not training_is_available():
        return missing_training("rps-q-learning-policy")
    from rps_q_learning_policy.training.benchmark import main

    return main(args)


def legacy_training(args: list[str] | None = None) -> int:
    if not training_is_available():
        return missing_training("rps-q-learning-policy")
    from policy_training.cli import run_with_settings
    from rps_policy_support.training.legacy_settings import RpsTrainingSettings

    return run_with_settings(args, RpsTrainingSettings)


def legacy_benchmark(args: list[str] | None = None) -> int:
    if not training_is_available():
        return missing_training("rps-q-learning-policy")
    from policy_training.benchmark import run_with_settings
    from rps_policy_support.training.legacy_settings import RpsBenchmarkSettings

    return run_with_settings(args, RpsBenchmarkSettings)
