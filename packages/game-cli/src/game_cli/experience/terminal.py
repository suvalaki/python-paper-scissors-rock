"""Friendly text presentation uses the same session projection as the TUI."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_cli.contracts.base import ConsolePresentation, PresentationFactory, TextOutput
from game_cli.experience.state import MatchState
from game_cli.experience.summary import PlainSessionSummaryView, round_text
from game_cli.game import Event, Observation
from game_cli.labels.base import ActionLabels
from game_cli.views.game import PlainGameView
from game_engine.domain.transitions import Transition


class ExperiencePresentation[ActionT: Hashable](
    ConsolePresentation[Observation[ActionT], ActionT]
):
    def __init__(
        self,
        output: TextOutput,
        labels: ActionLabels[ActionT],
        state: MatchState[ActionT],
    ) -> None:
        self.output, self.labels, self.state = output, labels, state
        self.prompt_view = PlainGameView(labels)

    def _write(self, text: str) -> None:
        self.output.write(text)
        self.output.flush()

    @override
    def prompt(self, observation: Observation[ActionT], /) -> None:
        self._write(self.prompt_view.present(observation))

    @override
    def invalid(self, raw: str, /) -> None:
        self._write("Invalid choice. Enter a listed name or number; q exits.\n")

    @override
    def render(self, event: Event[ActionT], /) -> None:
        if isinstance(event, Transition):
            if not self.state.accept(event):
                return
            self._write(round_text(event, self.state.information, self.labels))
            scores = event.players.first.after.state.scores
            self._write(f"Score: {scores.first.value:g} : {scores.second.value:g}\n")
        else:
            self._write(
                PlainSessionSummaryView(self.labels).present(self.state.finish(event))
            )


@dataclass(frozen=True, slots=True)
class ExperiencePresentationFactory[ActionT: Hashable](PresentationFactory[ActionT]):
    labels: ActionLabels[ActionT]
    state: MatchState[ActionT]
    presentation: type[ExperiencePresentation[ActionT]] = ExperiencePresentation

    @override
    def build(self, output: TextOutput, /) -> ExperiencePresentation[ActionT]:
        return self.presentation(output, self.labels, self.state)
