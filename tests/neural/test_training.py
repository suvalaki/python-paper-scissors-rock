"""Regressions for reward-only PPO and portable frozen inference."""

from pathlib import Path

import pytest
import torch

from actor_critic_policy import ModelKind
from actor_critic_policy.config import TrainingConfig
from actor_critic_policy.torch.rollouts import Batch
from policy_training.neural.checkpoint import (
    ModelSpec,
    load_checkpoint,
    save_checkpoint,
)
from policy_training.neural.training import (
    Inputs,
    Rollout,
    evaluate,
    train,
)
from rps_policy_support.training.neural_environment import RpsEnv


def test_bootstrap_discount_and_detached_monte_carlo_returns() -> None:
    view = Inputs(
        torch.zeros(1, 1, 6),
        torch.zeros(1, 1, 1, dtype=torch.long),
        torch.ones(1, 1, dtype=torch.bool),
    )
    episode = Rollout(
        [view, view],
        [1, 2],
        list(torch.zeros(2)),
        list(torch.zeros(2)),
        [1.0, -1.0],
        [0, 1, 1],
        4.0,
    )
    batch = Batch.from_episode(episode, 0.5)
    torch.testing.assert_close(batch.returns, torch.tensor([1.5, 1.0]))
    assert not batch.advantages.requires_grad
    assert batch.advantages.mean().item() == pytest.approx(0.0)


def test_trained_weights_replay_held_out_rps(tmp_path: Path) -> None:
    threads = torch.get_num_threads()
    try:
        torch.set_num_threads(1)
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(42)
            spec = ModelSpec(ModelKind.NUMERIC_MLP, 6, 4096)
            model = spec.build()

            def factory() -> RpsEnv:
                return RpsEnv(horizon=32, window=8)

            result = train(
                model,
                factory,
                TrainingConfig(
                    episodes=20, seed=42, learning_rate=0.003, update_epochs=4
                ),
            )
            assert result.steps == 640
            path = tmp_path / "weights.pt"
            save_checkpoint(path, model, spec, {"game": "rps"})
            actual, configuration, metadata = load_checkpoint(path)
            assert configuration == spec and metadata == {"game": "rps"}
            expected = evaluate(model, factory, result.majority_action, 19)
            assert evaluate(actual, factory, result.majority_action, 19) == expected
            assert expected.policy.correct >= 29
            assert expected.majority.correct <= 11
    finally:
        torch.set_num_threads(threads)


@pytest.mark.parametrize("discount", [-0.1, 1.001, float("nan")])
def test_invalid_discount_rejected(discount: float) -> None:
    with pytest.raises(ValueError, match="discount"):
        TrainingConfig(discount=discount)
