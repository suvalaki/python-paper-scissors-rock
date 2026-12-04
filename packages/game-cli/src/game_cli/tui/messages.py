"""Only public observations, committed records and final reports cross to the UI."""

from collections.abc import Hashable

from textual.message import Message

from game_cli.game import Observation, Outcome, Record
from game_cli.tui.input import PromptToken
from game_engine.runtime.results import RunReport


class PromptRequested[ActionT: Hashable](Message):
    def __init__(self, observation: Observation[ActionT], token: PromptToken) -> None:
        super().__init__()
        self.observation, self.token = observation, token


class RoundPresented[ActionT: Hashable](Message):
    def __init__(self, record: Record[ActionT]) -> None:
        super().__init__()
        self.record = record


class OutcomePresented[ActionT: Hashable](Message):
    def __init__(self, outcome: Outcome[ActionT]) -> None:
        super().__init__()
        self.outcome = outcome


class InputRejected(Message):
    pass


class MatchFinished[ActionT: Hashable](Message):
    def __init__(self, report: RunReport[Record[ActionT]]) -> None:
        super().__init__()
        self.report = report


class MatchCrashed(Message):
    def __init__(self, failure: Exception) -> None:
        super().__init__()
        self.failure = failure


class MatchInterrupted(Message):
    pass


class MatchStopped(Message):
    def __init__(self, code: int) -> None:
        super().__init__()
        self.code = code


type GameMessage[ActionT: Hashable] = (
    PromptRequested[ActionT]
    | RoundPresented[ActionT]
    | OutcomePresented[ActionT]
    | MatchFinished[ActionT]
    | InputRejected
    | MatchCrashed
    | MatchInterrupted
    | MatchStopped
)
