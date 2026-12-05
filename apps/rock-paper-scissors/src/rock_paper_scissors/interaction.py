"""Concrete controls use the RPS parser's declared names and catalogue order."""

from game_cli.interaction.configured import ConfiguredHumanActions
from game_cli.interaction.models import HumanAction
from rps_game_definition.game import Gesture

HUMAN_ACTIONS = ConfiguredHumanActions[Gesture](
    (
        HumanAction(Gesture.ROCK, "Rock", "rock", ("r", "1")),
        HumanAction(Gesture.PAPER, "Paper", "paper", ("p", "2")),
        HumanAction(Gesture.SCISSORS, "Scissors", "scissors", ("s", "3")),
    )
)
