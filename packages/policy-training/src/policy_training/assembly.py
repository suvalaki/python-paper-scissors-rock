"""Experiment assembly selects named plans and existing policy-owned factories."""

from typing import TYPE_CHECKING

from game_engine.domain.identities import PlayerId
from game_engine.domain.players import PlayerPair
from policy_support.tabular.metadata import TableMetadata
from policy_training.base import BoundLearner
from policy_training.plans.base import ParticipantsPlan
from policy_training.plans.opponents import OpponentsPlan
from policy_training.plans.self_play import SelfPlayPlan
from policy_training.plans.series import SeriesPlan
from policy_training.seeds import derived_seed
from policy_training.settings.base import ExperimentBase
from policy_training.settings.experiments import (
    DatasetExperiment,
    ExperimentSettings,
    OpponentExperiment,
)
from policy_training.settings.learners import LearnerSettings
from policy_training.settings.opponents import ConfiguredOpponent

if TYPE_CHECKING:
    from policy_training.base import LearnerFactory


def make_backend(
    settings: ExperimentBase,
    learner: LearnerSettings,
    player: PlayerId,
    seed: int | None = None,
) -> BoundLearner[str]:
    spec = settings.specification()
    options = learner.options()
    space = options.space(spec.catalogue)
    metadata = TableMetadata(spec, player, space.shape, options.objective)
    factory: LearnerFactory[str] = learner.factory(
        derived_seed(settings.seed if seed is None else seed, 0, player.name)
    )
    return factory.create(metadata, space)


def make_plan(settings: ExperimentSettings) -> ParticipantsPlan[str]:
    primary = make_backend(settings, settings.learner, settings.player)
    if isinstance(settings, DatasetExperiment):
        return SeriesPlan(
            settings.source.series(),
            settings.partitions.plan().train,
            settings.rounds,
            settings.player,
            primary,
        )
    if isinstance(settings, OpponentExperiment):
        return OpponentsPlan(
            settings.specification().catalogue,
            settings.player,
            primary,
            tuple(ConfiguredOpponent(item) for item in settings.opponents),
            settings.seed,
        )
    peer_position = (
        PlayerId.SECOND if settings.player is PlayerId.FIRST else PlayerId.FIRST
    )
    peer = make_backend(settings, settings.peer, peer_position)
    backends = (
        PlayerPair(primary, peer)
        if settings.player is PlayerId.FIRST
        else PlayerPair(peer, primary)
    )
    return SelfPlayPlan(backends)
