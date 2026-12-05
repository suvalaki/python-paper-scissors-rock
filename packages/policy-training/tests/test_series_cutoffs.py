"""A one-action series suffices for SARSA cutoff bootstrapping, with both roles."""

from dataclasses import replace
from typing import TYPE_CHECKING, Literal, override

import pytest

from game_engine.domain.decisions import JointAction
from game_engine.domain.identities import PlayerId
from game_engine.domain.players import PlayerPair
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import Terminated, Transition
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from policy_support.artifacts.text import TextActions
from policy_support.tabular.data import TableData
from policy_training.actors.learner import LearnerActor
from policy_training.assembly import make_backend
from policy_training.collection import SegmentDriver
from policy_training.series.actor import SeriesActor
from policy_training.series.partitions import SeriesSlice
from policy_training.series.source import ActionSeries, SourceReference
from policy_training.settings.learners import QLearningLearner, SarsaLearner
from rps_policy_support.training.experiments import OpponentExperiment

if TYPE_CHECKING:
    from policy_training.actors.base import CollectionActor


class TerminalEnvironment(MatrixEnvironment[str]):
    @override
    def step(
        self, actions: JointAction[str], /
    ) -> Transition[MatrixObservation[str], str]:
        return replace(super().step(actions), ending=Terminated())


@pytest.mark.parametrize(
    "learner",
    [
        QLearningLearner(history=0, learning_rate=0.25, discount=0.5, epsilon=0),
        SarsaLearner(history=0, learning_rate=0.25, discount=0.5, epsilon=0),
    ],
)
@pytest.mark.parametrize("position", ["first", "second"])
@pytest.mark.parametrize(
    "environment_type", [MatrixEnvironment[str], TerminalEnvironment]
)
def test_source_cursor_preserves_numeric_boundary_and_sarsa_handoff(
    learner: QLearningLearner | SarsaLearner,
    position: Literal["first", "second"],
    environment_type: type[MatrixEnvironment[str]],
) -> None:
    settings = OpponentExperiment(learner=learner, position=position)
    spec = settings.specification()
    backend = make_backend(settings, learner, settings.player)
    initial = backend.snapshot()
    backend.restore(
        replace(
            initial,
            table=TableData(
                initial.table.metadata, ((4, 2, 1), (0, 0, 0)), initial.table.visits
            ),
        )
    )
    series = ActionSeries(
        spec.catalogue,
        ("rock",),
        SourceReference("fixed", "rock-v1"),
        TextActions[str](),
    )
    peer = SeriesActor(series, SeriesSlice(0, 1))
    primary: CollectionActor[str] = LearnerActor(backend)
    actors: PlayerPair[CollectionActor[str]] = (
        PlayerPair(primary, peer)
        if settings.player is PlayerId.FIRST
        else PlayerPair(peer, primary)
    )
    result = SegmentDriver(
        environment_type(ZeroSumMatrixRules(spec)),
        spec,
        learner.options().space(spec.catalogue),
        1,
        actors,
    ).run(1)
    expected = 3.0 if isinstance(result.boundary, Terminated) else 3.5
    assert backend.snapshot().table.values[0][0] == expected
    assert backend.snapshot().updates == 1
    assert peer.cursor == 1
