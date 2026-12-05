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
        raise ValueError(f"Unsupported RPS training task {identifier!r}")
    spec = ModelSpec(
        ModelKind.NUMERIC_MLP, numeric_dim=6, vocab_size=4096, action_count=3, width=32
    )
    return PpoTask(identifier, make_experiment, spec, build_network, checkpoint)
