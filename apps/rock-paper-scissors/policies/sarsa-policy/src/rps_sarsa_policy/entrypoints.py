"""Optional SARSA training is selected without loading it during inference imports."""

from rps_policy_support.entrypoints import missing_training, training_is_available


def training(args: list[str] | None = None) -> int:
    if not training_is_available():
        return missing_training("rps-sarsa-policy")
    from rps_sarsa_policy.training.cli import main

    return main(args)


def benchmark(args: list[str] | None = None) -> int:
    if not training_is_available():
        return missing_training("rps-sarsa-policy")
    from rps_sarsa_policy.training.benchmark import main

    return main(args)
