"""Discover configured DQN runs without importing a model or dataset provider."""

from __future__ import annotations

from typing import TYPE_CHECKING, override

from policy_training.neural.tasks import TaskCatalogue
from rps_dqn_policy.instances import named_policies

if TYPE_CHECKING:
    from policy_training.neural.tasks import DqnTask


class DqnCatalogue(TaskCatalogue):
    @property
    @override
    def identifiers(self) -> tuple[str, ...]:
        return ("rps-dqn", *(instance.id for instance in named_policies()))

    @override
    def build(self, identifier: str) -> DqnTask:
        from rps_dqn_policy.training_task import binding

        return binding(identifier)
