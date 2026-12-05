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
        return recorded_binding(identifier)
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


def recorded_binding(identifier: str) -> DqnTask:
    from functools import partial

    from rps_dqn_policy.instances import named_policy
    from rps_policy_support.training.recorded import forecast_experiment

    instance = named_policy(identifier)
    projection = instance.inputs.projection()
    return DqnTask(
        identifier,
        partial(forecast_experiment, instance.dataset, projection),
        len(projection.names),
        3,
        instance.configuration.width,
        instance.configuration.discount,
        partial(instance.build, len(projection.names)),
        instance.checkpoint,
        projection.window,
        instance.legacy_input_identity,
    )
