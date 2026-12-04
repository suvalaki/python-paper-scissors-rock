"""Actual library updates distinguish real endings from collection cutoffs."""

from dataclasses import replace
from typing import TYPE_CHECKING, override

import pytest

from fixed_policy.policy import FixedPolicy
from game_engine.domain.decisions import JointAction
from game_engine.domain.identities import PlayerId
from game_engine.domain.players import PlayerPair
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import Terminated, Transition
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from policy_support.tabular.data import TableData
from policy_training.actors.learner import LearnerActor
from policy_training.actors.policy import PolicyActor
from policy_training.assembly import make_backend
from policy_training.base import Opponent
from policy_training.collection import SegmentDriver
from policy_training.settings.learners import QLearningLearner, SarsaLearner
from rock_paper_scissors.training.experiments import OpponentExperiment

if TYPE_CHECKING:
    from policy_training.actors.base import CollectionActor


class OneStepEnvironment(MatrixEnvironment[str]):
    @override
    def step(
        self, actions: JointAction[str], /
    ) -> Transition[MatrixObservation[str], str]:
        return replace(super().step(actions), ending=Terminated())


@pytest.mark.parametrize(
    "learner",
    [
        SarsaLearner(history=0, learning_rate=0.25, discount=0.5, epsilon=0),
        QLearningLearner(history=0, learning_rate=0.25, discount=0.5, epsilon=0),
    ],
)
@pytest.mark.parametrize(
    "environment_type", [MatrixEnvironment[str], OneStepEnvironment]
)
def test_collection_boundary_numeric_oracle(
    learner: SarsaLearner | QLearningLearner,
    environment_type: type[MatrixEnvironment[str]],
) -> None:
    config = OpponentExperiment(learner=learner)
    spec = config.specification()
    backend = make_backend(config, learner, PlayerId.FIRST)
    initial = backend.snapshot()
    backend.restore(
        replace(
            initial,
            table=TableData(
                initial.table.metadata, ((4, 2, 1), (0, 0, 0)), initial.table.visits
            ),
        )
    )
    actors: PlayerPair[CollectionActor[str]] = PlayerPair(
        LearnerActor(backend),
        PolicyActor(Opponent(FixedPolicy("rock", spec.catalogue))),
    )
    result = SegmentDriver(
        environment_type(ZeroSumMatrixRules(spec)),
        spec,
        learner.options().space(spec.catalogue),
        1,
        actors,
    ).run(1)
    # Own rock vs rock yields0:4+.25*(.5*4-4)=3.5 on cutoff,
    # and4+.25*(0-4)=3 on true termination.
    expected_value = 3.0 if isinstance(result.boundary, Terminated) else 3.5
    assert backend.snapshot().table.values[0][0] == expected_value
    assert backend.snapshot().updates == 1
