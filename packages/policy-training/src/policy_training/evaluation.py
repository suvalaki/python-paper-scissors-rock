"""Frozen and adapting evaluations are separate components over held-out segments."""

from dataclasses import dataclass
from typing import Protocol, override

from game_engine.domain.identities import PlayerId
from game_engine.domain.players import PlayerPair
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from policy_support.artifacts.models import InferenceArtifact
from policy_support.tabular.frozen import FrozenTablePolicy
from policy_support.tabular.metadata import TableMetadata
from policy_training.actors.base import CollectionActor
from policy_training.actors.coverage import CoverageActor
from policy_training.actors.learner import LearnerActor
from policy_training.actors.policy import PolicyActor
from policy_training.assembly import make_backend
from policy_training.base import Opponent
from policy_training.collection import SegmentDriver
from policy_training.seeds import derived_seed
from policy_training.settings.base import ExperimentBase
from policy_training.settings.experiments import OpponentExperiment
from policy_training.settings.opponents import ConfiguredOpponent
from random_policy.settings import RandomPolicySettings
from skrl_policy_support.snapshots import BackendSnapshot


class EvaluationParticipant(Protocol):
    def actor(
        self, settings: ExperimentBase, artifact: InferenceArtifact[str], seed: int
    ) -> CollectionActor[str]: ...
    @property
    def identity(self) -> str: ...


class FrozenEvaluation(EvaluationParticipant):
    identity = "frozen"

    @override
    def actor(
        self, settings: ExperimentBase, artifact: InferenceArtifact[str], seed: int
    ) -> CollectionActor[str]:
        policy = FrozenTablePolicy(artifact.table)
        return PolicyActor(Opponent(policy, (policy,)))


class AdaptiveEvaluation(EvaluationParticipant):
    identity = "adaptive"

    @override
    def actor(
        self, settings: ExperimentBase, artifact: InferenceArtifact[str], seed: int
    ) -> CollectionActor[str]:
        if settings.learner.seed is not None:
            raise ValueError(
                "held-out adaptive evaluation requires an unset learner seed override"
            )
        backend = make_backend(settings, settings.learner, settings.player, seed)
        initial = backend.snapshot()
        backend.restore(
            BackendSnapshot(
                artifact.table,
                artifact.algorithm,
                artifact.parameters,
                sum(sum(row) for row in artifact.table.visits),
                initial.random_state,
            )
        )
        return LearnerActor(backend)


@dataclass(frozen=True, slots=True)
class EvaluationResult:
    behavior: str
    opponent: str
    seed: int
    player: str
    rounds: int
    total_reward: float
    visited_state_actions: int
    available_state_actions: int


def evaluate(
    settings: OpponentExperiment,
    artifact: InferenceArtifact[str],
    seeds: tuple[int, ...],
    behavior: EvaluationParticipant,
) -> tuple[EvaluationResult, ...]:
    _validate_evaluation(settings, artifact, seeds)
    results: list[EvaluationResult] = []
    for seed in seeds:
        for opponent in settings.opponents:
            results.append(
                _session(
                    settings, artifact, seed, ConfiguredOpponent(opponent), behavior
                )
            )
    return tuple(results)


def _validate_evaluation(
    settings: OpponentExperiment,
    artifact: InferenceArtifact[str],
    seeds: tuple[int, ...],
) -> None:
    if not seeds or len(set(seeds)) != len(seeds) or settings.seed in seeds:
        raise ValueError("evaluation needs distinct held-out seeds")
    if (
        artifact.algorithm.value != settings.learner.kind
        or artifact.parameters != settings.learner.parameters()
    ):
        raise ValueError(
            "evaluation configuration must identify the source algorithm/parameters"
        )
    for opponent in settings.opponents:
        if isinstance(opponent, RandomPolicySettings) and opponent.seed is not None:
            raise ValueError(
                "held-out evaluation requires an unset random opponent seed override"
            )
    for seed in seeds:
        derived_seed(seed, 0, "evaluation")
    options = settings.learner.options()
    expected = TableMetadata(
        settings.specification(),
        settings.player,
        options.space(settings.specification().catalogue).shape,
        options.objective,
    )
    artifact.table.metadata.require_compatible(expected)


def _session(
    settings: OpponentExperiment,
    artifact: InferenceArtifact[str],
    seed: int,
    opponent: ConfiguredOpponent,
    behavior: EvaluationParticipant,
) -> EvaluationResult:
    specification = settings.specification()
    primary = CoverageActor(behavior.actor(settings, artifact, seed))
    peer = PolicyActor(
        opponent.build(
            specification.catalogue, derived_seed(seed, 0, "evaluation-opponent")
        )
    )
    actors: PlayerPair[CollectionActor[str]] = (
        PlayerPair(primary, peer)
        if settings.player is PlayerId.FIRST
        else PlayerPair(peer, primary)
    )
    result = SegmentDriver(
        MatrixEnvironment(ZeroSumMatrixRules(specification)),
        specification,
        settings.learner.options().space(specification.catalogue),
        settings.rounds,
        actors,
    ).run(derived_seed(seed, 0, "evaluation-environment"))
    shape = artifact.table.metadata.shape
    return EvaluationResult(
        behavior.identity,
        opponent.settings.kind,
        seed,
        settings.position,
        result.rounds,
        result.rewards.for_player(settings.player),
        len(primary.visited),
        shape.context_states * shape.choice_count,
    )
