"""Reproducible independent streams and generic full matches."""

from dataclasses import dataclass
from random import Random
from uuid import UUID

import pytest

from game_engine.domain.choices import ChoiceCatalogue, ChoiceId
from game_engine.domain.identities import SessionContext, SessionId
from game_engine.domain.outcomes import CompletedSession
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation, MatrixState
from game_engine.domain.transitions import Transition
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.history.memory import InMemoryHistory
from game_engine.participants.ai import AiParticipant
from game_engine.rendering.null import NullRenderer
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_engine.runtime.results import RuntimeEvent
from game_engine.runtime.runner import MatchRuntime
from random_policy.policy import RandomPolicy


@dataclass(frozen=True)
class ActionView:
    actions: tuple[ChoiceId, ...]


@pytest.mark.parametrize("size", [1, 4, 11])
def test_random_outputs_are_valid_and_reproducible(size: int) -> None:
    observation = ActionView(tuple(ChoiceId(i) for i in range(size)))
    left, right = RandomPolicy[ChoiceId](Random(42)), RandomPolicy[ChoiceId](Random(42))
    outputs = tuple(left.choose(observation) for _ in range(100))
    assert all(action in observation.actions for action in outputs)
    assert outputs == tuple(right.choose(observation) for _ in range(100))


def test_streams_are_independent() -> None:
    observation = ActionView(tuple(ChoiceId(i) for i in range(5)))
    busy = RandomPolicy[ChoiceId](Random(1))
    independent = RandomPolicy[ChoiceId](Random(2))
    reference = RandomPolicy[ChoiceId](Random(2))
    for _ in range(30):
        for _ in range(7):
            busy.choose(observation)
        assert independent.choose(observation) == reference.choose(observation)


def test_empty_capability_is_rejected() -> None:
    with pytest.raises(ValueError, match="at least one"):
        RandomPolicy[ChoiceId](Random(0)).choose(ActionView(()))


def test_random_policies_play_full_match() -> None:
    type Observation = MatrixObservation[ChoiceId]
    type Record = Transition[Observation, ChoiceId]
    specification = MatrixSpecification(
        ChoiceCatalogue(tuple(ChoiceId(i) for i in range(4))),
        tuple(tuple(float(i - j) for j in range(4)) for i in range(4)),
    )
    environment = MatrixEnvironment(ZeroSumMatrixRules(specification))
    first = AiParticipant[Observation, ChoiceId](RandomPolicy[ChoiceId](Random(1)))
    second = AiParticipant[Observation, ChoiceId](RandomPolicy[ChoiceId](Random(2)))
    store = InMemoryHistory[Record]()
    report = MatchRuntime[MatrixState[ChoiceId], Observation, ChoiceId](
        environment,
        PlayerPair(first, second),
        lambda: store,
        NullRenderer[RuntimeEvent[Observation, ChoiceId]](),
    ).run(SessionContext(SessionId(UUID(int=1))), 100)
    assert isinstance(report.outcome, CompletedSession)
    assert len(store.snapshot()) == 100
    assert (
        environment.state.scores.first.value == -environment.state.scores.second.value
    )
