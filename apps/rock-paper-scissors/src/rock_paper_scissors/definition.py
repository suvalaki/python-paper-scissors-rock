"""Standard rock-paper-scissors is assembled once from reusable components."""

from game_cli.definition import MatrixConsoleDefinition
from game_cli.labels.catalogue import CatalogueLabels
from game_cli.parsing.catalogue import CatalogueInputParser
from game_cli.rendering.plain import PlainPresentationFactory
from game_cli.views.collection import ConsoleViews
from game_cli.views.game import PlainGameView
from game_cli.views.history import PlainHistoryView
from game_cli.views.status import PlainStatusView
from rock_paper_scissors.game import STANDARD_GAME, Gesture

LABELS = CatalogueLabels(STANDARD_GAME.catalogue, ("rock", "paper", "scissors"))
VIEWS = ConsoleViews(
    PlainGameView(LABELS), PlainHistoryView(LABELS), PlainStatusView[Gesture]()
)
DEFINITION = MatrixConsoleDefinition(
    STANDARD_GAME, CatalogueInputParser(LABELS), PlainPresentationFactory(VIEWS)
)
