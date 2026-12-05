"""Final summaries retain the outcome and a declared recent-history window."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_cli.experience.base import SessionSummaryView
from game_cli.experience.models import HumanIdentity, MatchInformation, SessionSummary
from game_cli.experience.outcome_heading import outcome_heading
from game_cli.experience.statistics import PlainStatisticsView
from game_cli.experience.words import counted
from game_cli.game import Record
from game_cli.labels.base import ActionLabels
from game_cli.statistics.models import RoundOutcome
from game_cli.statistics.reward_sign import RewardSignClassifier
from game_engine.domain.identities import PlayerId


def round_text[ActionT: Hashable](
    record: Record[ActionT],
    information: MatchInformation,
    labels: ActionLabels[ActionT],
) -> str:
    first = labels.label(record.players.first.action)
    second = labels.label(record.players.second.action)
    outcome = RewardSignClassifier[ActionT]().classify(record, PlayerId.FIRST)
    if isinstance(information.participants.first, HumanIdentity):
        result = {
            RoundOutcome.WIN: "win",
            RoundOutcome.LOSS: "loss",
            RoundOutcome.DRAW: "tie",
        }[outcome]
    else:
        result = {
            RoundOutcome.WIN: information.participants.first.label,
            RoundOutcome.LOSS: information.participants.second.label,
            RoundOutcome.DRAW: "draw",
        }[outcome]
    return (
        f"Round {record.decision.round_number}: "
        f"{information.participants.first.label}={first}, "
        f"{information.participants.second.label}={second} -> {result}\n"
    )


@dataclass(frozen=True, slots=True)
class PlainSessionSummaryView[ActionT: Hashable](SessionSummaryView[ActionT, str]):
    labels: ActionLabels[ActionT]

    @override
    def present(self, model: SessionSummary[ActionT], /) -> str:
        outcome = model.outcome
        heading = outcome_heading(outcome)
        statistics = PlainStatisticsView(model.information, self.labels).present(
            model.statistics
        )
        history = "".join(
            round_text(item, model.information, self.labels) for item in model.recent
        )
        return f"{heading}\n{statistics}Recent history ({counted(len(model.recent), 'round')}):\n{history}"
