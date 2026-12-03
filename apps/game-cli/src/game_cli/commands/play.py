"""A play request has exactly one supported policy-settings value."""

from fixed_policy.settings import FixedPolicySettings
from game_cli.commands.base import MatchSettings
from game_cli.game import Gesture
from random_policy.settings import RandomPolicySettings

type OpponentSettings = RandomPolicySettings[Gesture] | FixedPolicySettings[Gesture]


class PlayCommand(MatchSettings):
    opponent: OpponentSettings
