"""The closed set of policy implementations available for RPS definitions."""

from enum import StrEnum


class PolicyKind(StrEnum):
    FIXED = "fixed"
    RANDOM = "random"
    MIRROR_LAST = "mirror-last"
    COUNTER_LAST = "counter-last"
    WIN_STAY_LOSE_COUNTER = "win-stay-lose-counter"
    IMITATE_WINNER = "imitate-winner"
    CUMULATIVE_FREQUENCY = "cumulative-frequency"
    WINDOWED_FREQUENCY = "windowed-frequency"
    RECENCY_WEIGHTED = "recency-weighted"
    OUTCOME_CONDITIONED = "outcome-conditioned"
    TRANSITION_RESPONSE = "transition-response"
    CONTEXT_MATCHING = "context-matching"
    SARSA = "sarsa"
    Q_LEARNING = "q-learning"
    FROZEN_SARSA = "frozen-sarsa"
    FROZEN_Q_LEARNING = "frozen-q-learning"
    PPO = "ppo-pretrained"
    DQN = "dqn-pretrained"
