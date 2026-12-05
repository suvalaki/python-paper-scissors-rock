"""Training registry binding for the packaged RPS DQN opponent."""

from contextlib import AbstractContextManager
from importlib.resources import as_file, files
from pathlib import Path

from policy_training.neural.tasks import DqnTask
from rps_dqn_policy.builder import build_network
from rps_policy_support.training.neural_task import make_experiment


def checkpoint() -> AbstractContextManager[Path]:
    return as_file(files("rps_dqn_policy").joinpath("weights.pt"))


def binding(identifier: str) -> DqnTask:
    if identifier != "rps-dqn":
        raise ValueError(f"Unsupported RPS training task {identifier!r}")
    return DqnTask(
        identifier,
        make_experiment,
        numeric_dim=6,
        action_count=3,
        width=32,
        discount=0.9,
        build=build_network,
        checkpoint=checkpoint,
    )
