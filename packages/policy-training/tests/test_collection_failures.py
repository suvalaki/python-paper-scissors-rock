"""Boundary rejection, one-shot ownership, optional observer errors and cleanup."""

from typing import TYPE_CHECKING, override

import pytest

from fixed_policy.policy import FixedPolicy
from game_engine.callbacks.dispatcher import CallbackDispatcher
from game_engine.callbacks.events import OperationEvent
from game_engine.contracts.callbacks.base import Callback
from game_engine.domain.identities import DecisionId, PlayerId
from game_engine.domain.players import PlayerPair
from game_engine.domain.state import MatrixObservation
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.middleware.callbacks import CallbackMiddleware
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_pettingzoo.lifecycle import BridgeStatus
from policy_support.tabular.identities import StateId
from policy_training.actors.learner import LearnerActor
from policy_training.actors.policy import PolicyActor
from policy_training.assembly import make_backend
from policy_training.base import BoundLearner, Opponent
from policy_training.collection import SegmentDriver
from policy_training.settings.learners import QLearningLearner
from policy_training.stages import TrainingStage
from rock_paper_scissors.training.experiments import OpponentExperiment

if TYPE_CHECKING:
    from policy_training.actors.base import CollectionActor


def driver(backend: BoundLearner[str]) -> SegmentDriver[str]:
    config = OpponentExperiment(learner=QLearningLearner(history=0), rounds=3)
    spec = config.specification()
    actors: PlayerPair[CollectionActor[str]] = PlayerPair(
        LearnerActor(backend),
        PolicyActor(Opponent(FixedPolicy("rock", spec.catalogue))),
    )
    return SegmentDriver(
        MatrixEnvironment(ZeroSumMatrixRules(spec)),
        spec,
        config.learner.options().space(spec.catalogue),
        3,
        actors,
    )


def test_wrong_player_and_game_rejected_before_update() -> None:
    config = OpponentExperiment(learner=QLearningLearner(history=0))
    wrong_player = make_backend(config, config.learner, PlayerId.SECOND)
    with pytest.raises(ValueError, match="metadata"):
        driver(wrong_player).run(1)
    changed = OpponentExperiment(
        learner=QLearningLearner(history=0),
        rewards=((0, -3, 3), (3, 0, -3), (-3, 3, 0)),
    )
    wrong_game = make_backend(changed, changed.learner, PlayerId.FIRST)
    with pytest.raises(ValueError, match="metadata"):
        driver(wrong_game).run(1)


def test_second_run_rejection_preserves_healthy_boundary_snapshot() -> None:
    config = OpponentExperiment(learner=QLearningLearner(history=0))
    backend = make_backend(config, config.learner, PlayerId.FIRST)
    collection = driver(backend)
    collection.run(1)
    snapshot = backend.snapshot()
    with pytest.raises(RuntimeError, match="only once"):
        collection.run(2)
    assert backend.snapshot() == snapshot


def test_mismatched_encoder_shape_rejected() -> None:
    config = OpponentExperiment(learner=QLearningLearner(history=2))
    backend = make_backend(config, config.learner, PlayerId.FIRST)
    with pytest.raises(ValueError, match="metadata"):
        driver(backend).run(1)


class FailedQuarantine(LearnerActor[str]):
    @override
    def choose(
        self, decision: DecisionId, observation: MatrixObservation[str], state: StateId
    ) -> str:
        raise ValueError("original decision failure")

    @override
    def quarantine(self) -> None:
        raise OSError("secondary quarantine failure")


def test_secondary_quarantine_failure_preserves_error_and_closes() -> None:
    config = OpponentExperiment()
    first = make_backend(config, config.learner, PlayerId.FIRST)
    second = make_backend(config, config.learner, PlayerId.SECOND)
    actors: PlayerPair[CollectionActor[str]] = PlayerPair(
        FailedQuarantine(first), LearnerActor(second)
    )
    spec = config.specification()
    collection = SegmentDriver(
        MatrixEnvironment(ZeroSumMatrixRules(spec)),
        spec,
        config.learner.options().space(spec.catalogue),
        3,
        actors,
    )
    with pytest.raises(ValueError, match="original decision failure") as captured:
        collection.run(1)
    assert any("quarantine" in note for note in captured.value.__notes__)
    assert collection.collection.status is BridgeStatus.CLOSED
    with pytest.raises(RuntimeError, match="boundary"):
        second.snapshot()


class BrokenObserver(Callback[OperationEvent[TrainingStage]]):
    @override
    def on_event(self, event: OperationEvent[TrainingStage], /) -> None:
        raise ValueError("optional logging failed")


def test_observer_errors_do_not_drop_required_updates() -> None:
    config = OpponentExperiment(learner=QLearningLearner(history=0))
    backend = make_backend(config, config.learner, PlayerId.FIRST)
    collection = driver(backend)
    callbacks = CallbackDispatcher[OperationEvent[TrainingStage]]((BrokenObserver(),))
    collection.middleware = CallbackMiddleware(callbacks)
    collection.run(1)
    assert backend.snapshot().updates == 3
    assert callbacks.diagnostics().total_failures > 0
