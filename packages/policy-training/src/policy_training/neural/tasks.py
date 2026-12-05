"""Discover the policy-owned environment, architecture, and frozen weights for a run."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from importlib.metadata import entry_points
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Callable
    from contextlib import AbstractContextManager
    from pathlib import Path

    from pydantic import JsonValue

    from actor_critic_policy.torch.network import ActorCritic
    from deep_q_policy.torch.network import DeepQNetwork
    from game_pettingzoo.prediction.base import ChoiceEnv
    from policy_training.neural.checkpoint import ModelSpec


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
    input_identity: str | None = None
    data_identity: str | None = None


@dataclass(frozen=True)
class PpoTask:
    identifier: str
    experiment: Callable[[], Experiment]
    model: ModelSpec
    build: Callable[[int], ActorCritic]
    checkpoint: Callable[[], AbstractContextManager[Path]]
    window: int = 8
    legacy_input_identity: str | None = None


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
    legacy_input_identity: str | None = None


GROUP = "policy_training.neural.tasks"
CATALOGUES = "policy_training.neural.catalogues"


class TaskCatalogue(ABC):
    """Metadata-only discovery delegates construction to the selected app binding."""

    @property
    @abstractmethod
    def identifiers(self) -> tuple[str, ...]: ...

    @abstractmethod
    def build(self, identifier: str) -> PpoTask | DqnTask: ...


def _catalogues() -> tuple[TaskCatalogue, ...]:
    result: list[TaskCatalogue] = []
    for point in entry_points(group=CATALOGUES):
        loaded: object = point.load()
        if not isinstance(loaded, type) or not issubclass(loaded, TaskCatalogue):
            raise ValueError(f"invalid neural task catalogue {point.name!r}")
        result.append(loaded())
    return tuple(result)


def task_names() -> tuple[str, ...]:
    """List installed tasks without importing providers or loading their weights."""
    names = tuple(point.name for point in entry_points(group=GROUP)) + tuple(
        name for catalogue in _catalogues() for name in catalogue.identifiers
    )
    if len(set(names)) != len(names):
        raise ValueError("neural task IDs must be unique across installed catalogues")
    return tuple(sorted(names))


def resolve_task(identifier: str) -> PpoTask | DqnTask:
    matches = tuple(entry_points(group=GROUP, name=identifier))
    catalogues = tuple(
        catalogue for catalogue in _catalogues() if identifier in catalogue.identifiers
    )
    if len(matches) + len(catalogues) != 1:
        raise ValueError(
            f"Expected one installed neural task {identifier!r}, found {len(matches) + len(catalogues)}"
        )
    definition = (
        catalogues[0].build(identifier) if catalogues else matches[0].load()(identifier)
    )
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
