"""Deterministic scripted participants drive the actual match runtime."""

from dataclasses import dataclass
from typing import override
from uuid import UUID

from game_engine.contracts.feedback.base import FeedbackReceiver
from game_engine.contracts.participants.base import Participant
from game_engine.domain.choices import ChoiceCatalogue, ChoiceId
from game_engine.domain.decisions import SelectedAction
from game_engine.domain.feedback import PolicyFeedback
from game_engine.domain.identities import SessionContext, SessionId
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation, MatrixState
from game_engine.domain.transitions import Transition
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.history.memory import InMemoryHistory
from game_engine.rendering.null import NullRenderer
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_engine.runtime.results import RuntimeEvent
from game_engine.runtime.session import SessionPlan

type Observation = MatrixObservation[ChoiceId]
type Record = Transition[Observation, ChoiceId]
type Plan = SessionPlan[MatrixState[ChoiceId], Observation, ChoiceId]


class ScriptedParticipant(Participant[Observation, ChoiceId]):
    def __init__(self, offset: int) -> None:
        self._offset = offset

    @override
    def choose(self, observation: Observation, /) -> SelectedAction[ChoiceId]:
        index = (observation.state.completed_rounds + self._offset) % len(
            observation.actions
        )
        return SelectedAction(observation.actions[index])


class FeedbackCounter(FeedbackReceiver[PolicyFeedback[Observation, ChoiceId]]):
    def __init__(self) -> None:
        self.count = 0

    @override
    def receive(self, feedback: PolicyFeedback[Observation, ChoiceId], /) -> None:
        self.count += 1


@dataclass(frozen=True)
class HeadlessSession:
    plan: Plan
    store: InMemoryHistory[Record]


def build_headless(rounds: int, choices: int, seed: int) -> HeadlessSession:
    specification = MatrixSpecification(
        ChoiceCatalogue(tuple(ChoiceId(i) for i in range(choices))),
        tuple(tuple(float(i - j) for j in range(choices)) for i in range(choices)),
    )
    store = InMemoryHistory[Record]()
    plan = SessionPlan[MatrixState[ChoiceId], Observation, ChoiceId](
        SessionContext(SessionId(UUID(int=1)), seed),
        rounds,
        MatrixEnvironment(ZeroSumMatrixRules(specification)),
        PlayerPair(
            ScriptedParticipant(seed % choices),
            ScriptedParticipant((seed + 1) % choices),
        ),
        lambda: store,
        NullRenderer[RuntimeEvent[Observation, ChoiceId]](),
        PlayerPair((FeedbackCounter(),), (FeedbackCounter(),)),
    )
    return HeadlessSession(plan, store)
