"""A named concrete specialization of the reusable plain presentation."""

from game_cli.contracts.base import TextOutput
from game_cli.rendering.plain import PlainRenderer as MatrixRenderer
from rock_paper_scissors.definition import VIEWS
from rock_paper_scissors.game import Gesture


class PlainRenderer(MatrixRenderer[Gesture]):
    def __init__(self, output: TextOutput) -> None:
        super().__init__(output, VIEWS)
