"""Observation timing, seat semantics and replay boundaries for approximate RL."""

from dataclasses import replace
from datetime import timedelta

import numpy as np
import pytest
from pettingzoo.test import parallel_api_test

from aapl_market_news.settings import AaplMarketNewsSettings
from daily_market_news.models import MarketSession
from game_pettingzoo.prediction.accuracy import AccuracyRule
from game_pettingzoo.prediction.encoding import ArrayProjection
from game_pettingzoo.prediction.recorded import RecordedPredictionEnv
from market_direction_examples.builder import MarketExamplesBuilder
from neural.support import market_environment
from rps_policy_support.input_settings import InputSettings
from rps_policy_support.training.neural_environment import RpsEnv
from stock_close_actions.bands import DirectionBand


def sessions() -> tuple[MarketSession, ...]:
    """A prefix with a flat-boundary move, rise, fall, and contrasting headlines."""
    documented = AaplMarketNewsSettings().builder().build().history.snapshot()
    template = next(row for row in documented if row.news)
    first = template.date
    return tuple(
        replace(
            template,
            date=first + timedelta(days=day),
            open=price,
            high=price,
            low=price,
            close=price,
            volume=1000,
            news=tuple(replace(n, title=f"release {day}") for n in template.news),
        )
        for day, price in ((0, 100.0), (1, 100.5), (4, 102.0), (5, 98.0))
    )


def test_synthetic_rps_uses_simultaneous_feedback_and_masked_history() -> None:
    env = RpsEnv(horizon=3, window=2)
    start, _ = env.reset(seed=9)
    assert not start["policy"]["mask"].any()
    next_obs, _, _, _, info = env.step({"policy": 1})
    target = info["policy"]["target"]
    assert isinstance(target, int)
    previous_opponent = (target - 1) % 3
    assert next_obs["policy"]["numeric"][-1, 3 + previous_opponent] == 1
    assert next_obs["policy"]["numeric"][-1, 1] == 1
    assert next_obs["policy"]["mask"].tolist() == [0, 1]
    assert not start["policy"]["numeric"].any()
    _, rewards, _, _, _ = env.step({"policy": (target + 1) % 3})
    assert rewards == {"policy": 1}
    _, _, terminal, cutoff, _ = env.step({"policy": 0})
    assert not terminal["policy"] and cutoff["policy"] and not env.agents
    parallel_api_test(env, num_cycles=5)


def test_market_split_masks_and_chronological_evaluation() -> None:
    records = sessions()
    env = market_environment(records, 1, 4, window=2)
    initial, infos = env.reset()
    assert infos["policy"] == {} and initial["policy"]["mask"].tolist() == [0, 1]
    for index, direction in ((1, 1), (2, 2), (3, 0)):
        obs, rew, term, trunc, infos = env.step({"policy": direction})
        assert env.observation_space("policy").contains(obs["policy"])
        assert infos["policy"] == {
            "target": direction,
            "sample_id": records[index].date.isoformat(),
        }
        assert rew["policy"] == 1 and not trunc["policy"]
        assert term["policy"] == (index == 3)
    env = market_environment(records, 2, 3, window=2)
    assert env.reset()[1]["policy"] == {"previous_target": 1}
    obs, _, term, _, _ = env.step({"policy": 0})
    assert term["policy"] and obs["policy"]["numeric"][-1, 5] == 3
    assert env.step({}) == ({}, {}, {}, {}, {})
    parallel_api_test(env, num_cycles=3)


def test_future_data_cannot_change_decision_and_masked_ablation_is_local() -> None:
    records = sessions()
    changed = (
        *records[:2],
        replace(records[2], close=50.0, low=49.0, news=()),
        *records[3:],
    )
    original = market_environment(records, 2, 3)
    other = market_environment(changed, 2, 3)
    baseline, _ = original.reset()
    future_changed, _ = other.reset()
    for key in ("news", "numeric", "mask"):
        np.testing.assert_array_equal(
            baseline["policy"][key], future_changed["policy"][key]
        )
    assert original.step({"policy": 2})[1]["policy"] == 1.0
    assert other.step({"policy": 2})[1]["policy"] == -1.0
    ablated = market_environment(tuple(replace(row, news=()) for row in records), 2, 3)
    blinded, _ = ablated.reset()
    assert baseline["policy"]["news"].any() and not blinded["policy"]["news"].any()
    np.testing.assert_array_equal(
        blinded["policy"]["numeric"], baseline["policy"]["numeric"]
    )
    assert ablated.step({"policy": 2})[1]["policy"] == 1.0


def test_invalid_actions_preserve_episode_state() -> None:
    env = RpsEnv(horizon=1)
    env.reset(seed=1)
    invalid: tuple[dict[str, int], ...] = (
        {},
        {"other": 1},
        {"policy": True},
        {"policy": 3},
    )
    for bad in invalid:
        with pytest.raises(ValueError):
            env.step(bad)
    assert env.step({"policy": 2})[4]["policy"]["sample_id"] == "1"


@pytest.mark.parametrize("start", (0, 1))
def test_recorded_outcome_must_be_available_before_next_decision(start: int) -> None:
    examples = MarketExamplesBuilder(sessions(), "TEST").build().history.snapshot()
    changed = (
        replace(examples[0], target_at=examples[1].decision_at + timedelta(seconds=1)),
        *examples[1:],
    )
    with pytest.raises(ValueError, match="outcome before the next decision"):
        RecordedPredictionEnv(
            changed,
            ArrayProjection(InputSettings().projection()),
            AccuracyRule(tuple(DirectionBand)),
            start=start,
            stop=2,
        )
