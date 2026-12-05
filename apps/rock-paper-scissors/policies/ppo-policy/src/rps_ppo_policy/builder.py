"""Construct the RPS network and restore its packaged training output."""

from actor_critic_policy import ModelKind, build_model
from actor_critic_policy.torch.network import ActorCritic
from game_engine.domain.choices import ChoiceCatalogue
from neural_policy_support.torch.window import WindowPolicy
from rps_game_definition.game import Gesture
from rps_policy_support.neural import RpsNetworkPolicy
from rps_policy_support.weights import load_parameters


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
