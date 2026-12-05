"""Construct the RPS network and restore its packaged training output."""

from actor_critic_policy import ModelKind, build_model
from game_engine.domain.choices import ChoiceCatalogue
from rps_game_definition.game import Gesture
from rps_policy_support.neural import RpsNetworkPolicy
from rps_policy_support.weights import load_parameters
from torch_policy_backend.window import WindowPolicy
from torch_ppo_backend.network import ActorCritic


def build_network(width: int) -> ActorCritic:
    return build_model(
        ModelKind.NUMERIC_MLP,
        numeric_dim=6,
        vocab_size=4096,
        action_count=3,
        width=width,
    )


def build_policy(catalogue: ChoiceCatalogue[Gesture]) -> RpsNetworkPolicy:
    model = build_network(32)
    model.load_state_dict(
        load_parameters("rps_ppo_policy", "marketrl-actor-critic-v1"), strict=True
    )
    return RpsNetworkPolicy(catalogue, WindowPolicy(model))
