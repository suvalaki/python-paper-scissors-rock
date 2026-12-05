"""Stock and projected histories supply opponents; old joint rewards stay unused."""

from decimal import Decimal
from typing import TYPE_CHECKING, cast

import pytest
from dataset_tests.stock_support import FixturePriceSource, fixture_prices

from dataset_support import FrozenHistory
from dataset_support.series.partition_settings import PartitionSettings, SliceSettings
from dataset_support.series.partitions import HeldOutPartition
from dataset_support.series.settings import ActionSeriesSettings
from dataset_support.series.source import (
    SourceReference,
    UnsupportedHistoricalInputError,
)
from fixed_policy.settings import FixedPolicySettings
from game_engine.domain.identities import PlayerId
from mirror_last_policy.settings import MirrorLastPolicySettings
from policy_support.artifacts.text import TextActions
from policy_training.evaluation import FrozenEvaluation
from policy_training.experiment import Experiment
from policy_training.series.evaluation import evaluate_dataset
from policy_training.series.projection import project_player_actions
from policy_training.settings.learners import QLearningLearner
from policy_training.versions import inference
from policy_trajectories.settings import PolicyTrajectoriesSettings
from rock_paper_scissors.game import STANDARD_GAME, Gesture
from rps_policy_support.training.dataset import RpsDatasetExperiment
from rps_policy_trajectories.settings import RpsPolicyTrajectoriesSettings
from rps_stock_close_actions.settings import RpsStockCloseActionsSettings
from stock_close_actions.settings import StockCloseActionsSettings

if TYPE_CHECKING:
    from dataset_support.series.base import ActionRecord
    from game_engine.contracts.history.base import HistoryReader


def test_stock_fixture_history_trains_and_evaluates_causally() -> None:
    prices = fixture_prices(tuple(map(Decimal, (100, 97, 96, 96, 97, 101))))
    request = prices.request
    plan = StockCloseActionsSettings(
        record_count=5,
        instrument=request.instrument,
        start_session=request.start_session,
        end_session=request.end_session,
        basis=request.basis,
        as_of=request.as_of,
    )
    provider = RpsStockCloseActionsSettings(
        plan=plan,
        deadband=Decimal("0.5"),
        down=Gesture.ROCK,
        same=Gesture.PAPER,
        up=Gesture.SCISSORS,
    )
    artifact = provider.builder(FixturePriceSource(prices)).build()
    source = ActionSeriesSettings.from_history(
        artifact.history,
        STANDARD_GAME.catalogue,
        SourceReference("stock-fixture", "snapshot-v1"),
        TextActions[Gesture](),
    )
    settings = RpsDatasetExperiment(
        source=source,
        partitions=PartitionSettings(
            train=SliceSettings(start=0, stop=3),
            validation=SliceSettings(start=3, stop=4),
            test=SliceSettings(start=4, stop=5),
        ),
        rounds=1,
    )
    experiment = Experiment(settings)
    experiment.train(3)
    results = evaluate_dataset(
        settings,
        inference(experiment.snapshots()[0]),
        HeldOutPartition.TEST,
        (101,),
        FrozenEvaluation(),
    )
    assert results[0].start == 4 and results[0].stop == 5
    assert experiment.snapshots()[0].updates == 3


def test_projected_opponent_actions_recompute_rewards_and_do_not_replay_samples() -> (
    None
):
    artifact = (
        RpsPolicyTrajectoriesSettings(
            plan=PolicyTrajectoriesSettings(segments=1, rounds_per_segment=9, seed=4),
            first=FixedPolicySettings[Gesture](choice=Gesture.SCISSORS),
            second=MirrorLastPolicySettings[Gesture](),
        )
        .builder()
        .build()
    )
    actions = project_player_actions(artifact.history, PlayerId.SECOND)
    source = ActionSeriesSettings.from_history(
        actions,
        STANDARD_GAME.catalogue,
        SourceReference("projected-mirror", "trajectory-v1"),
        TextActions[Gesture](),
    )
    settings = RpsDatasetExperiment(
        source=source,
        partitions=PartitionSettings(
            train=SliceSettings(start=0, stop=3),
            validation=SliceSettings(start=3, stop=6),
            test=SliceSettings(start=6, stop=9),
        ),
        rounds=3,
        position="first",
        learner=QLearningLearner(history=0, learning_rate=1, discount=0, epsilon=0),
    )
    experiment = Experiment(settings)
    result = experiment.train(1)[0]
    historical_reward = sum(
        item.transition.players.second.reward.value
        for item in artifact.history.snapshot()[:3]
    )
    assert historical_reward == 1
    assert result.rewards.first == 2
    assert experiment.snapshots()[0].updates == 3
    assert experiment.snapshots()[0].table.values[0][0] == 1
    raw: object = artifact.history
    with pytest.raises(UnsupportedHistoricalInputError, match="offline"):
        ActionSeriesSettings.from_history(
            cast("HistoryReader[ActionRecord[Gesture]]", raw),
            STANDARD_GAME.catalogue,
            SourceReference("raw", "v1"),
            TextActions[Gesture](),
        )
    with pytest.raises(ValueError, match="complete"):
        project_player_actions(
            FrozenHistory(artifact.history.snapshot()[:2]), PlayerId.SECOND
        )
