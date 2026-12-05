"""Collect three-choice transitions and baseline counts for DQN experiments."""

from collections.abc import Callable
from contextlib import closing

from policy_training.neural.environments.base import AGENT, ChoiceEnv
from policy_training.neural.training import Inputs, TrainingSummary
from policy_training.neural.value_learning.policy import QPolicy
from torch_dqn_backend.learner import DqnConfig, Learner
from torch_dqn_backend.replay import Transition


def train_dqn(
    model: QPolicy, factory: Callable[[], ChoiceEnv], config: DqnConfig
) -> TrainingSummary:
    model.train()
    learner = Learner(model, config)
    counts = [0] * model.action_count
    total = 0.0
    with closing(factory()) as env:
        for ep in range(config.episodes):
            obs, _ = env.reset(seed=config.seed + ep)
            view = Inputs.from_observation(obs[AGENT])
            while env.agents:
                action = learner.action(view)
                obs, rewards, terminated, _, info = env.step({AGENT: action})
                after = Inputs.from_observation(obs[AGENT])
                learner.observe(
                    Transition(view, action, rewards[AGENT], after, terminated[AGENT])
                )
                label = info[AGENT]["target"]
                if not isinstance(label, int) or label not in range(model.action_count):
                    raise ValueError("resolved action is outside the catalogue")
                counts[label] += 1
                total += rewards[AGENT]
                view = after
    if not learner.steps:
        raise ValueError("DQN training split is empty")
    model.eval()
    return TrainingSummary(
        counts.index(max(counts)), learner.steps, config.episodes, total / learner.steps
    )
