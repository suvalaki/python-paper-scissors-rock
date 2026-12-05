"""A concrete settings union chooses declared recipe/dependency implementations."""

from game_cli.library.base import PolicyRecipe
from policy_support.tabular.parameters import Algorithm
from rock_paper_scissors.commands import OpponentSettings
from rock_paper_scissors.library.configured_recipe import ConfiguredRecipe
from rock_paper_scissors.library.frozen_recipe import FrozenRecipe
from rock_paper_scissors.library.learning_dependencies import LearningDependencies
from rock_paper_scissors.library.neural_dependencies import NeuralDependencies
from rock_paper_scissors.library.ready_dependencies import ReadyDependencies
from rps_dqn_policy.settings import RpsDqnPolicySettings
from rps_game_definition.game import STANDARD_GAME, Gesture
from rps_ppo_policy.settings import RpsPpoPolicySettings
from rps_q_learning_policy.frozen_settings import RpsFrozenQLearningPolicySettings
from rps_q_learning_policy.settings import RpsQLearningPolicySettings
from rps_sarsa_policy.frozen_settings import RpsFrozenSarsaPolicySettings
from rps_sarsa_policy.settings import RpsSarsaPolicySettings


def recipe(settings: OpponentSettings) -> PolicyRecipe[Gesture]:
    if isinstance(settings, RpsFrozenSarsaPolicySettings):
        return FrozenRecipe(settings, Algorithm.SARSA)
    if isinstance(settings, RpsFrozenQLearningPolicySettings):
        return FrozenRecipe(settings, Algorithm.Q_LEARNING)
    if isinstance(settings, RpsSarsaPolicySettings):
        settings.options().space(STANDARD_GAME.catalogue)
        return ConfiguredRecipe(settings, LearningDependencies("rps-sarsa-policy"))
    if isinstance(settings, RpsQLearningPolicySettings):
        settings.options().space(STANDARD_GAME.catalogue)
        return ConfiguredRecipe(settings, LearningDependencies("rps-q-learning-policy"))
    if isinstance(settings, RpsPpoPolicySettings):
        return ConfiguredRecipe(
            settings, NeuralDependencies("actor_critic_policy.torch", "rps-ppo-policy")
        )
    if isinstance(settings, RpsDqnPolicySettings):
        return ConfiguredRecipe(
            settings, NeuralDependencies("deep_q_policy.torch", "rps-dqn-policy")
        )
    return ConfiguredRecipe(settings, ReadyDependencies())
