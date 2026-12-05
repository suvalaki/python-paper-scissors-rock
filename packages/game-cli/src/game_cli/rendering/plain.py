"""Compose independent game, history and status views over a text output."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_cli.contracts.base import ConsolePresentation, PresentationFactory, TextOutput
from game_cli.game import Event, Observation
from game_cli.views.collection import ConsoleViews
from game_engine.domain.transitions import Transition


class PlainRenderer[ActionT: Hashable](
    ConsolePresentation[Observation[ActionT], ActionT]
):
    def __init__(self, output: TextOutput, views: ConsoleViews[ActionT, str]) -> None:
        self._output, self._views = output, views

    @override
    def prompt(self, observation: Observation[ActionT], /) -> None:
        self._write(self._views.game.present(observation))

    @override
    def invalid(self, raw: str, /) -> None:
        self._write("Invalid choice. Enter a listed name or number.\n")

    @override
    def render(self, event: Event[ActionT], /) -> None:
        if isinstance(event, Transition):
            self._write(self._views.history.present((event,)))
        else:
            self._write(self._views.status.present(event))

    def _write(self, text: str) -> None:
        self._output.write(text)
        self._output.flush()


@dataclass(frozen=True, slots=True)
class PlainPresentationFactory[ActionT: Hashable](PresentationFactory[ActionT]):
    views: ConsoleViews[ActionT, str]

    @override
    def build(self, output: TextOutput, /) -> PlainRenderer[ActionT]:
        return PlainRenderer(output, self.views)
