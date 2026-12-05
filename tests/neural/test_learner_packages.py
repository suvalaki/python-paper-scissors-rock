"""Exercise both optimizers independently of a three-action application."""

from dataclasses import dataclass

import torch
from torch import Tensor

from actor_critic_policy import ModelKind, build_model
from actor_critic_policy.config import TrainingConfig
from actor_critic_policy.torch.training import PPOLearner
from deep_q_policy import build_q_network
from deep_q_policy.torch.learner import DqnConfig, Learner
from deep_q_policy.torch.replay import Transition
from neural_policy_support.torch.inputs import Inputs


@dataclass
class Sample:
    views: tuple[Inputs, ...]
    actions: tuple[int, ...]
    log_probs: tuple[Tensor, ...]
    values: tuple[Tensor, ...]
    rewards: tuple[float, ...]
    bootstrap: float


def observation() -> Inputs:
    return Inputs(
        torch.ones((1, 2, 2)),
        torch.zeros((1, 2, 1), dtype=torch.long),
        torch.ones((1, 2), dtype=torch.bool),
    )


def test_cpu_builders_ignore_the_ambient_torch_default_device() -> None:
    with torch.device("meta"):
        actor = build_model(ModelKind.NUMERIC_MLP, 2, 3, action_count=5, width=8)
        value = build_q_network(2, action_count=5, width=8)
    assert all(parameter.device.type == "cpu" for parameter in actor.parameters())
    assert all(parameter.device.type == "cpu" for parameter in value.parameters())


def test_ppo_updates_on_five_action_reward_trace() -> None:
    model = build_model(
        ModelKind.NUMERIC_MLP, numeric_dim=2, vocab_size=3, action_count=5, width=8
    )
    learner = PPOLearner(model, TrainingConfig(update_epochs=1))
    view = observation()
    action, log_prob, value = learner.sample(view)
    previous = model.actor.weight.detach().clone()
    learner.update(Sample((view,), (action,), (log_prob,), (value,), (3.0,), 0.0))
    assert 0 <= action < 5
    assert not torch.equal(previous, model.actor.weight)


def test_dqn_explores_the_network_action_catalogue() -> None:
    model = build_q_network(numeric_dim=2, action_count=5, width=8)
    learner = Learner(
        model, DqnConfig(batch_size=1, update_interval=1, epsilon_end=1.0, seed=17)
    )
    view = observation()
    assert set(learner.action(view) for _ in range(100)) == set(range(5))
    before = model.action_values.bias.detach().clone()
    learner.observe(Transition(view, 4, -3.0, view, True))
    assert model.action_values.bias[4] != before[4]
