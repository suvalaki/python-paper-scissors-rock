"""The supplied three-action symmetric matrix."""

from enum import StrEnum

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.specification import MatrixSpecification


class Gesture(StrEnum):
    ROCK = "rock"
    PAPER = "paper"
    SCISSORS = "scissors"


STANDARD_GAME = MatrixSpecification(
    ChoiceCatalogue(tuple(Gesture)),
    ((0.0, -1.0, 1.0), (1.0, 0.0, -1.0), (-1.0, 1.0, 0.0)),
)
