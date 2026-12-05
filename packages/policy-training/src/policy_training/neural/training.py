"""On-policy clipped PPO for finite PettingZoo rollouts, plus frozen evaluation."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import torch
from torch import Tensor

from game_pettingzoo.prediction.base import ChoiceEnv, Observation
from neural_policy_support.torch.inputs import Inputs as TensorInputs

if TYPE_CHECKING:
    from actor_critic_policy.config import TrainingConfig
    from actor_critic_policy.torch.network import ActorCritic
    from actor_critic_policy.torch.training import PPOLearner


@dataclass(frozen=True)
class TrainingSummary:
    majority_action: int
    steps: int
    episodes: int
    mean_reward: float


@dataclass(frozen=True)
class Scores:
    correct: int
    total_reward: float
    accuracy: float
    mean_reward: float
    action_counts: tuple[int, ...]
    confusion: tuple[tuple[int, ...], ...]


@dataclass(frozen=True)
class EvaluationResult:
    samples: int
    policy: Scores
    majority: Scores
    persistence: Scores


@dataclass(frozen=True)
class Inputs(TensorInputs):
    """Adapt game observation dictionaries to reusable policy tensors."""

    @classmethod
    def from_observation(cls, view: Observation) -> Inputs:
        # Copy because environments may reuse feature buffers on subsequent steps.
        return cls(
            torch.tensor(view["numeric"]).unsqueeze(0),
            torch.tensor(view["news"]).unsqueeze(0),
            torch.tensor(view["mask"]).unsqueeze(0),
        )

    def predict(self, model: ActorCritic) -> tuple[Tensor, Tensor]:
        return model.forward(self.numeric, self.news, self.mask)


@dataclass
class Rollout:
    views: list[Inputs] = field(default_factory=list)
    actions: list[int] = field(default_factory=list)
    log_probs: list[Tensor] = field(default_factory=list)
    values: list[Tensor] = field(default_factory=list)
    rewards: list[float] = field(default_factory=list)
    target_counts: list[int] = field(default_factory=lambda: [0, 0, 0])
    bootstrap: float = 0.0


def _target(info: dict[str, object], action_count: int) -> int:
    value = info["target"]
    if not isinstance(value, int) or value not in range(action_count):
        raise ValueError("resolved action is outside the catalogue")
    return value


@torch.no_grad()
def _collect(
    env: ChoiceEnv,
    seed: int,
    learner: PPOLearner,
) -> Rollout:
    views, _ = env.reset(seed=seed)
    episode = Rollout(target_counts=[0] * env.action_count)
    while env.agents:
        inputs = Inputs.from_observation(views["policy"])
        action, log_prob, value = learner.sample(inputs)
        views, rewards, terminated, truncated, infos = env.step({"policy": action})
        episode.views.append(inputs)
        episode.actions.append(action)
        episode.log_probs.append(log_prob)
        episode.values.append(value)
        episode.rewards.append(rewards["policy"])
        episode.target_counts[_target(infos["policy"], env.action_count)] += 1
        if learner.config.discount and truncated["policy"] and not terminated["policy"]:
            _, last_value = Inputs.from_observation(views["policy"]).predict(
                learner.model
            )
            episode.bootstrap = last_value.item()
    if not episode.views:
        raise ValueError("training split yielded no observations")
    return episode


def train(
    model: ActorCritic, env_factory: Callable[[], ChoiceEnv], config: TrainingConfig
) -> TrainingSummary:
    """Use only observed action rewards for optimization; count revealed labels for the baseline."""
    from actor_critic_policy.torch.training import PPOLearner

    learner = PPOLearner(model, config)
    total_reward = 0.0
    model.train()
    with closing(env_factory()) as env:
        counts = [0] * env.action_count
        for epoch in range(config.episodes):
            episode = _collect(env, config.seed + epoch, learner)
            counts = [a + b for a, b in zip(counts, episode.target_counts, strict=True)]
            total_reward += sum(episode.rewards)
            learner.update(episode)
    model.eval()
    return TrainingSummary(
        counts.index(max(counts)),
        sum(counts),
        config.episodes,
        total_reward / sum(counts),
    )


type Decision = Callable[[Observation, int], int]


@torch.no_grad()
def _score(
    env_factory: Callable[[], ChoiceEnv], choose: Decision, seed: int, initial: int
) -> Scores:
    total = 0.0
    with closing(env_factory()) as env:
        if initial not in range(env.action_count):
            raise ValueError("majority action must be a valid action index")
        confusion = [[0] * env.action_count for _ in range(env.action_count)]
        views, reset_info = env.reset(seed=seed)
        previous = int(initial)
        prior = reset_info["policy"].get("previous_target")
        if isinstance(prior, int) and prior in range(env.action_count):
            previous = prior
        while env.agents:
            action = choose(views["policy"], previous)
            views, rewards, _, _, infos = env.step({"policy": action})
            previous = _target(infos["policy"], env.action_count)
            confusion[previous][action] += 1
            total += rewards["policy"]
    counts = tuple(map(sum, zip(*confusion, strict=True)))
    samples = sum(counts)
    if not samples:
        raise ValueError("evaluation split yielded no observations")
    correct = sum(confusion[i][i] for i in range(len(confusion)))
    return Scores(
        correct,
        total,
        correct / samples,
        total / samples,
        counts,
        tuple(map(tuple, confusion)),
    )


def evaluate(
    model: ActorCritic,
    env_factory: Callable[[], ChoiceEnv],
    majority_action: int,
    seed: int,
) -> EvaluationResult:
    """Replay each policy independently. Persistence uses only the previous resolved target."""
    model.eval()

    def greedy(view: Observation, _previous: int) -> int:
        logits, _ = Inputs.from_observation(view).predict(model)
        return int(logits.argmax(dim=-1).item())

    return evaluate_decisions(greedy, env_factory, majority_action, seed)


def evaluate_decisions(
    choose: Decision,
    env_factory: Callable[[], ChoiceEnv],
    majority_action: int,
    seed: int,
) -> EvaluationResult:
    """Score a frozen decision rule alongside train-majority and lag-one baselines."""
    policy = _score(env_factory, choose, seed, majority_action)
    majority = _score(
        env_factory, lambda _v, _p: majority_action, seed, majority_action
    )
    persistence = _score(env_factory, lambda _v, p: p, seed, majority_action)
    return EvaluationResult(sum(policy.action_counts), policy, majority, persistence)
