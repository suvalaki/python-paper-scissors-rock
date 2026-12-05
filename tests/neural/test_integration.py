"""Cross-check causal alignment using counterfactual market outcomes."""

from dataclasses import replace

import numpy as np
import pytest

from aapl_market_news.settings import AaplMarketNewsSettings
from neural.support import market_environment


@pytest.mark.parametrize(("move", "action"), [(-0.02, 0), (0.0, 1), (0.02, 2)])
def test_unseen_next_close_changes_reward_but_not_observation(
    move: float, action: int
) -> None:
    sessions = AaplMarketNewsSettings().builder().build().history.snapshot()
    target = 20
    before, actual = sessions[target - 1 : target + 1]
    next_close = before.close * (1.0 + move)
    counterfactual = replace(
        actual,
        open=next_close,
        high=next_close,
        low=next_close,
        close=next_close,
        news=(),
    )
    alternate = (*sessions[:target], counterfactual, *sessions[target + 1 :])
    original_env = market_environment(sessions, start=target, stop=target + 1)
    alternate_env = market_environment(alternate, start=target, stop=target + 1)
    original_obs, _ = original_env.reset(seed=3)
    alternate_obs, _ = alternate_env.reset(seed=3)
    for key in ("numeric", "news", "mask"):
        np.testing.assert_array_equal(
            alternate_obs["policy"][key], original_obs["policy"][key]
        )

    _, reward, terminated, truncated, info = alternate_env.step({"policy": action})
    assert info["policy"]["target"] == action
    assert reward["policy"] > 0
    assert terminated["policy"] or truncated["policy"]


def test_holdout_observation_includes_only_news_available_at_cutoff() -> None:
    sessions = AaplMarketNewsSettings().builder().build().history.snapshot()
    source = next(i for i, session in enumerate(sessions) if i >= 8 and session.news)
    without_news = (
        *sessions[:source],
        replace(sessions[source], news=()),
        *sessions[source + 1 :],
    )
    for target in (source, source + 1):
        env = market_environment(sessions, start=target, stop=target + 1)
        masked = market_environment(without_news, start=target, stop=target + 1)
        observed, _ = env.reset(seed=27)
        masked_obs, _ = masked.reset(seed=27)
        obs, other = observed["policy"], masked_obs["policy"]
        np.testing.assert_array_equal(obs["numeric"], other["numeric"])
        if target == source:
            np.testing.assert_array_equal(obs["news"], other["news"])
        else:
            assert np.any(obs["news"][-1] != other["news"][-1])


def test_every_market_model_scores_identical_target_sessions() -> None:
    from policy_training.neural.experiments import make_experiment
    from policy_training.neural.partitions import DatasetSplits
    from rps_dqn_policy.instances import named_policy as dqn_policy
    from rps_ppo_policy.instances import named_policies

    runs = [*(instance.id for instance in named_policies()), dqn_policy().id]
    splits = [make_experiment(run).splits for run in runs]
    reference = splits[0]
    assert isinstance(reference, DatasetSplits)
    assert all(
        isinstance(current, DatasetSplits)
        and current.train == reference.train
        and current.validation == reference.validation
        and current.test == reference.test
        and current.fingerprint == reference.fingerprint
        for current in splits
    )
    sessions = AaplMarketNewsSettings().builder().build().history.snapshot()
    dates = [session.date.isoformat() for session in sessions]
    cursor = 1
    for period in (reference.train, reference.validation, reference.test):
        assert period.first == dates[cursor]
        assert period.last == dates[cursor + period.targets - 1]
        cursor += period.targets
    assert cursor == len(dates)


def test_evaluation_matches_independent_close_to_close_counts() -> None:
    from collections import Counter
    from decimal import Decimal
    from functools import partial

    import torch

    from actor_critic_policy import ModelKind, build_model
    from policy_training.neural.training import evaluate

    sessions = AaplMarketNewsSettings().builder().build().history.snapshot()
    start, stop = len(sessions) - 12, len(sessions)
    env_factory = partial(market_environment, sessions, start=start, stop=stop)
    model = build_model(ModelKind.NUMERIC_MLP, numeric_dim=6, vocab_size=4096)
    # A constant policy gives an independently calculable action and score.
    with torch.no_grad():
        for parameter in model.parameters():
            parameter.zero_()
    report = evaluate(model, env_factory, majority_action=2, seed=7)
    labels = []
    for i in range(start, stop):
        previous = Decimal(str(sessions[i - 1].close))
        delta = Decimal(str(sessions[i].close)) / previous - 1
        band = Decimal("0.005")
        labels.append(0 if delta < -band else 2 if delta > band else 1)
    support = Counter(labels)
    assert report.samples == stop - start
    for selected, result in [(0, report.policy), (2, report.majority)]:
        assert result.correct == support[selected]
        assert result.total_reward == 2 * support[selected] - len(labels)
        assert tuple(sum(row) for row in result.confusion) == tuple(
            support[k] for k in range(3)
        )
