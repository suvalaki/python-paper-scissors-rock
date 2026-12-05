"""The runtime posts presentation messages; widgets stay on the UI thread."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_cli.contracts.base import ConsolePresentation, PresentationFactory, TextOutput
from game_cli.game import Event, Observation
from game_cli.tui.base import MessageSink
from game_cli.tui.input import PromptInput
from game_cli.tui.messages import (
    GameMessage,
    InputRejected,
    OutcomePresented,
    PromptRequested,
    RoundPresented,
)
from game_engine.domain.transitions import Transition


class TuiPresentation[ActionT: Hashable](
    ConsolePresentation[Observation[ActionT], ActionT]
):
    def __init__(self, source: PromptInput, sink: MessageSink[ActionT]) -> None:
        self._source, self._sink = source, sink

    def _send(self, message: GameMessage[ActionT]) -> None:
        if not self._sink.send_game_message(message):
            self._source.close()

    @override
    def prompt(self, observation: Observation[ActionT], /) -> None:
        token = self._source.begin_prompt()
        if token is not None:
            self._send(PromptRequested(observation, token))

    @override
    def invalid(self, raw: str, /) -> None:
        self._send(InputRejected())

    @override
    def render(self, event: Event[ActionT], /) -> None:
        if isinstance(event, Transition):
            self._send(RoundPresented(event))
        else:
            self._send(OutcomePresented(event))


@dataclass(frozen=True, slots=True)
class TuiPresentationFactory[ActionT: Hashable](PresentationFactory[ActionT]):
    source: PromptInput
    sink: MessageSink[ActionT]

    @override
    def build(self, output: TextOutput, /) -> TuiPresentation[ActionT]:
        return TuiPresentation(self.source, self.sink)
