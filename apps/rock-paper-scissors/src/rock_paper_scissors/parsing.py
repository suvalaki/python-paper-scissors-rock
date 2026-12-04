"""A named concrete parser specialization."""

from game_cli.parsing.catalogue import CatalogueInputParser
from rock_paper_scissors.definition import LABELS
from rock_paper_scissors.game import Gesture


class GestureInputParser(CatalogueInputParser[Gesture]):
    def __init__(self) -> None:
        super().__init__(LABELS)
