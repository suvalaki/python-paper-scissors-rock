"""A framework-free contract probe consumes actual player feedback into states."""

from dataclasses import replace
from typing import override
from uuid import UUID

import pytest

from game_engine.contracts.policies.base import FeedbackPolicy
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.decisions import JointAction
from game_engine.domain.feedback import PolicyFeedback, RoundCompleted, SessionStarted
from game_engine.domain.identities import DecisionId, SessionContext, SessionId
from game_engine.domain.outcomes import CompletedSession
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation, MatrixState
from game_engine.domain.transitions import Terminated, Transition
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.history.memory import InMemoryHistory
from game_engine.participants.ai import AiParticipant
from game_engine.rendering.null import NullRenderer
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_engine.runtime.results import RuntimeEvent
from game_engine.runtime.runner import MatchRuntime
from policy_support.tabular.encoding.joint_history import JointHistoryEncoder
from policy_support.tabular.history import JointMove
from policy_support.tabular.identities import StateId
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.models import LearningSample, PreparedDecision
from policy_support.tabular.objective import ContinuingDiscountedReward
from policy_support.tabular.space import HistorySpace
from policy_support.validation import completed_sample

type View = MatrixObservation[int]
type Record = Transition[View, int]


class CollectorProbe(FeedbackPolicy[View, int]):
    """Record typed samples only; deliberately implements no value update."""

    def __init__(self, encoder: JointHistoryEncoder[int], action: int) -> None:
        self.encoder, self.action = encoder, action
        self.state = encoder.initial
        self.prepared: list[PreparedDecision[StateId, int]] = []
        self.samples: list[LearningSample[StateId, int]] = []

    @override
    def choose(self, observation: View, /) -> int:
        decision = DecisionId(
            observation.state.context.session, observation.state.completed_rounds + 1
        )
        self.prepared.append(PreparedDecision(decision, self.state, self.action))
        return self.action

    @override
    def receive(self, event: PolicyFeedback[View, int], /) -> None:
        if isinstance(event, SessionStarted):
            self.state = self.encoder.initial
        elif isinstance(event, RoundCompleted):
            sample = completed_sample(event.transition.before, event)
            after = self.encoder.advance(
                self.state, JointMove(sample.own, sample.opponent)
            )
            self.samples.append(
                LearningSample(
                    event.decision,
                    self.state,
                    event.transition.action,
                    event.transition.reward,
                    after,
                    event.boundary,
                )
            )
            self.state = after


class TerminalEnvironment(MatrixEnvironment[int]):
    @override
    def step(self, actions: JointAction[int], /) -> Record:
        return replace(super().step(actions), ending=Terminated())


@pytest.mark.parametrize(
    "environment_type", [MatrixEnvironment[int], TerminalEnvironment]
)
def test_state_and_action_contracts_follow_committed_feedback_and_final_boundary(
    environment_type: type[MatrixEnvironment[int]],
) -> None:
    catalogue = ChoiceCatalogue((0, 1))
    env = environment_type(
        ZeroSumMatrixRules(MatrixSpecification(catalogue, ((0.0, 2.0), (-2.0, 0.0))))
    )
    encoder = JointHistoryEncoder(catalogue, HistorySpace(2, 1, TableLimits(5, 10, 40)))
    left, right = CollectorProbe(encoder, 0), CollectorProbe(encoder, 1)
    report = MatchRuntime[MatrixState[int], View, int](
        env,
        PlayerPair(AiParticipant(left), AiParticipant(right)),
        InMemoryHistory[Record],
        NullRenderer[RuntimeEvent[View, int]](),
        PlayerPair((left,), (right,)),
    ).run(SessionContext(SessionId(UUID(int=1))), 2)
    assert isinstance(report.outcome, CompletedSession), report.diagnostics
    objective = ContinuingDiscountedReward(0.9)
    for probe, expected_state, expected_reward in (
        (left, StateId(2), 2.0),
        (right, StateId(3), -2.0),
    ):
        assert (
            len(probe.prepared)
            == len(probe.samples)
            == report.outcome.progress.completed_rounds
        )
        for prepared, sample in zip(probe.prepared, probe.samples, strict=True):
            assert prepared.decision == sample.decision
            assert prepared.state == sample.state
            assert prepared.action == sample.action
            assert sample.next_state == expected_state
            assert sample.reward.value == expected_reward
        expected_discount = 0.0 if isinstance(env, TerminalEnvironment) else 0.9
        assert (
            objective.bootstrap_discount(probe.samples[-1].boundary)
            == expected_discount
        )
        assert probe.samples[0].state == encoder.initial
