"""The application's text catalogue and reproducible opponent schedule."""

from fixed_policy.settings import FixedPolicySettings
from mirror_last_policy.settings import MirrorLastPolicySettings
from policy_training.settings.opponents import OpponentSettings
from rock_paper_scissors.game import STANDARD_GAME

ACTIONS = tuple(action.value for action in STANDARD_GAME.catalogue.actions)


def standard_opponents() -> tuple[OpponentSettings, ...]:
    return (FixedPolicySettings[str](choice="rock"), MirrorLastPolicySettings[str]())
