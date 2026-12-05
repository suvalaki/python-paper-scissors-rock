"""Bellman boundaries, replay and frozen Q-network inference."""

from pathlib import Path

import numpy as np
import torch

from policy_training.neural.environments.base import FEATURES, empty_window
from policy_training.neural.training import Inputs
from policy_training.neural.value_learning.experiment import (
    QCheckpoint,
    load_policy,
    save_policy,
)
from policy_training.neural.value_learning.policy import QPolicy
from torch_dqn_backend.learner import DqnConfig, Learner, bellman_targets
from torch_dqn_backend.replay import Replay, Transition


def test_bellman_targets_stop_only_at_true_termination() -> None:
    view = Inputs.from_observation(empty_window(2))
    memory = Replay(2)
    memory.entries.append(Transition(view, 0, 1.0, view, True))
    memory.entries.append(Transition(view, 1, -1.0, view, False))
    batch = memory.sample(np.random.default_rng(2), 2)
    policy = QPolicy(8)
    with torch.no_grad():
        policy.action_values.weight.zero_()
        policy.action_values.bias.copy_(torch.tensor([-1.0, 4.0, 2.0]))
    expected = torch.where(batch.terminated, 1.0, 1.0)
    torch.testing.assert_close(bellman_targets(batch, policy, 0.5), expected)
    assert not bellman_targets(batch, policy, 0.5).requires_grad
    torch.testing.assert_close(bellman_targets(batch, policy, 0.0), batch.rewards)


def test_replay_eviction_and_target_network_sync() -> None:
    torch.manual_seed(2)
    config = DqnConfig(capacity=2, batch_size=2, update_interval=2, target_interval=3)
    policy = QPolicy(8)
    learner = Learner(policy, config)
    view = Inputs.from_observation(empty_window(2))
    for action in [0, 1]:
        learner.observe(Transition(view, action, 2.0, view, True))
    assert not torch.equal(policy.action_values.bias, learner.target.action_values.bias)
    learner.observe(Transition(view, 2, 0.0, view, True))
    assert [entry.action for entry in learner.memory.entries] == [1, 2]
    torch.testing.assert_close(
        learner.target.action_values.bias, policy.action_values.bias
    )
    assert not learner.target.action_values.bias.requires_grad


def test_dqn_checkpoint_reproduces_all_q_values(tmp_path: Path) -> None:
    spec = QCheckpoint("rps-dqn", 8, 1, 20000042, None)
    path = tmp_path / "rps-dqn.pt"
    model = QPolicy(spec.width)
    obs = empty_window(2)
    obs["numeric"][-1] = np.arange(FEATURES, dtype=np.float32)
    obs["mask"][-1] = 1
    save_policy(path, model, spec)
    restored, actual = load_policy(path)
    assert actual == spec
    view = Inputs.from_observation(obs)
    torch.testing.assert_close(
        model.forward(view), restored.forward(view), rtol=0.0, atol=0.0
    )
