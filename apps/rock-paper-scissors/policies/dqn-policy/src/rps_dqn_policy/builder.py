"""Construct the RPS network and restore its packaged training output."""

from deep_q_policy import build_q_network
from game_engine.domain.choices import ChoiceCatalogue
from rps_game_definition.game import Gesture
from rps_policy_support.neural import RpsNetworkPolicy
from rps_policy_support.weights import load_parameters
from torch_dqn_backend.network import DeepQNetwork
from torch_policy_backend.window import WindowPolicy


def build_network(width: int) -> DeepQNetwork:
    return build_q_network(numeric_dim=6, action_count=3, width=width)


def build_policy(catalogue: ChoiceCatalogue[Gesture]) -> RpsNetworkPolicy:
    model = build_network(32)
    model.load_state_dict(
        load_parameters("rps_dqn_policy", "marketrl-dqn-v1"), strict=True
    )
    return RpsNetworkPolicy(catalogue, WindowPolicy(model))
