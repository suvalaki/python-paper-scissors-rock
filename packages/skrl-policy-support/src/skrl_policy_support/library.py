"""Contain third-party annotations behind a concrete typed public-API facade."""

from typing import override

from skrl.agents.torch.q_learning import Q_LEARNING
from skrl.agents.torch.sarsa import SARSA
from torch import Tensor

from skrl_policy_support.base import LibraryAgent


class PublicAgent(LibraryAgent):
    def __init__(self, agent: SARSA | Q_LEARNING) -> None:
        self.agent = agent

    @override
    def act(
        self,
        observations: Tensor,
        states: Tensor | None,
        *,
        timestep: int,
        timesteps: int,
    ) -> tuple[object, object]:
        actions, info = self.agent.act(
            observations, states, timestep=timestep, timesteps=timesteps
        )
        return actions, info

    @override
    def record_transition(
        self,
        *,
        observations: Tensor,
        states: Tensor,
        actions: Tensor,
        rewards: Tensor,
        next_observations: Tensor,
        next_states: Tensor,
        terminated: Tensor,
        truncated: Tensor,
        timestep: int,
        timesteps: int,
    ) -> None:
        self.agent.record_transition(
            observations=observations,
            states=states,
            actions=actions,
            rewards=rewards,
            next_observations=next_observations,
            next_states=next_states,
            terminated=terminated,
            truncated=truncated,
            infos={},
            timestep=timestep,
            timesteps=timesteps,
        )

    @override
    def post_interaction(self, *, timestep: int, timesteps: int) -> None:
        try:
            self.agent.post_interaction(timestep=timestep, timesteps=timesteps)
        finally:
            # skrl appends update timings even with its writer disabled.
            self.agent.tracking_data.clear()
