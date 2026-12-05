"""Train or replay an installed neural policy using the shared training command."""

import json
from abc import ABC, abstractmethod
from dataclasses import asdict
from pathlib import Path
from typing import override

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class NeuralCommand(BaseSettings, ABC):
    model_config = SettingsConfigDict(extra="forbid", frozen=True)
    policy: str = Field(min_length=1, description="Installed neural policy instance ID")

    @abstractmethod
    def execute(self) -> None:
        """Run the selected policy's training or evaluation workflow."""


class TrainNeuralCommand(NeuralCommand):
    """Train a registered neural policy on its associated task and dataset."""

    output: Path = Path("artifacts/neural-policies")
    episodes: int = Field(default=20, ge=1)
    seed: int = Field(default=42, ge=0, le=2**31 - 1)
    width: int | None = Field(default=None, ge=1)

    @override
    def execute(self) -> None:
        from policy_training.neural.tasks import PpoTask, resolve_task

        task = resolve_task(self.policy)
        if isinstance(task, PpoTask):
            from actor_critic_policy.config import TrainingConfig
            from policy_training.neural.experiments import run_experiment

            config = TrainingConfig(episodes=self.episodes, seed=self.seed)
            report = run_experiment(self.policy, self.output, config, self.width)
        else:
            from policy_training.neural.value_learning.experiment import run_dqn

            report = run_dqn(
                self.policy, self.output, self.episodes, self.seed, self.width
            )
        print(
            f"{self.policy}: {report.training.steps} training steps; "
            f"held-out accuracy {report.test.policy.accuracy:.1%}; "
            f"checkpoint {self.output / (self.policy + '.pt')}"
        )


class EvaluateNeuralCommand(NeuralCommand):
    """Evaluate packaged weights or a new checkpoint on the policy's held-out task."""

    checkpoint: Path | None = None

    @override
    def execute(self) -> None:
        from policy_training.neural.tasks import PpoTask, resolve_task

        task = resolve_task(self.policy)
        if isinstance(task, PpoTask):
            from policy_training.neural.experiments import (
                evaluate_checkpoint,
                evaluate_named_policy,
            )

            result = (
                evaluate_named_policy(self.policy)
                if self.checkpoint is None
                else evaluate_checkpoint(self.checkpoint, self.policy)
            )
        else:
            from policy_training.neural.value_learning.experiment import (
                replay_checkpoint,
                replay_named_policy,
            )

            result = (
                replay_named_policy(self.policy)
                if self.checkpoint is None
                else replay_checkpoint(self.checkpoint, self.policy)
            )
        print(json.dumps(asdict(result), indent=2, allow_nan=False))
