"""A standard logging adapter demonstrates the same callback extension point."""

from collections.abc import Callable
from logging import Logger
from typing import override

from game_engine.contracts.callbacks.base import Callback


class LoggingCallback[EventT](Callback[EventT]):
    def __init__(self, logger: Logger, formatter: Callable[[EventT], str]) -> None:
        self._logger, self._formatter = logger, formatter

    @override
    def on_event(self, event: EventT, /) -> None:
        self._logger.info("%s", self._formatter(event))
