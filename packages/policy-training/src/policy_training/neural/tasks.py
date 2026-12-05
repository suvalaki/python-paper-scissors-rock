"""Discover the policy-owned environment, architecture, and frozen weights for a run."""

from __future__ import annotations

from dataclasses import dataclass
from importlib.metadata import entry_points
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Callable
    from contextlib import AbstractContextManager
    from pathlib import Path

    from pydantic import JsonValue

    from policy_training.neural.checkpoint import ModelSpec
    from policy_training.neural.environments.base import ChoiceEnv
    from torch_dqn_backend.network import DeepQNetwork
    from torch_ppo_backend.network import ActorCritic


class SplitMetadata(Protocol):
    """A reproducible split may attach domain-specific evidence to run reports."""

    @property
    def fingerprint(self) -> str: ...
    def report(self) -> dict[str, JsonValue]: ...


@dataclass(frozen=True)
class Experiment:
    train: Callable[[], ChoiceEnv]
    validation: Callable[[], ChoiceEnv]
    test: Callable[[], ChoiceEnv]
    splits: SplitMetadata | None
    ablation_test: Callable[[], ChoiceEnv] | None = None


@dataclass(frozen=True)
class PpoTask:
    identifier: str
    experiment: Callable[[], Experiment]
    model: ModelSpec
    build: Callable[[int], ActorCritic]
    checkpoint: Callable[[], AbstractContextManager[Path]]
    window: int = 8


@dataclass(frozen=True)
class DqnTask:
    identifier: str
    experiment: Callable[[], Experiment]
    numeric_dim: int
    action_count: int
    width: int
    discount: float
    build: Callable[[int], DeepQNetwork]
    checkpoint: Callable[[], AbstractContextManager[Path]]
    window: int = 8


GROUP = "policy_training.neural.tasks"


def task_names() -> tuple[str, ...]:
    """List installed tasks without importing providers or loading their weights."""
    return tuple(sorted(point.name for point in entry_points(group=GROUP)))


def resolve_task(identifier: str) -> PpoTask | DqnTask:
    matches = tuple(entry_points(group=GROUP, name=identifier))
    if len(matches) != 1:
        raise ValueError(
            f"Expected one installed neural task {identifier!r}, found {len(matches)}"
        )
    definition = matches[0].load()(identifier)
    if (
        not isinstance(definition, (PpoTask, DqnTask))
        or definition.identifier != identifier
    ):
        raise ValueError(f"Invalid definition for neural task {identifier!r}")
    return definition


def ppo_task(identifier: str) -> PpoTask:
    task = resolve_task(identifier)
    if not isinstance(task, PpoTask):
        raise ValueError(f"{identifier!r} is not a PPO task")
    return task


def dqn_task(identifier: str) -> DqnTask:
    task = resolve_task(identifier)
    if not isinstance(task, DqnTask):
        raise ValueError(f"{identifier!r} is not a DQN task")
    return task
