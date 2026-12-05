"""Discover configured PPO runs without importing a model or dataset provider."""

from __future__ import annotations

from typing import TYPE_CHECKING, override

from policy_training.neural.tasks import TaskCatalogue
from rps_ppo_policy.instances import named_policies

if TYPE_CHECKING:
    from policy_training.neural.tasks import PpoTask


class PpoCatalogue(TaskCatalogue):
    @property
    @override
    def identifiers(self) -> tuple[str, ...]:
        return ("rps-mlp", *(instance.id for instance in named_policies()))

    @override
    def build(self, identifier: str) -> PpoTask:
        from rps_ppo_policy.training_task import binding

        return binding(identifier)
