"""Status comes from canonical outcomes and scores, without a second scorekeeper."""

from collections.abc import Hashable
from typing import override

from game_cli.game import Outcome
from game_cli.views.base import StatusView
from game_engine.domain.outcomes import (
    CancelledSession,
    CompletedSession,
    RecordedProgress,
)


class PlainStatusView[ActionT: Hashable](StatusView[ActionT, str]):
    @override
    def present(self, model: Outcome[ActionT], /) -> str:
        rounds = model.progress.completed_rounds
        if isinstance(model, CompletedSession):
            heading = f"Completed {rounds} rounds."
        elif isinstance(model, CancelledSession):
            heading = f"Cancelled after {rounds} rounds ({model.reason.name.lower()})."
        else:
            heading = f"Failed after {rounds} rounds: {model.failure.message}."
        if isinstance(model.progress, RecordedProgress):
            scores = model.progress.last_record.players.first.after.state.scores
            return (
                f"{heading} Final score: you={scores.first.value:g}, "
                f"computer={scores.second.value:g}\n"
            )
        return f"{heading} Final score: you=0, computer=0\n"
