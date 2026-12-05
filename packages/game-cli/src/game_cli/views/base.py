"""Views preserve their public model and presentation result types."""

from abc import abstractmethod
from collections.abc import Hashable
from typing import Protocol

from game_cli.game import Outcome, Record
from game_engine.domain.state import MatrixObservation


class View[ModelT, ResultT](Protocol):
    @abstractmethod
    def present(self, model: ModelT, /) -> ResultT: ...


class GameView[ActionT: Hashable, ResultT](
    View[MatrixObservation[ActionT], ResultT], Protocol
):
    """Present permitted pre-decision state; never pending choices."""


class HistoryView[ActionT: Hashable, ResultT](
    View[tuple[Record[ActionT], ...], ResultT], Protocol
):
    """Present confirmed, ordered rounds."""


class StatusView[ActionT: Hashable, ResultT](View[Outcome[ActionT], ResultT], Protocol):
    """Present canonical completion, cancellation or failure."""
