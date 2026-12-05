"""Training registry binding for the packaged RPS PPO opponent."""

from contextlib import AbstractContextManager
from importlib.resources import as_file, files
from pathlib import Path

from actor_critic_policy import ModelKind
from policy_training.neural.checkpoint import ModelSpec
from policy_training.neural.tasks import PpoTask
from rps_policy_support.training.neural_task import make_experiment
from rps_ppo_policy.builder import build_network


def checkpoint() -> AbstractContextManager[Path]:
    return as_file(files("rps_ppo_policy").joinpath("weights.pt"))


def binding(identifier: str) -> PpoTask:
    if identifier != "rps-mlp":
        return recorded_binding(identifier)
    spec = ModelSpec(
        ModelKind.NUMERIC_MLP, numeric_dim=6, vocab_size=4096, action_count=3, width=32
    )
    return PpoTask(identifier, make_experiment, spec, build_network, checkpoint)


def recorded_binding(identifier: str) -> PpoTask:
    from functools import partial

    from rps_policy_support.training.recorded import forecast_experiment
    from rps_ppo_policy.instances import named_policy

    instance = named_policy(identifier)
    projection = instance.inputs.projection()
    spec = ModelSpec(
        instance.configuration.kind,
        len(projection.names),
        projection.tokenizer.vocabulary_size,
        3,
        instance.configuration.width,
        projection.calendar_index,
    )
    return PpoTask(
        identifier,
        partial(forecast_experiment, instance.dataset, projection),
        spec,
        partial(instance.build, spec.numeric_dim, spec.vocab_size),
        instance.checkpoint,
        projection.window,
        instance.legacy_input_identity,
    )
