"""Bind the generic Q network to the app's three-way observations and actions."""

import torch

from deep_q_policy import build_q_network
from policy_training.neural.environments.base import FEATURES, Observation
from policy_training.neural.training import Inputs
from torch_dqn_backend.network import DeepQNetwork


class QPolicy(DeepQNetwork):
    def __init__(
        self,
        width: int = 32,
        *,
        numeric_dim: int = FEATURES,
        action_count: int = 3,
        network: DeepQNetwork | None = None,
    ) -> None:
        parts = (
            network
            if network is not None
            else build_q_network(numeric_dim, action_count, width)
        )
        super().__init__(parts.numeric_dim, parts.encoder, parts.action_values)
        self.train(parts.training)

    @classmethod
    def from_network(cls, network: DeepQNetwork) -> "QPolicy":
        """Use the instance's initialized parameters without consuming another RNG draw."""
        return cls(network=network)

    @torch.no_grad()
    def select(self, view: Observation, _previous: int = 0) -> int:
        return int(self.forward(Inputs.from_observation(view)).argmax(-1).item())
