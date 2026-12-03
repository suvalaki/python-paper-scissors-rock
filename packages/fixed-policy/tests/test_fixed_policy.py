"""Fixed selection validates declared catalogue compatibility."""

from dataclasses import dataclass
from uuid import UUID

import pytest

from fixed_policy.policy import FixedPolicy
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


@dataclass(frozen=True)
class ActionView:
    actions: tuple[ChoiceId, ...]


def test_selected_choice_and_catalogue_compatibility() -> None:
    catalogue = ChoiceCatalogue((ChoiceId(0), ChoiceId(1)))
    policy = FixedPolicy(ChoiceId(1), catalogue)
    assert policy.choose(ActionView(catalogue.actions)) == ChoiceId(1)
    with pytest.raises(ValueError, match="belong"):
        FixedPolicy(ChoiceId(9), catalogue)
    for actions in ((ChoiceId(1), ChoiceId(0)), (ChoiceId(1),), ()):
        with pytest.raises(ValueError, match="catalogue"):
            policy.choose(ActionView(actions))


def test_fixed_policies_play_full_match() -> None:
    type Observation = MatrixObservation[ChoiceId]
    type Record = Transition[Observation, ChoiceId]
    catalogue = ChoiceCatalogue((ChoiceId(0), ChoiceId(1)))
    environment = MatrixEnvironment(
        ZeroSumMatrixRules(MatrixSpecification(catalogue, ((0.0, 2.0), (-2.0, 0.0))))
    )
    first = AiParticipant[Observation, ChoiceId](FixedPolicy(ChoiceId(0), catalogue))
    second = AiParticipant[Observation, ChoiceId](FixedPolicy(ChoiceId(1), catalogue))
    report = MatchRuntime[MatrixState[ChoiceId], Observation, ChoiceId](
        environment,
        PlayerPair(first, second),
        InMemoryHistory[Record],
        NullRenderer[RuntimeEvent[Observation, ChoiceId]](),
    ).run(SessionContext(SessionId(UUID(int=1))), 13)
    assert isinstance(report.outcome, CompletedSession)
    assert report.outcome.progress.completed_rounds == 13
    assert environment.state.scores.first.value == 26
